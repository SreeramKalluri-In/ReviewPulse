# FastAPI: use the application over the web
# Start it with:  uv run uvicorn reviewpulse.api:api
# Then open http://localhost:8000/docs to try the endpoints in your browser
from typing import Literal, get_args

from fastapi import FastAPI
from pydantic import BaseModel, Field, field_validator, model_validator

# The review pipeline
from reviewpulse.pipeline import pipeline as review_chain

# The web application
api = FastAPI(title="ReviewPulse")


# The shape of the data a caller must send: {"review": "some text"}
# FastAPI rejects empty reviews and reviews over 5000 characters
class Review(BaseModel):
    review: str = Field(min_length=1, max_length=5000)


# The values the model is allowed to give ("unknown" means it gave something else)
Sentiment = Literal["positive", "negative", "neutral", "mixed", "unknown"]
Severity = Literal["low", "medium", "high", "critical", "unknown"]
Topic = Literal["product_quality", "delivery", "customer_service", "pricing", "features", "other"]


# The shape of the data the API sends back (the dictionary built in ticket.py)
class Ticket(BaseModel):
    # priority and team are set by our own code, so a wrong value is a bug: raise an error
    priority: Literal["URGENT", "normal", "low", "none"]
    team: Literal["Spam filter", "Escalation team", "Customer support", "Community team"]
    needs_human_check: bool
    flags: list[str]
    # These three come from the model, so unexpected values are replaced, not rejected
    sentiment: Sentiment
    severity: Severity
    topics: list[Topic]
    reply: str = Field(min_length=1)

    # mode="before" means: fix the value before it is checked
    @field_validator("sentiment", mode="before")
    @classmethod
    def check_sentiment(cls, value):
        return value if value in get_args(Sentiment) else "unknown"

    @field_validator("severity", mode="before")
    @classmethod
    def check_severity(cls, value):
        return value if value in get_args(Severity) else "unknown"

    @field_validator("topics", mode="before")
    @classmethod
    def check_topics(cls, topics):
        fixed = []
        for topic in topics:
            topic = topic.lower().strip(" .\"'*\n")
            fixed.append(topic if topic in get_args(Topic) else "other")
        return list(dict.fromkeys(fixed))  # remove repeats, keep the order

    # Runs after all fields are checked: a person should look at unclear results
    @model_validator(mode="after")
    def flag_unknown(self):
        if "unknown" in (self.sentiment, self.severity):
            self.needs_human_check = True
        return self


# A quick check that the server is running
@api.get("/health")
def health():
    return {"status": "ok"}


# Check one review and return its support ticket
@api.post("/review", response_model=Ticket)  # FastAPI checks the result against Ticket
def check_review(item: Review):
    return review_chain.invoke(
        {"review": item.review},
        # The tag lets you filter these requests in Langfuse
        config={"metadata": {"langfuse_tags": ["single"]}},
    )


# Check a list of reviews and return one ticket for each
@api.post("/reviews", response_model=list[Ticket])
def check_many_reviews(items: list[Review]):
    inputs = [{"review": item.review} for item in items]
    tickets = review_chain.batch(
        inputs,
        # Work on at most 2 reviews at a time, to avoid hitting Gemini rate limits
        config={"max_concurrency": 2, "metadata": {"langfuse_tags": ["batch"]}},
    )

    # Show urgent tickets first (a lower number comes earlier)
    order = {"URGENT": 0, "normal": 1, "low": 2, "none": 3}
    return sorted(tickets, key=lambda ticket: order[ticket["priority"]])
