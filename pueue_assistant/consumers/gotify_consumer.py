"""Send task status to a Gotify server."""

from __future__ import annotations
from dataclasses import dataclass
import logging
from typing import Any, cast

from gotify import Gotify  # type: ignore

from ._utilities import unpack_task_log
from ._base import Consumer

logger = logging.getLogger(__name__)


class GotifyConsumer(Consumer):
    """Send task status to a Gotify server."""
    config: GotifyConsumer.Config

    @dataclass
    class Config(Consumer.Config):
        """Configuration for the Gotify Consumer."""
        enable: bool = False
        url: str | None = None
        token: str | None = None

    def __init__(self, config: GotifyConsumer.Config) -> None:
        super().__init__(config)
        self.config = config

        if self.config.enable and not (self.config.url and self.config.token):
            logger.error(
                "`url` or `token` is not set, disabling consumer."
            )
            self.config.enable = False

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
        config = cast(GotifyConsumer.Config, self.config)
        assert config.enable is True
        assert config.url is not None
        assert config.token is not None

        if not task_log:
            logger.warning("[%s] No task log data available, skipping.",
                           self.__class__.__name__)
            return

        id_, group, label, command, priority, result, start, end, duration = \
            unpack_task_log(task_log)

        message = (
            f'Task "{group}:{id_}" finished with '
            f"{result} in {duration.seconds if duration else None} seconds, "
            f"from {start.isoformat("T", "seconds") if start else None} "
            f"to {end.isoformat("T", "seconds") if end else None}.\n"
            f"\"{label if label else command}\""
        )

        gotify = Gotify(base_url=config.url, app_token=config.token)
        gotify.create_message(
            message=message, priority=priority, title="Pueue"
        )
        logger.info("[Gotify] Sent message to \"%s\".", config.url)
