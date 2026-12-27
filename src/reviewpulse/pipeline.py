# Block 8: The pipeline
import os

from langchain_core.runnables import RunnableLambda, RunnablePassthrough
from langfuse.langchain import CallbackHandler

from reviewpulse import config  # loads the Langfuse keys
from reviewpulse.analysis import analysis
from reviewpulse.routing import branch
from reviewpulse.ticket import make_ticket


# Step 1: remove extra spaces and blank lines around the review
def preprocess(x):
    return {"review": x["review"].strip()}


# The whole pipeline. "|" passes the output of one step into the next:
# clean the text -> analyse it -> write a reply -> build the ticket
# assign() keeps the analysis results and adds "reply" to them
pipeline = (
    RunnableLambda(preprocess)
    | analysis
    | RunnablePassthrough.assign(reply=branch)
    | RunnableLambda(make_ticket)
)

# Trace every step in Langfuse. Skipped when there are no Langfuse keys.
tracer = CallbackHandler() if os.environ.get("LANGFUSE_SECRET_KEY") else None
if tracer:
    pipeline = pipeline.with_config(run_name="review-pipeline", callbacks=[tracer])


# Print a ticket, one field per line (:18 pads the names so they line up)
def show(ticket):
    for key, value in ticket.items():
        print(f"{key:18}: {value}")
