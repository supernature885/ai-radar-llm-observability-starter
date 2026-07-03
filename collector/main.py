from __future__ import annotations

from fastapi import Depends, FastAPI, Header, HTTPException, Response, status

from collector.schemas import EvalResultEvent, FeedbackEvent, LLMCallEvent, TraceDetail, UsageSummary
from collector.settings import load_settings
from collector.storage import EventStore

settings = load_settings()
store = EventStore(settings.db_path)

app = FastAPI(
    title="AI Radar LLM Observability Starter",
    version="0.1.0",
    description="Self-hosted collector for LLM traces, usage, cost, feedback, and eval events.",
)


def require_api_key(authorization: str | None = Header(default=None)) -> str:
    expected = f"Bearer {settings.api_key}"
    if authorization != expected:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="invalid API key")
    return settings.api_key


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/v1/events/llm-call")
async def collect_llm_call(
    event: LLMCallEvent,
    _: str = Depends(require_api_key),
) -> dict:
    return {"accepted": True, "event": store.insert_llm_call(event)}


@app.post("/v1/events/feedback")
async def collect_feedback(
    event: FeedbackEvent,
    _: str = Depends(require_api_key),
) -> dict:
    return {"accepted": True, "event": store.insert_feedback(event)}


@app.post("/v1/events/eval-result")
async def collect_eval_result(
    event: EvalResultEvent,
    _: str = Depends(require_api_key),
) -> dict:
    return {"accepted": True, "event": store.insert_eval_result(event)}


@app.get("/v1/usage", response_model=UsageSummary)
async def usage(app_name: str | None = None, _: str = Depends(require_api_key)) -> UsageSummary:
    return store.usage_summary(app_name)


@app.get("/v1/traces/{trace_id}", response_model=TraceDetail)
async def trace(trace_id: str, _: str = Depends(require_api_key)) -> dict:
    return store.trace(trace_id)


@app.get("/v1/export/llm-calls.csv")
async def export_llm_calls(_: str = Depends(require_api_key)) -> Response:
    return Response(
        content=store.export_llm_calls_csv(),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=llm-calls.csv"},
    )
