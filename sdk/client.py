from __future__ import annotations

from typing import Any

import httpx


class ObservabilityClient:
    def __init__(self, base_url: str, api_key: str, timeout: float = 5.0) -> None:
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.timeout = timeout

    def record_llm_call(self, **event: Any) -> dict[str, Any]:
        return self._post("/v1/events/llm-call", event)

    def record_feedback(self, **event: Any) -> dict[str, Any]:
        return self._post("/v1/events/feedback", event)

    def record_eval_result(self, **event: Any) -> dict[str, Any]:
        return self._post("/v1/events/eval-result", event)

    def _post(self, path: str, payload: dict[str, Any]) -> dict[str, Any]:
        response = httpx.post(
            f"{self.base_url}{path}",
            headers={"Authorization": f"Bearer {self.api_key}"},
            json=payload,
            timeout=self.timeout,
        )
        response.raise_for_status()
        return response.json()
