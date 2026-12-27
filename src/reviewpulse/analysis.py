# Block 4: Analysis chains, run in parallel
from langchain_core.output_parsers import CommaSeparatedListOutputParser, StrOutputParser
from langchain_core.runnables import RunnableParallel, RunnablePassthrough

from reviewpulse.guard import guard_chain
from reviewpulse.llm import llm
from reviewpulse.prompts import get_prompt


# A chain: fill in the prompt -> ask the model -> take the answer as plain text
def make_chain(name):
    return get_prompt(name) | llm | StrOutputParser()


# Topics can be more than one, so this turns "delivery, pricing" into a list
list_parser = CommaSeparatedListOutputParser()
# partial() fills in one variable now; the review is filled in later.
# The format instructions tell the model to answer as a comma separated list.
topics_prompt = get_prompt("topics").partial(
    format_instructions=list_parser.get_format_instructions()
)

# Run the five checks at the same time, which is faster than one by one.
# The result is a dictionary with one key for each line below.
# "review" is passed through unchanged, because the reply step needs it.
# Note: prompts are loaded once, when the app starts.
analysis = RunnableParallel(
    sentiment=make_chain("sentiment"),
    topics=topics_prompt | llm | list_parser,
    severity=make_chain("severity"),
    spam=make_chain("spam"),
    guard=guard_chain,
    review=RunnablePassthrough().pick("review"),
)
