# AI Radar LLM Observability Starter

A self-hosted LLM observability collector for traces, latency, token usage, cost, fallback,
feedback, and evaluation events.

It runs independently from any gateway. Applications, agents, RAG services, batch jobs, or an
LLM gateway can send standard events to this collector over HTTP.

## What It Solves

- Record LLM calls in one place across applications and providers.
- Track latency, token usage, estimated cost, errors, fallback, and prompt versions.
- Attach user feedback and evaluation results to the same trace.
- Export call data as CSV for inspection or reporting.
- Provide an agent-readable integration contract for AI coding tools.

## Quick Start

```bash
cp .env.example .env
docker compose up --build
```

Health check:

```bash
curl http://localhost:8010/health
```

Record one LLM call:

```bash
curl http://localhost:8010/v1/events/llm-call \
  -H "Authorization: Bearer local-observe-key" \
  -H "Content-Type: application/json" \
  -d '{
    "trace_id": "trace-demo",
    "request_id": "req-demo",
    "app": "example-app",
    "environment": "dev",
    "provider": "openai",
    "model": "gpt-4o-mini",
    "status": "success",
    "latency_ms": 820,
    "input_tokens": 1200,
    "output_tokens": 180,
    "cost_usd": 0.0012,
    "fallback_used": false,
    "prompt_version": "support-v1"
  }'
```

View usage:

```bash
curl -H "Authorization: Bearer local-observe-key" http://localhost:8010/v1/usage
```

View trace:

```bash
curl -H "Authorization: Bearer local-observe-key" http://localhost:8010/v1/traces/trace-demo
```

Export calls:

```bash
curl -H "Authorization: Bearer local-observe-key" \
  http://localhost:8010/v1/export/llm-calls.csv
```

## Python SDK

```python
from sdk import ObservabilityClient

client = ObservabilityClient(
    base_url="http://localhost:8010",
    api_key="local-observe-key",
)

client.record_llm_call(
    trace_id="trace-123",
    request_id="req-123",
    app="my-ai-app",
    provider="openai",
    model="gpt-4o-mini",
    status="success",
    latency_ms=734,
    input_tokens=800,
    output_tokens=120,
    cost_usd=0.0009,
)
```

## API Surface

- `GET /health`
- `POST /v1/events/llm-call`
- `POST /v1/events/feedback`
- `POST /v1/events/eval-result`
- `GET /v1/usage`
- `GET /v1/traces/{trace_id}`
- `GET /v1/export/llm-calls.csv`

## Development

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
pytest
```

## Agent Integration

Read `AGENT.md` and `CONTRACT.yaml` when integrating this collector into another project with an
AI coding agent.
