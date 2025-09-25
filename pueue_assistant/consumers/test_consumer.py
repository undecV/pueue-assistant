"""Consumer example."""

from __future__ import annotations
import logging
from typing import Any
from dataclasses import dataclass

from ._base import Consumer


logger = logging.getLogger(__name__)


class TestConsumer(Consumer):
    """Consumer example."""
    @dataclass
    class Config(Consumer.Config):
        """Configuration for the Test Consumer."""
        enable: bool = False
        output_path: str | None = None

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
        logger.warning(
            "Test Consumer is activated! "
            "Are you sure you know what you are doing?",
        )
        logger.debug("[%s] Config: %r", self.__class__.__name__, self.config)
        logger.debug("[%s] Consuming task: %r", self.__class__.__name__, id_)
        logger.debug("[%s] Consuming log: %r",
                     self.__class__.__name__, task_log)
