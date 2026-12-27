# Block 9: Tests
# Runs labelled reviews through the app and reports how often it gets each field right.
# "Labelled" means each review already has the correct answers written next to it.
#
#   uv run python scripts/evaluate.py       tests all reviews
#   uv run python scripts/evaluate.py 10    tests only 10, to save Gemini calls
import json
import sys
from pathlib import Path

from langfuse import get_client

from reviewpulse.pipeline import pipeline, tracer  # tracer is None when there are no Langfuse keys

# The reviews with the correct answers
GOLDEN_FILE = Path(__file__).parents[1] / "data" / "golden_data.jsonl"

# The answers we check for each review
FIELDS = ["spam", "priority", "sentiment", "severity", "topics"]


# Read the test reviews. limit is how many we want (None means all of them)
def load_reviews(limit):
    # A .jsonl file has one JSON record on each line
    # json.loads turns each line into a Python dictionary
    with open(GOLDEN_FILE, encoding="utf-8") as file:
        reviews = [json.loads(line) for line in file]

    if limit:
        # The file is grouped by type, so take every Nth review to get a mix
        # Example: 136 reviews and limit 10 gives step 13 (rows 0, 13, 26, ...)
        step = max(1, len(reviews) // limit)
        reviews = reviews[::step][:limit]
    return reviews


# Compare one field of the app's answer with the correct answer
def score(field, expected, ticket):
    """Returns (score from 0 to 1, what the app answered)."""
    if field == "spam":
        # The ticket has no spam field: spam is the only case with priority "none"
        answer = "spam" if ticket["priority"] == "none" else "not_spam"
    else:
        answer = ticket[field]

    if field == "topics":
        # A review can have several topics, so give part marks:
        # topics in both lists divided by topics in either list
        # Example: expected [delivery], got [delivery, pricing] scores 1/2
        want, got = set(expected), set(answer)
        return len(want & got) / len(want | got), answer

    # The other fields are simply right (1.0) or wrong (0.0)
    return float(answer == expected), answer


def main():
    # sys.argv holds the words typed in the terminal
    # sys.argv[1] is the optional number after the file name
    limit = int(sys.argv[1]) if len(sys.argv) > 1 else None
    reviews = load_reviews(limit)
    results = {field: [] for field in FIELDS}  # all the scores for each field

    # row is one record from the file: the review and its correct answers
    for number, row in enumerate(reviews, 1):
        print(f"\n{number}/{len(reviews)}: {row['review']}") 

        # Run the whole pipeline on this review
        try:
            ticket = pipeline.invoke({"review": row["review"]})
        except Exception as error:  # skip this review and carry on with the rest
            print("    ERROR:", error)
            continue

        # For spam, only these two labels mean anything
        fields = ["spam", "priority"] if row["spam"] == "spam" else FIELDS

        for field in fields:
            value, answer = score(field, row[field], ticket)
            results[field].append(value)

            # Print only the mistakes
            if value < 1:
                print(f"    {field}: expected {row[field]}, got {answer}")

            if tracer:  # save the score on this review's trace in Langfuse
                get_client().create_score(
                    trace_id=tracer.last_trace_id,  # the trace of the run above
                    name=f"{field}_match",
                    value=value,
                )

    # Accuracy is the average score of each field
    print("\nAccuracy")
    for field, values in results.items():
        if values:  # avoid dividing by zero if nothing was scored
            print(f"    {field:10} {sum(values) / len(values):.0%}")

    if tracer:
        get_client().flush()  # send any waiting data before the script ends


# Run main() only when this file is run directly, not when it is imported
if __name__ == "__main__":
    main()
