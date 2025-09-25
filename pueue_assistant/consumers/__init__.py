"""Pueue Notify Consumers package."""

from __future__ import annotations
from typing import Type
import pkgutil
import importlib


CONSUMER_LIST: list[Type["Consumer"]] = []


def register(cls: Type["Consumer"]) -> None:
    """Register a consumer class."""
    CONSUMER_LIST.append(cls)


from ._base import Consumer  # noqa: E402  # pylint: disable=C0413


for _finder, package_name, _ispkg in pkgutil.iter_modules(__path__):
    if not package_name.startswith("_"):
        importlib.import_module(f"{__name__}.{package_name}")

__all__ = ["Consumer", "CONSUMER_LIST"]
