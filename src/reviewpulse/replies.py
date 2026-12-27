# Block 5: Reply chains
from langchain_core.output_parsers import StrOutputParser
from langchain_core.runnables import RunnableLambda

from reviewpulse.llm import llm
from reviewpulse.prompts import get_prompt


# A chain: fill in the prompt -> ask the model -> take the answer as plain text
def make_chain(name):
    return get_prompt(name) | llm | StrOutputParser()


# One reply chain for each kind of review, each with its own prompt
critical_chain = make_chain("critical")
negative_chain = make_chain("negative")
neutral_chain = make_chain("neutral")
positive_chain = make_chain("positive")

# Spam needs no model call
spam_reply = RunnableLambda(lambda x: "NO_PUBLIC_RESPONSE")

# A review that tries to instruct the AI is answered by a person instead
held_reply = RunnableLambda(lambda x: "HELD_FOR_HUMAN_REPLY")
