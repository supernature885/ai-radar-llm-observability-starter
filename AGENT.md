# Agent Handoff

This repository is a self-hosted LLM observability collector. It should remain independently
deployable and should not require the AI Radar LLM Gateway to run.

## Objective

Integrate the collector into a host AI application, gateway, RAG service, or agent runtime so it
can capture:

- LLM call traces
- latency
- token usage
- estimated cost
- errors
- fallback
- prompt versions
- user feedback
- evaluation results

## Safe Editing Rules

- Keep Docker Compose as the primary deployment path.
- Keep SQLite as the default local persistence layer unless a task explicitly asks for Postgres.
- Do not hardcode secrets.
- Preserve HTTP collector mode so any language can emit events.
- Preserve the Python SDK as an optional convenience, not as the only integration path.
- Add or update tests for behavior changes.

## Important Files

- `collector/main.py`: FastAPI routes and API-key auth.
- `collector/schemas.py`: public event schema.
- `collector/storage.py`: SQLite persistence and query logic.
- `sdk/client.py`: optional Python emitter client.
- `docker-compose.yml`: primary deployment entrypoint.
- `.env.example`: required runtime configuration.
- `CONTRACT.yaml`: machine-readable integration contract.

## Required Commands

```bash
pip install -e ".[dev]"
pytest
docker compose up --build
```

## Acceptance Checks

- `/health` returns `{"status":"ok"}`.
- LLM call events can be posted to `/v1/events/llm-call`.
- Feedback events can be posted to `/v1/events/feedback`.
- Eval events can be posted to `/v1/events/eval-result`.
- `/v1/usage` returns call, token, cost, error, and fallback totals.
- `/v1/traces/{trace_id}` returns calls, feedback, and eval results for one trace.
- CSV export returns a parseable `text/csv` response.
- Tests pass without external services.

## Integration Pattern

In a host project, add an emitter near the model call boundary. Capture timing before and after the
provider call, then emit one `llm.call` event. Do not place observability code deep inside business
logic if the project already has a gateway, adapter, or model client abstraction.
