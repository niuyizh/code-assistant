import json
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4


SENSITIVE_KEY_PARTS = (
    "api_key",
    "authorization",
    "password",
    "secret",
    "token",
)


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _redact(value):
    if isinstance(value, dict):
        redacted = {}

        for key, item in value.items():
            lowered_key = str(key).lower()

            if any(part in lowered_key for part in SENSITIVE_KEY_PARTS):
                redacted[key] = "[REDACTED]"
            else:
                redacted[key] = _redact(item)

        return redacted

    if isinstance(value, list):
        return [_redact(item) for item in value]

    if isinstance(value, tuple):
        return [_redact(item) for item in value]

    if isinstance(value, set):
        return sorted(_redact(item) for item in value)

    return value


class TraceRecorder:
    """Persist one Agent run as line-delimited JSON events."""

    def __init__(self, trace_dir: str | Path):
        self.trace_dir = Path(trace_dir).resolve()
        self.trace_dir.mkdir(parents=True, exist_ok=True)

        timestamp = datetime.now(timezone.utc).strftime(
            "%Y%m%dT%H%M%S.%fZ"
        )
        self.run_id = f"{timestamp}-{uuid4().hex[:8]}"
        self.path = self.trace_dir / f"{self.run_id}.jsonl"

    def record(self, event: str, **data):
        payload = {
            "run_id": self.run_id,
            "timestamp": _utc_now(),
            "event": event,
            **_redact(data),
        }

        with self.path.open("a", encoding="utf-8") as file_obj:
            file_obj.write(
                json.dumps(
                    payload,
                    ensure_ascii=False,
                    default=str,
                )
                + "\n"
            )
