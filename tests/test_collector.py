from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from collector.main import app, store
from collector.storage import EventStore


AUTH = {"Authorization": "Bearer local-observe-key"}


def test_health() -> None:
    client = TestClient(app)
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_auth_required() -> None:
    client = TestClient(app)
    response = client.get("/v1/usage")
    assert response.status_code == 401


def test_collect_events_and_trace(tmp_path: Path) -> None:
    app.dependency_overrides = {}
    original_store = store
    test_store = EventStore(tmp_path / "observability.db")

    import collector.main as main_module

    main_module.store = test_store
    try:
        client = TestClient(app)
        llm_response = client.post(
            "/v1/events/llm-call",
            headers=AUTH,
            json={
                "trace_id": "trace-test",
                "request_id": "req-test",
                "app": "test-app",
                "provider": "openai",
                "model": "gpt-4o-mini",
                "status": "success",
                "latency_ms": 512,
                "input_tokens": 100,
                "output_tokens": 25,
                "cost_usd": 0.001,
                "fallback_used": True,
            },
        )
        assert llm_response.status_code == 200

        feedback_response = client.post(
            "/v1/events/feedback",
            headers=AUTH,
            json={
                "trace_id": "trace-test",
                "request_id": "req-test",
                "app": "test-app",
                "score": 1,
                "label": "good",
            },
        )
        assert feedback_response.status_code == 200

        eval_response = client.post(
            "/v1/events/eval-result",
            headers=AUTH,
            json={
                "trace_id": "trace-test",
                "app": "test-app",
                "dataset": "smoke",
                "metric": "accuracy",
                "score": 0.9,
                "model": "gpt-4o-mini",
            },
        )
        assert eval_response.status_code == 200

        usage = client.get("/v1/usage", headers=AUTH)
        assert usage.status_code == 200
        assert usage.json()["calls"] == 1
        assert usage.json()["fallback_count"] == 1
        assert usage.json()["total_tokens"] == 125

        trace = client.get("/v1/traces/trace-test", headers=AUTH)
        assert trace.status_code == 200
        body = trace.json()
        assert len(body["llm_calls"]) == 1
        assert len(body["feedback"]) == 1
        assert len(body["eval_results"]) == 1

        csv_response = client.get("/v1/export/llm-calls.csv", headers=AUTH)
        assert csv_response.status_code == 200
        assert "trace-test" in csv_response.text
    finally:
        main_module.store = original_store
