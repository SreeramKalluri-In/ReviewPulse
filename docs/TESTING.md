# Running an experiment in Langfuse

An experiment sends every review in a dataset to **one prompt** and scores the
answers. It does not run the whole app. Run one experiment for each prompt.

## 1. Add the dataset

From the project folder:

```
uv run python scripts/upload_dataset.py
```

This uploads 10 reviews to the dataset `reviewpulse-golden-10`. Running it again
does not add duplicates. In Langfuse, open **Datasets** to check it.

Each item has:

| Part | Content |
|---|---|
| Input | `review`, and `format_instructions` for the topics prompt |
| Expected output | `spam`, `sentiment`, `severity`, `topics` |

## 2. Connect Gemini (once)

1. Go to **Project Settings > LLM Connections > + Project Connection**.
2. Choose Google AI Studio and enter your Gemini API key.
3. If `gemini-3.5-flash-lite` is not listed, add it under custom models.

## 3. Create the scorers (once)

One piece of code works for every field. Create four scorers from it, and change
only the `FIELD` line each time.

**Where to find it:** open your project, then in the left sidebar go to
**Evaluation > Evaluators**. The layout may differ a little between Langfuse versions.

1. Click **New evaluator > Start from scratch > Code > Python**.
2. Paste the code.
3. Replace `<FIELD>` with `spam`, `sentiment`, `severity` or `topics`.
4. Test it, then save it as `<FIELD>_match`, such as `spam_match`.

If you cannot find it:

| What you see | Possible reason |
|---|---|
| No **Evaluators** in the sidebar | you are not inside a project, or your role does not allow it |
| No **Code** option | your Langfuse version is older, or you self-host and code evaluators are not set up |

Without the **Code** option, use an **LLM-as-a-judge** evaluator instead. It
scores answers with a model rather than with your code.

```python
import json

FIELD = "<FIELD>"  # placeholder: spam, sentiment, severity or topics

# The labels each prompt may answer with
LABELS = {
    "spam": ["not_spam", "spam"],  # keep not_spam first: it contains "spam"
    "sentiment": ["positive", "negative", "neutral", "mixed"],
    "severity": ["low", "medium", "high", "critical"],
    "topics": ["product_quality", "delivery", "customer_service", "pricing", "features", "other"],
}


def evaluate(ctx: EvaluationContext) -> EvaluationResult:
    expected = ctx.experiment.item_expected_output if ctx.experiment else None
    if isinstance(expected, str):
        expected = json.loads(expected)
    want = expected[FIELD] if expected else None

    answer = str(ctx.observation.output).lower()
    found = [label for label in LABELS[FIELD] if label in answer]

    if FIELD == "topics":
        # Part marks: topics in both lists divided by topics in either list
        both, either = set(want or []) & set(found), set(want or []) | set(found)
        value, data_type = (len(both) / len(either) if either else 0.0), "NUMERIC"
        comment = ", ".join(found)
    else:
        comment = found[0] if found else "?"
        value, data_type = comment == want, "BOOLEAN"

    score = Score(name=FIELD + "_match", value=value, data_type=data_type, comment=comment)
    return EvaluationResult(scores=[score])
```

## 4. Run the experiment

1. Open **Datasets > `reviewpulse-golden-10`**.
2. Click **Run experiment**, then **Configure** under **via User Interface**.
3. Enter a name, such as `spam-v2`.
4. Select the prompt and the version to test (see the table below).
5. Select the model `gemini-3.5-flash-lite`.
6. Select the scorer that matches the prompt.
7. Click **Create**.

| Prompt | Scorer |
|---|---|
| `reviewpulse-spam` | `spam_match` |
| `reviewpulse-sentiment` | `sentiment_match` |
| `reviewpulse-severity` | `severity_match` |
| `reviewpulse-topics` | `topics_match` |

The four reply prompts have no expected answer in the golden data, so they have
no code scorer.

## 5. Read the results

The **Experiments** page shows each answer and its score.

To compare two prompt versions, run one experiment for each, then use
**Compare**.

## Limits

- 10 reviews, with only 1 spam review, is a quick check and not a reliable
  accuracy figure.
- Langfuse calls Gemini itself, so the rate limiter in `llm.py` does not apply.
  Gemini allows 15 calls a minute, so wait a minute between experiments.
