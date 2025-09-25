"""Write task status to a JSONL file."""

from __future__ import annotations
import logging
import json
import os.path
from typing import Any, cast
from pathlib import Path
from dataclasses import dataclass

from ._base import Consumer


logger = logging.getLogger(__name__)


class JsonlConsumer(Consumer):
    """Writes task status to a JSONL file."""
    config: JsonlConsumer.Config

    @dataclass
    class Config(Consumer.Config):
        """Configuration for the JSONL Consumer."""
        enable: bool = False
        output_file: str | None = "%appdata%/pueue-assistant/log.jsonl"

    def __init__(self, config: JsonlConsumer.Config) -> None:
        super().__init__(config)
        self.config = config

        if self.config.output_file is None:
            logger.error("`output_file` is not set, disabling consumer.")
            self.config.enable = False
        else:
            expanded = os.path.expandvars(self.config.output_file)
            expanded = os.path.expanduser(expanded)
            self.config.output_file = expanded
            logger.debug("[%s] Using output_file: %s",
                         self.__class__.__name__, self.config.output_file)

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
        config = cast(JsonlConsumer.Config, self.config)
        assert config.enable is True
        assert config.output_file is not None

        if not task_log:
            logger.warning("[%s] No task log data available, skipping.",
                           self.__class__.__name__)
            return

        output_file = Path(config.output_file)

        logger.debug("[%s] output_file: %s",
                     self.__class__.__name__, output_file)

        output_file.parent.mkdir(parents=True, exist_ok=True)
        if not output_file.exists():
            output_file.touch()
        with output_file.open("a", encoding="utf-8") as file_pointer:
            file_pointer.write(json.dumps(task_log or {}) + "\n")
