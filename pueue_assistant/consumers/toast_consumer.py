"""Consumer for displaying Windows toast notifications."""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Any

from winotify import Notification, audio  # type: ignore

from ._utilities import unpack_task_log
from ._base import Consumer

logger = logging.getLogger(__name__)


class ToastConsumer(Consumer):
    """Consumer for displaying Windows toast notifications."""
    @dataclass
    class Config(Consumer.Config):
        """Configuration for Toast Consumer."""

    def __init__(self, config: ToastConsumer.Config) -> None:
        super().__init__(config)
        self.config = config

    def consume(
        self,
        id_: int,
        _command: str | None = None,
        _path: str | None = None,
        _result: str | None = None,
        _exit_code: int | None = None,
        _group: str | None = None,
        _start: int | None = None,
        _end: int | None = None,
        task_log: dict[str, Any] | None = None
    ) -> None:
        if not task_log:
            logger.warning("[%s] No task log data available, skipping.",
                           self.__class__.__name__)
            return

        id_, group, label, command, priority, result, _, _, duration = \
            unpack_task_log(task_log)

        title = f'Task {group}:{id_} finished!'
        message = (
            f"{result} in {duration.seconds if duration else None} seconds, "
            # f"from {start.isoformat("T", "seconds") if start else None} "
            # f"to {end.isoformat("T", "seconds") if end else None}.\n"
            f"\"{label if label else command}\""
        )

        toast = Notification(
            app_id="Pueue Assistant",
            title=title,
            msg=message
        )
        if priority > 7:
            toast.set_audio(audio.Mail, loop=False)
        toast.show()

        logger.info("[%s] Sent Windows notification.", self.__class__.__name__)
