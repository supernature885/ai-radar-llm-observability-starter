from __future__ import annotations

import csv
import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime
from io import StringIO
from pathlib import Path
from typing import Any, Iterator

from collector.schemas import EvalResultEvent, FeedbackEvent, LLMCallEvent, UsageSummary


class EventStore:
    def __init__(self, db_path: Path) -> None:
        self.db_path = db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.init_db()

    @contextmanager
    def connect(self) -> Iterator[sqlite3.Connection]:
        connection = sqlite3.connect(self.db_path)
        connection.row_factory = sqlite3.Row
        try:
            yield connection
            connection.commit()
        finally:
            connection.close()

    def init_db(self) -> None:
        with self.connect() as connection:
            connection.executescript(
                """
                create table if not exists llm_calls (
                  id integer primary key autoincrement,
                  timestamp text not null,
                  trace_id text not null,
                  request_id text not null,
                  app text not null,
                  environment text not null,
                  operation text not null,
                  provider text not null,
                  model text not null,
                  status text not null,
                  latency_ms integer not null,
                  input_tokens integer not null,
                  output_tokens integer not null,
                  cost_usd real not null,
                  fallback_used integer not null,
                  prompt_version text,
                  user_id text,
                  session_id text,
                  error_type text,
                  error_message text,
                  metadata text not null
                );
                create index if not exists idx_llm_calls_trace_id on llm_calls(trace_id);
                create index if not exists idx_llm_calls_app on llm_calls(app);
                create index if not exists idx_llm_calls_timestamp on llm_calls(timestamp);

                create table if not exists feedback (
                  id integer primary key autoincrement,
                  timestamp text not null,
                  trace_id text not null,
                  request_id text,
                  app text not null,
                  score integer not null,
                  label text,
                  comment text,
                  user_id text,
                  metadata text not null
                );
                create index if not exists idx_feedback_trace_id on feedback(trace_id);

                create table if not exists eval_results (
                  id integer primary key autoincrement,
                  timestamp text not null,
                  trace_id text not null,
                  app text not null,
                  dataset text not null,
                  metric text not null,
                  score real not null,
                  model text,
                  prompt_version text,
                  metadata text not null
                );
                create index if not exists idx_eval_results_trace_id on eval_results(trace_id);
                """
            )

    def insert_llm_call(self, event: LLMCallEvent) -> dict[str, Any]:
        data = event.model_dump()
        with self.connect() as connection:
            cursor = connection.execute(
                """
                insert into llm_calls (
                  timestamp, trace_id, request_id, app, environment, operation, provider, model,
                  status, latency_ms, input_tokens, output_tokens, cost_usd, fallback_used,
                  prompt_version, user_id, session_id, error_type, error_message, metadata
                ) values (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    event.timestamp.isoformat(),
                    event.trace_id,
                    event.request_id,
                    event.app,
                    event.environment,
                    event.operation,
                    event.provider,
                    event.model,
                    event.status,
                    event.latency_ms,
                    event.input_tokens,
                    event.output_tokens,
                    event.cost_usd,
                    int(event.fallback_used),
                    event.prompt_version,
                    event.user_id,
                    event.session_id,
                    event.error_type,
                    event.error_message,
                    json.dumps(event.metadata, ensure_ascii=False),
                ),
            )
            data["id"] = cursor.lastrowid
        return data

    def insert_feedback(self, event: FeedbackEvent) -> dict[str, Any]:
        data = event.model_dump()
        with self.connect() as connection:
            cursor = connection.execute(
                """
                insert into feedback (
                  timestamp, trace_id, request_id, app, score, label, comment, user_id, metadata
                ) values (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    event.timestamp.isoformat(),
                    event.trace_id,
                    event.request_id,
                    event.app,
                    event.score,
                    event.label,
                    event.comment,
                    event.user_id,
                    json.dumps(event.metadata, ensure_ascii=False),
                ),
            )
            data["id"] = cursor.lastrowid
        return data

    def insert_eval_result(self, event: EvalResultEvent) -> dict[str, Any]:
        data = event.model_dump()
        with self.connect() as connection:
            cursor = connection.execute(
                """
                insert into eval_results (
                  timestamp, trace_id, app, dataset, metric, score, model, prompt_version, metadata
                ) values (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    event.timestamp.isoformat(),
                    event.trace_id,
                    event.app,
                    event.dataset,
                    event.metric,
                    event.score,
                    event.model,
                    event.prompt_version,
                    json.dumps(event.metadata, ensure_ascii=False),
                ),
            )
            data["id"] = cursor.lastrowid
        return data

    def usage_summary(self, app: str | None = None) -> UsageSummary:
        where = "where app = ?" if app else ""
        params = (app,) if app else ()
        with self.connect() as connection:
            row = connection.execute(
                f"""
                select
                  count(*) as calls,
                  sum(case when status = 'success' then 0 else 1 end) as errors,
                  coalesce(sum(input_tokens), 0) as input_tokens,
                  coalesce(sum(output_tokens), 0) as output_tokens,
                  coalesce(sum(cost_usd), 0) as cost_usd,
                  coalesce(avg(latency_ms), 0) as average_latency_ms,
                  coalesce(sum(fallback_used), 0) as fallback_count
                from llm_calls
                {where}
                """,
                params,
            ).fetchone()
        input_tokens = int(row["input_tokens"])
        output_tokens = int(row["output_tokens"])
        return UsageSummary(
            calls=int(row["calls"]),
            errors=int(row["errors"]),
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            total_tokens=input_tokens + output_tokens,
            cost_usd=round(float(row["cost_usd"]), 8),
            average_latency_ms=round(float(row["average_latency_ms"]), 2),
            fallback_count=int(row["fallback_count"]),
        )

    def trace(self, trace_id: str) -> dict[str, Any]:
        with self.connect() as connection:
            llm_calls = self._rows(
                connection.execute("select * from llm_calls where trace_id = ? order by id", (trace_id,))
            )
            feedback = self._rows(
                connection.execute("select * from feedback where trace_id = ? order by id", (trace_id,))
            )
            eval_results = self._rows(
                connection.execute("select * from eval_results where trace_id = ? order by id", (trace_id,))
            )
        return {
            "trace_id": trace_id,
            "llm_calls": llm_calls,
            "feedback": feedback,
            "eval_results": eval_results,
        }

    def export_llm_calls_csv(self) -> str:
        with self.connect() as connection:
            rows = self._rows(connection.execute("select * from llm_calls order by id"))

        output = StringIO()
        fieldnames = [
            "id",
            "timestamp",
            "trace_id",
            "request_id",
            "app",
            "environment",
            "provider",
            "model",
            "status",
            "latency_ms",
            "input_tokens",
            "output_tokens",
            "cost_usd",
            "fallback_used",
            "prompt_version",
        ]
        writer = csv.DictWriter(output, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            writer.writerow({field: row.get(field) for field in fieldnames})
        return output.getvalue()

    def _rows(self, cursor: sqlite3.Cursor) -> list[dict[str, Any]]:
        rows: list[dict[str, Any]] = []
        for row in cursor.fetchall():
            data = dict(row)
            if "metadata" in data and isinstance(data["metadata"], str):
                data["metadata"] = json.loads(data["metadata"])
            if "fallback_used" in data:
                data["fallback_used"] = bool(data["fallback_used"])
            if "timestamp" in data:
                data["timestamp"] = self._normalize_timestamp(data["timestamp"])
            rows.append(data)
        return rows

    def _normalize_timestamp(self, value: str) -> str:
        try:
            return datetime.fromisoformat(value).isoformat()
        except ValueError:
            return value
