from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Literal

from pydantic import BaseModel, Field


EventStatus = Literal["success", "error", "timeout", "cancelled"]
EventType = Literal["llm.call", "feedback", "eval.result"]


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class LLMCallEvent(BaseModel):
    event_type: Literal["llm.call"] = "llm.call"
    timestamp: datetime = Field(default_factory=utc_now)
    trace_id: str
    request_id: str
    app: str
    environment: str = "dev"
    operation: str = "chat.completion"
    provider: str
    model: str
    status: EventStatus = "success"
    latency_ms: int = Field(ge=0)
    input_tokens: int = Field(default=0, ge=0)
    output_tokens: int = Field(default=0, ge=0)
    cost_usd: float = Field(default=0.0, ge=0)
    fallback_used: bool = False
    prompt_version: str | None = None
    user_id: str | None = None
    session_id: str | None = None
    error_type: str | None = None
    error_message: str | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class FeedbackEvent(BaseModel):
    event_type: Literal["feedback"] = "feedback"
    timestamp: datetime = Field(default_factory=utc_now)
    trace_id: str
    request_id: str | None = None
    app: str
    score: int = Field(ge=-1, le=1)
    label: str | None = None
    comment: str | None = None
    user_id: str | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class EvalResultEvent(BaseModel):
    event_type: Literal["eval.result"] = "eval.result"
    timestamp: datetime = Field(default_factory=utc_now)
    trace_id: str
    app: str
    dataset: str
    metric: str
    score: float
    model: str | None = None
    prompt_version: str | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class UsageSummary(BaseModel):
    calls: int
    errors: int
    input_tokens: int
    output_tokens: int
    total_tokens: int
    cost_usd: float
    average_latency_ms: float
    fallback_count: int


class TraceDetail(BaseModel):
    trace_id: str
    llm_calls: list[dict[str, Any]]
    feedback: list[dict[str, Any]]
    eval_results: list[dict[str, Any]]
