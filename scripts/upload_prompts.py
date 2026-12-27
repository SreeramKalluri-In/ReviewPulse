# Upload the first version of the prompts to Langfuse
#   uv run python scripts/upload_prompts.py
#
# Run this ONLY ONCE. Running it again creates new "production" versions from the
# local texts, which replaces the edits you made in Langfuse.
from reviewpulse.prompts import upload_prompts

if __name__ == "__main__":
    upload_prompts()
