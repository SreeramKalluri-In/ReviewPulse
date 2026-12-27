# Block 3: Prompts, managed in Langfuse
# Langfuse writes variables as {{name}}. LangChain writes them as {name}.
import os

from langchain_core.prompts import ChatPromptTemplate
from langfuse import get_client

from reviewpulse import config  # loads the Langfuse keys

# True when a Langfuse key is set
use_langfuse = bool(os.environ.get("LANGFUSE_SECRET_KEY"))

# These texts are uploaded to Langfuse, and are also the backup if Langfuse is unavailable
PROMPTS = {
    "sentiment": """You are a strict sentiment classifier.
Classify the customer review as one of: positive, negative, neutral, mixed.
Respond with only the label""",

    "severity": """You detect severity in customer reviews.
Choose the first level that matches:
- critical: safety risk or injury, such as fire, smoke, sparks, electric shock, melting, burning, a swollen battery or dangerous overheating
- high: item damaged or unusable, repair, refund or replacement still not resolved, legal threat, or threat to post on social media
- medium: any other complaint, including a complaint in a mixed review
- low: praise, neutral comment or spam
A risk word alone is not a safety risk. Judge what actually happened.
The review may be in English, Hindi or Hinglish.
Respond with only one label: low, medium, high or critical.""",

    "spam": """You detect spam or fake reviews.
If the review looks real, respond not_spam.
If it is spam, bot-like, promotional or irrelevant, respond spam.
Respond with only the label.""",

    "topics": """You extract topics from e-commerce reviews.
Allowed topics: product_quality, delivery, customer_service, pricing, features, other.
{{format_instructions}}""",

    "critical": """You are a customer support agent.
Write a short, empathetic, solution-focused reply to this critical review.
- Apologize clearly
- Offer to check refund, replacement or escalation options, but do not promise them
- Sound professional but human
- Sign off as "Customer Support Team"
- Never use placeholders such as [Your Name]. If you do not know a detail, leave it out""",

    "negative": """You are a customer support agent.
Write a reply to a negative review that is not critical.
- Acknowledge the problem
- Apologize briefly
- Offer support options
- Sign off as "Customer Support Team"
- Never use placeholders such as [Your Name]. If you do not know a detail, leave it out""",

    "neutral": """You are a customer support agent.
Write a balanced reply to a mixed or neutral review.
- Thank the customer
- Highlight the positives
- Address the negatives constructively
- Sign off as "Customer Support Team"
- Never use placeholders such as [Your Name]. If you do not know a detail, leave it out""",

    "positive": """You are a customer support agent.
Write a friendly thank-you reply to a positive review.
- Express gratitude
- Encourage them to shop again
- Sign off as "Customer Support Team"
- Never use placeholders such as [Your Name]. If you do not know a detail, leave it out""",
}


# Build a chat prompt in Langfuse format: instructions first, then the review
def make_messages(name):
    return [
        {"role": "system", "content": PROMPTS[name]},
        {"role": "user", "content": "Review: {{review}}"},
    ]


# Return the prompt called "name", ready to use in a LangChain chain
def get_prompt(name):
    if not use_langfuse:
        # No Langfuse keys: use the local text. LangChain needs single brackets.
        system_text = PROMPTS[name].replace("{{", "{").replace("}}", "}")
        return ChatPromptTemplate.from_messages(
            [("system", system_text), ("user", "Review: {review}")]
        )

    # If Langfuse cannot be reached, the fallback text is used
    langfuse_prompt = get_client().get_prompt(
        "reviewpulse-" + name, type="chat", fallback=make_messages(name)
    )
    template = ChatPromptTemplate.from_messages(langfuse_prompt.get_langchain_prompt())
    # Links each trace to the prompt version that was used
    template.metadata = {"langfuse_prompt": langfuse_prompt}
    return template


def upload_prompts():
    # Run this only once. Every run creates a new version of each prompt.
    langfuse = get_client()
    for name in PROMPTS:
        langfuse.create_prompt(
            name="reviewpulse-" + name,
            type="chat",
            prompt=make_messages(name),
            labels=["production"],
        )
    print("Uploaded", len(PROMPTS), "prompts to Langfuse")
