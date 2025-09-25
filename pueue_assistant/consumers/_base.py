"""Pueue Notify Consumer base class."""

from __future__ import annotations
from dataclasses import dataclass
from typing import Any


class Consumer:
    """Pueue Notify Consumer abstract base class."""
    config: Consumer.Config

    @dataclass
    class Config:
        """Configuration for a consumer. subclasses should extend this."""
        enable: bool = True

    def __init_subclass__(cls) -> None:
        """Automatically register subclass."""
        # avoid circular import
        from . import register  # pylint: disable=C0415
        register(cls)

    def __init__(self, config: Config | None = None) -> None:
        self.config = config or self.Config()

    def consume(
        self,
        id_: int,
        command: str | None = None,
        path: str | None = None,
        result: str | None = None,
        exit_code: int | None = None,
        group: str | None = None,
        start: int | None = None,
        end: int | None = None,
        task_log: dict[str, Any] | None = None
    ) -> None:
        """Consume a Pueue callback.

        Args:
            id_ (int): Callback argument from Pueue.
            command (str | None, optional): Callback argument from Pueue.
                Defaults to None.
            path (str | None, optional): Callback argument from Pueue.
                Defaults to None.
            result (str | None, optional): Callback argument from Pueue.
                Defaults to None.
            exit_code (int | None, optional): Callback argument from Pueue.
                Defaults to None.
            group (str | None, optional): Callback argument from Pueue.
                Defaults to None.
            start (int | None, optional): Callback argument from Pueue.
                Defaults to None.
            end (int | None, optional): Callback argument from Pueue.
                Defaults to None.
            task_log (dict[str, Any] | None, optional):
                Pueue task log for task `id_`.
                It could be None when fetching was failed.
                Defaults to None.

        Raises:
            NotImplementedError: Subclasses must implement this method.
        """
        raise NotImplementedError
