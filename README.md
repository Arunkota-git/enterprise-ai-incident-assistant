# enterprise-ai-incident-assistant

**The model investigates. Deterministic code decides what happens next.** A LangGraph agent that analyses production incidents against live system signals and the approved runbooks, then hands a severity rating to plain Python routing rules that decide whether to page the on-call engineer, raise an urgent ticket, queue it for support, or log and monitor.

The LLM never pages anyone. It gathers evidence, checks the runbook, and explains. The consequential action is a rules table a human can read in ten seconds.

---

## The design argument

Incident response is where LLM demos go to die. The failure modes are specific:

- **An agent that can act is an agent that can act wrongly at 3am.** So this one cannot act. It analyses and recommends; a deterministic severity-to-action mapping (`src/routing.py`) owns the escalation decision, and it is four lines of if-statements on purpose.
- **Retrieval without evaluation is a guess.** The runbook search is tested like any other component: there is a retrieval evaluation test suite that scores what the retriever returns, plus tests for metadata filtering and score behaviour, so a chunking or embedding change that quietly degrades retrieval fails CI.
- **Incident text is untrusted input.** Alerts, tickets and log excerpts are exactly where prompt injection arrives in production. The assistant screens incident text against injection patterns before it reaches the model.
- **State has to survive a crash mid-incident.** The LangGraph workflow checkpoints to Postgres, so an interrupted analysis resumes instead of restarting, and there is an audit trail of what the agent saw and concluded.

## Pipeline

```
incident text
     |
     v
[injection screen] --> rejected patterns logged, never reach the model
     |
     v
[LangGraph agent] ---- tools ----> service health (monitoring API)
     |                              recent logs
     |                              recent deployments
     |                              runbook search (pgvector RAG)
     v
structured analysis: severity, evidence, runbook recommendation
     |
     v
[routing rules]  Critical -> PAGE_ON_CALL
                 High     -> CREATE_URGENT_TICKET
                 Medium   -> ADD_TO_SUPPORT_QUEUE
                 Low      -> LOG_AND_MONITOR
```

The runbooks get there through a separate ingestion pipeline: load, clean, chunk, attach metadata, validate, embed, store in pgvector. Ingestion is deliberately boring and heavily tested, because retrieval quality is decided there, not in the prompt.

## Quickstart

With Docker (Postgres with pgvector, a mock monitoring API, and the service):

```
docker compose up --build
curl http://127.0.0.1:8000/health
```

Without Docker:

```
pip install -r requirements.txt
cp .env.example .env        # add a Gemini API key
python main.py              # runs the sample payment incident end to end
uvicorn src.api:app --port 8000
```

Analyse an incident over HTTP:

```
POST /incidents/analyse
{ "incident": "Payment API returning 503s for UK customers, database timeouts" }
```

Run the tests (36 tests across ingestion, retrieval, routing, tools and the API):

```
pytest
```

## Decisions worth defending

**1. Routing is a rules table, not a model output.** The model produces a severity with evidence. What that severity *does* is fixed in code. If the business wants High to page instead of ticket, that is a one-line change in a code review, not a prompt experiment.

**2. Deployments are evidence, not trivia.** The agent checks recent deployments as a first-class tool call, because "what changed?" is the first question in every real incident, and the answer is in the deploy log, not the runbook.

**3. Chunking and metadata are tested as behaviour, not assumed.** There are dedicated tests for the chunker, metadata filtering and retrieval scores. RAG systems rot silently; the tests are how this one says so out loud.

**4. The monitoring system is behind an API, and the mock is a real implementation.** `monitoring_mock_api` serves the same contract the tools call, so the full agent loop runs and is tested with no production monitoring access. Swapping in a real monitoring backend is a base-URL change.

**5. Injection screening is a layer, and it is labelled as one.** Pattern screening catches the obvious attacks cheaply. The architectural control is the same as the routing design: even a fully manipulated model cannot page, ticket or change anything, because it was never given the authority to.

## Layout

```
src/
  incident_assistant.py   the LangGraph agent: graph, tools, checkpointing
  routing.py              severity -> action, the whole escalation policy
  api.py                  FastAPI surface: /health, /incidents/analyse
  tools.py                health, logs, deployments, runbook search
  ingestion/              loaders, cleaner, chunker, metadata, validators, pipeline
  retrieval/              embeddings, pgvector store, retriever, similarity
  services/               knowledge service and RAG service
  monitoring_mock_api.py  stand-in monitoring backend used by the tools
data/raw/runbooks/        payment, order and customer service runbooks
tests/                    18 test files: ingestion, retrieval eval, routing, API
```

## Deliberately out of scope

Executing the remediation (the assistant recommends the runbook action; a human or a separate automation takes it), real monitoring integrations beyond the API contract, multi-incident correlation, and a UI. Each is an extension point, not an oversight.
