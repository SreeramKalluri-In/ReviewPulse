# Block 6: Routing
from langchain_core.runnables import RunnableBranch

from reviewpulse.replies import critical_chain, negative_chain, neutral_chain, positive_chain
from reviewpulse.replies import held_reply, spam_reply


def clean(label):
    """'Negative.' or '"negative"' becomes 'negative'."""
    return label.lower().strip(" .\"'*\n")


# Each function below answers yes or no about the analysis results (x)
# The guard found something that must reach a person quickly
def is_serious(x):
    return x["guard"].safety_risk or x["guard"].legal_or_social_threat


# A serious review, or one that tries to instruct the AI, is never thrown away as spam
def is_spam(x):
    return clean(x["spam"]) == "spam" and not is_serious(x) and not is_injection(x)


def is_urgent(x):
    return clean(x["severity"]) in ["high", "critical"] or is_serious(x)


def is_injection(x):
    return x["guard"].prompt_injection


def is_negative(x):
    return clean(x["sentiment"]) == "negative"


def is_neutral(x):
    return clean(x["sentiment"]) in ["neutral", "mixed"]


# Choose which reply chain to run. Conditions are checked from top to bottom
# and the first match wins, so spam is checked first, then prompt injection.
branch = RunnableBranch(
    (is_spam, spam_reply),
    (is_injection, held_reply),  # do not let the review steer the reply
    (is_urgent, critical_chain),
    (is_negative, negative_chain),
    (is_neutral, neutral_chain),
    positive_chain,  # default
)
