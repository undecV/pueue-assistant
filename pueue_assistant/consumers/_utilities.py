"""Utility functions for Pueue Notify consumers."""

from typing import Any
from datetime import datetime, timedelta


def unpack_task_log(log_data: dict[str, Any]) -> tuple[
    int, str | None, str | None, str | None, int, str | None,
    datetime | None, datetime | None, timedelta | None
]:
    """
    Extract and unpack relevant task information from pueue log data.

    Notes:
        Uses pattern matching to extract status fields.
        Unknown statuses may return None values.
    """

    task = next(iter(log_data.values()))["task"]
    id_ = task["id"]
    group = task["group"]
    label = task["label"]
    command = task["command"]

    start: datetime | None = None
    end: datetime | None = None
    result: str | None = None
    priority: int = 8
    match task["status"]:
        case {"Done": {"enqueued_at": _, "start": start_val, "end": end_val,
                       "result": "Success"}}:
            start = datetime.fromisoformat(start_val)
            end = datetime.fromisoformat(end_val)
            result = "✔️ Success"
            priority = 5
        case {"Done": {"enqueued_at": _, "start": start_val, "end": end_val,
                       "result": {"Failed": exit_code}}}:
            start = datetime.fromisoformat(start_val)
            end = datetime.fromisoformat(end_val)
            result = f"❌ Failed({exit_code})"
            priority = 10
        case {"Done": {"enqueued_at": _, "start": start_val, "end": end_val,
                       "result": {"FailedToSpawn": message}}}:
            start = datetime.fromisoformat(start_val)
            end = datetime.fromisoformat(end_val)
            result = f"❌ FailedToSpawn({message})"
            priority = 10
        case {"Running": {"enqueued_at": _, "start": start_val}}:
            start = datetime.fromisoformat(start_val)
            end = datetime.now().astimezone()
            result = "🏃 Running"
            priority = 5
        case _:
            pass

    duration = end - start if (end and start) else None

    return id_, group, label, command, priority, result, start, end, duration
