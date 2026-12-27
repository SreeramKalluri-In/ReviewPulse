# Upload a small stratified sample of golden_data.jsonl to a Langfuse dataset
#   uv run python scripts/upload_dataset.py
#
# "Stratified" means each priority group keeps about the same share it has in the
# full file, so a small sample still covers urgent, normal, low and spam reviews.

import json
import random
from pathlib import Path

from langchain_core.output_parsers import CommaSeparatedListOutputParser
from langfuse import get_client

from reviewpulse import config  # loads the Langfuse keys

DATASET = "reviewpulse-golden-10"
SIZE = 10
GROUP_BY = "priority"
GOLDEN_FILE = Path(__file__).parents[1] / "data" / "golden_data.jsonl"


def stratified_sample(rows, size):
    # Put the reviews into groups, one group for each priority
    groups = {}
    for number, row in enumerate(rows, 1):
        groups.setdefault(row[GROUP_BY], []).append((number, row))

    # Each group's fair share is usually a fraction, such as 5.22
    shares = {name: size * len(group) / len(rows) for name, group in groups.items()}
    counts = {name: int(share) for name, share in shares.items()}  # whole parts

    # Give the places still free to the groups with the biggest fractions
    by_fraction = sorted(shares, key=lambda name: shares[name] - counts[name], reverse=True)
    for name in by_fraction[: size - sum(counts.values())]:
        counts[name] += 1

    picker = random.Random(42)  # fixed seed: the same sample every time
    return [item for name, group in groups.items() for item in picker.sample(group, counts[name])]


def main():
    with open(GOLDEN_FILE, encoding="utf-8") as file:
        rows = [json.loads(line) for line in file if line.strip()]
    sample = stratified_sample(rows, SIZE)

    langfuse = get_client()
    langfuse.create_dataset(name=DATASET, description="Stratified sample of golden_data.jsonl")

    # The topics prompt also has a {{format_instructions}} variable
    format_instructions = CommaSeparatedListOutputParser().get_format_instructions()

    for number, row in sample:
        langfuse.create_dataset_item(
            dataset_name=DATASET,
            id=f"{DATASET}-line-{number}",  # same id on a rerun, so no duplicates
            # the keys match the {{...}} variables in the prompts
            input={"review": row["review"], "format_instructions": format_instructions},
            expected_output={key: row[key] for key in ("spam", "sentiment", "severity", "topics")},
            metadata={key: row[key] for key in ("kind", "priority", "topics")},
        )
        print(f"{row['priority']:7} {row['review'][:60]}")

    langfuse.flush()
    print(f"\nUploaded {len(sample)} reviews to the dataset '{DATASET}'")


if __name__ == "__main__":
    main()
