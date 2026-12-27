# ReviewPulse architecture

For setup and first steps, see [README.md](../README.md).

## 1. System overview

```mermaid
flowchart LR
    subgraph users["Ways to use it"]
        UI["Gradio web page<br/>ui.py"]
        API["REST API<br/>api.py"]
        TEST["Golden data test<br/>scripts/evaluate.py"]
    end

    PIPE["Review pipeline<br/>pipeline.py"]

    subgraph services["Outside services"]
        GEM["Gemini<br/>runs the models"]
        REDIS[("Redis<br/>cache")]
        LF["Langfuse<br/>prompts, traces, scores, datasets"]
    end

    UI --> PIPE
    API --> PIPE
    TEST --> PIPE
    PIPE --> REDIS
    PIPE --> GEM
    PIPE <--> LF
```

`notebooks/test.ipynb` holds its own copy of the code, so it does not import the package.

| Service | What it does | If it is missing |
|---|---|---|
| Gemini | analyses reviews and writes replies | the app cannot work |
| Redis | returns saved answers for repeated prompts | the app works, without a cache |
| Langfuse | stores prompts, records each run, holds scores | without keys, the prompts in `prompts.py` are used and nothing is recorded |

## 2. How one review flows

```mermaid
flowchart TD
    R["Review"] --> P["preprocess<br/>trim spaces"]

    subgraph analysis["Analysis, all at the same time (analysis.py)"]
        S["sentiment"]
        T["topics"]
        V["severity"]
        SP["spam"]
        G["guard<br/>guard.py"]
    end

    P --> S
    P --> T
    P --> V
    P --> SP
    P --> G

    S --> B{"Which reply?<br/>routing.py"}
    T --> B
    V --> B
    SP --> B
    G --> B

    B -->|spam| R1["NO_PUBLIC_RESPONSE"]
    B -->|prompt injection| R2["HELD_FOR_HUMAN_REPLY"]
    B -->|urgent| R3["critical reply"]
    B -->|negative| R4["negative reply"]
    B -->|neutral or mixed| R5["neutral reply"]
    B -->|otherwise| R6["positive reply"]

    R1 --> M["make_ticket<br/>ticket.py"]
    R2 --> M
    R3 --> M
    R4 --> M
    R5 --> M
    R6 --> M
    M --> OUT["Support ticket"]
```

One new review makes up to **6 model calls**: 5 for analysis and 1 for the reply.
Spam and held reviews need no reply call.

## 3. One request over time

```mermaid
sequenceDiagram
    participant C as Caller
    participant A as Pipeline
    participant R as Redis
    participant G as Gemini
    participant L as Langfuse

    Note over A,L: Prompts are loaded once, when the app starts
    C->>A: review
    loop each model call
        A->>R: is this prompt saved?
        alt saved
            R-->>A: saved answer
        else not saved
            A->>G: prompt
            G-->>A: answer
            A->>R: save for one day
        end
    end
    A-)L: trace of all steps
    A-->>C: support ticket
```

If the main model fails, the fallback model is tried.

## 4. The rules

### Reply (`routing.py`)

The first matching rule wins.

| Order | Condition | Reply |
|---|---|---|
| 1 | spam, and not a safety, legal or injection case | `NO_PUBLIC_RESPONSE` |
| 2 | prompt injection | `HELD_FOR_HUMAN_REPLY` |
| 3 | severity `high` or `critical`, safety risk, or legal or social threat | critical |
| 4 | sentiment `negative` | negative |
| 5 | sentiment `neutral` or `mixed` | neutral |
| 6 | anything else | positive |

### Priority and team (`ticket.py`)

The first matching rule wins.

| Condition | Priority | Team |
|---|---|---|
| spam (as in rule 1) | `none` | Spam filter |
| urgent (as in rule 3) | `URGENT` | Escalation team |
| sentiment `negative` or `mixed` | `normal` | Customer support |
| anything else | `low` | Community team |

### Human check

`needs_human_check` is true for urgent tickets and for any review with a flag:

| Flag | Meaning |
|---|---|
| `safety_risk` | fire, shock, injury and similar |
| `legal_or_social_threat` | threatens legal action or a social media post |
| `prompt_injection` | tries to give instructions to the AI |
| `personal_data` | contains a phone number, email, address or order ID |
| `abusive_language` | threats of violence, hate or abuse |

The API also sets it when the model returns an unexpected sentiment or severity,
which it reports as `unknown`.

## 5. The files

The application is in `src/reviewpulse/`. Read it in this order.

| File | What is in it |
|---|---|
| `config.py` | keys and settings |
| `cache.py` | turns on the Redis cache |
| `llm.py` | main model, fallback model, rate limiter |
| `prompts.py` | prompts from Langfuse, with local backups |
| `guard.py` | safety and abuse checks |
| `analysis.py` | the five checks |
| `replies.py` | one chain for each kind of reply |
| `routing.py` | chooses the reply |
| `ticket.py` | builds the ticket |
| `pipeline.py` | joins the steps |
| `api.py` | FastAPI endpoints, request and response checks |
| `ui.py` | Gradio web page |

Outside the application:

| File | What is in it |
|---|---|
| `scripts/evaluate.py` | scores the app on the golden data |
| `scripts/upload_dataset.py` | puts a sample into a Langfuse dataset |
| `scripts/upload_prompts.py` | first upload of the prompts (run once only) |
| `scripts/convert_labels.py` | converts labelled data to the golden format |
| `data/golden_data.jsonl` | reviews with the correct answers |
| `notebooks/test.ipynb` | the project as a notebook, for learning |

## 6. Making changes

| To change | Do this |
|---|---|
| A prompt | edit it in Langfuse, give the new version the `production` label, restart the app |
| The guard's instructions | edit `guard.py` (this prompt is not in Langfuse) |
| The model | edit `MAIN_MODEL` or `FALLBACK_MODEL` in `config.py` |
| How long answers are cached | edit `CACHE_SECONDS` in `config.py` |
| The topic list | change the topics prompt, then `Topic` in `api.py` and the scorer in `TESTING.md` |
| Ticket fields or team names | change `ticket.py`, then `Ticket` in `api.py` |

After any change, run the golden data test and compare the accuracy.

## 7. Limits and troubleshooting

- Personal data is flagged, not hidden. Review text goes to Gemini, Langfuse and
  Redis.
- The API has no login. Do not expose it to the internet as it is.

| Problem | Likely cause |
|---|---|
| `Redis cache is OFF` | Redis is not running, or `REDIS_URL` is wrong |
| Error 429 from Gemini | too many calls; turn on the rate limiter in `llm.py` |
| A prompt change has no effect | app not restarted, or version lacks the `production` label |
| The same answer every time | it came from the cache |
