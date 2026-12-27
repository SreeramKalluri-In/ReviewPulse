# ReviewPulse

ReviewPulse reads a customer review and creates a **support ticket**: how urgent
it is, which team handles it, and a suggested reply.

## How it works

```mermaid
flowchart LR
    A["Review"] --> B["Analyse"] --> C["Write reply"] --> D["Support ticket"]
```

| Step | What happens | File |
|---|---|---|
| Analyse | finds sentiment, topics, severity, spam and safety problems | `analysis.py`, `guard.py` |
| Write reply | picks the right kind of reply | `routing.py`, `replies.py` |
| Support ticket | sets priority and team | `ticket.py` |

It uses **Gemini** for the model, **Redis** to save repeated answers, and
**Langfuse** to manage prompts and record each run.

## Folders

```
reviewpulse/
├── src/reviewpulse/   the application
├── scripts/           commands you run: evaluate, upload, convert
├── data/              golden reviews
├── notebooks/         the project as a notebook
├── docs/              architecture, testing, labelling rules
├── .env.example       the settings to copy into .env
├── pyproject.toml     dependencies and packaging
└── requirements.txt   for installing with pip
```

## Get started

**1. Install** (needs Python 3.11 or later and [uv](https://docs.astral.sh/uv/))

```
uv sync
```

**2. Add your keys** to a file named `.env`. Only the first one is required.

```
GEMINI_API_KEY=
LANGFUSE_PUBLIC_KEY=
LANGFUSE_SECRET_KEY=
LANGFUSE_BASE_URL=
REDIS_URL=
```

**3. Try it**

```
uv run python -m reviewpulse.ui
```

Open http://127.0.0.1:7860, type a review and click **Submit**.

**4. Test it**

```
uv run python scripts/evaluate.py 10
```

This checks 10 reviews against the correct answers and shows the accuracy.

**5. Improve it**

Edit a prompt in Langfuse, give the new version the `production` label, restart
the app and test again.

## Other things you can do

| Task | How |
|---|---|
| Run the API | `uv run uvicorn reviewpulse.api:api`, then open http://localhost:8000/docs |
| Learn step by step | open `notebooks/test.ipynb` |
| Run experiments in Langfuse | see [docs/TESTING.md](docs/TESTING.md) |
| Understand the design and rules | see [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) |

## Remember

- Do not run `scripts/upload_prompts.py` again. It replaces your Langfuse prompts with the first
  versions.
- Gemini allows 15 calls a minute. For tests, remove `# ` from the two
  `[rate limit]` lines in `llm.py`.
- `src/reviewpulse/ui.py` also creates a public link. Anyone with it can use your Gemini quota.
- Never commit `.env`.
