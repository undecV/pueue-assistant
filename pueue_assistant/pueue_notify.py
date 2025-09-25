"""Pueue Notify - Pueue callback for make some noise."""

from __future__ import annotations
import json
import logging
import subprocess
from typing import Any, cast
from pathlib import Path
from dataclasses import dataclass
import os

import click
from click_default_group import DefaultGroup
from rich.logging import RichHandler
from omegaconf import DictConfig, OmegaConf

from .consumers import CONSUMER_LIST
from .consumers._base import Consumer


logger = logging.getLogger(__name__)


def setup_logging(verbose: int = 0) -> None:
    """Configure root logger with RichHandler and the requested level.

    This is safe to call multiple times; it will replace root handlers so the
    output format is predictable when running as an installed entry point.
    """
    root = logging.getLogger()
    # determine level from verbosity
    level: int = logging.WARNING
    match verbose:
        case 0:
            level = logging.WARNING
        case 1:
            level = logging.INFO
        case _:
            level = logging.DEBUG

    root.setLevel(level)
    # replace handlers so we get Rich output when used as entrypoint
    root.handlers.clear()
    rich_handler = RichHandler(rich_tracebacks=True)
    rich_handler.setFormatter(logging.Formatter("%(message)s", datefmt="[%X]"))
    root.addHandler(rich_handler)

    # Fun easter-egg for extremely verbose users
    if verbose >= 5:
        logger.debug("Logging module now has Super Cow Powers.")


class PueueNotify:
    """Main program class."""
    consumers: list[Consumer] = []
    config: PueueNotify.Config

    @dataclass
    class Config:
        """Configuration for the main program."""

    def __init__(self, config_file_path: Path) -> None:
        """Initialize the program with the given configuration.

        Args:
            config_file_path (Path): Path to the configuration file.
        """

        # Load config from file
        loaded_config: DictConfig = OmegaConf.create()
        try:
            loaded_config = cast(DictConfig, OmegaConf.load(config_file_path))
            OmegaConf.resolve(loaded_config)
        except FileNotFoundError:
            logger.warning("Config file \"%s\" does not exist.",
                           config_file_path)
            logger.warning("Default config will be used.")
        except Exception as exception:  # pylint: disable=broad-except
            logger.error("Failed to load config file \"%s\": %s",
                         config_file_path, exception)
            logger.warning("Default config will be used.")

        logger.debug("Loaded config: (%s) %s",
                     type(loaded_config), loaded_config)

        # Parse main config
        self.config = PueueNotify.Config()
        try:
            self.config = cast(
                PueueNotify.Config,
                OmegaConf.to_object(OmegaConf.merge(
                    OmegaConf.structured(PueueNotify.Config),
                    loaded_config.get("main", {}) or {},  # in case of None
                ))
            )
        except Exception as exception:  # pylint: disable=broad-except
            logger.error("Failed to load main config: %s", exception)
            logger.warning("Default main config will be used.")

        logger.debug("Main config: %r", self.config)

        # Parse consumer configs and initialize consumers
        for consumer_class in CONSUMER_LIST:
            logger.debug("Initializing consumer: [%s]",
                         consumer_class.__name__)

            consumer_config = consumer_class.Config()
            try:
                consumer_config = cast(Consumer.Config, OmegaConf.to_object(
                    OmegaConf.merge(
                        OmegaConf.structured(consumer_class.Config),
                        loaded_config.get(consumer_class.__name__, {}) or {},
                    )
                ))
            except Exception as exception:  # pylint: disable=broad-except
                logger.error(
                    "Failed to load consumer [%s] config: %s",
                    consumer_class.__name__, exception
                )
                logger.warning("Default consumer [%s] config will be used.",
                               consumer_class.__name__)

            logger.debug("Consumer [%s] pre-init config: %r",
                         consumer_class.__name__, consumer_config)

            consumer = consumer_class(consumer_config)

            logger.debug("Consumer [%s] post-init config: %r",
                         consumer.__class__.__name__, consumer.config)

            self.consumers.append(consumer)

    def run(
        self,
        id_: int,
        command: str | None = None,
        path: str | None = None,
        result: str | None = None,
        exit_code: int | None = None,
        group: str | None = None,
        start: int | None = None,
        end: int | None = None
    ) -> None:
        """Run the main program logic."""

        task_log: dict[str, Any] | None = None
        # Fetch status from pueue
        try:
            logger.debug("Fetching log for task \"%d\".", id_)
            output = subprocess.check_output(
                ["pueue", "log", str(id_), "--json"], text=True
            )
            task_log = cast(dict[str, Any], json.loads(output))
        except subprocess.CalledProcessError as exception:
            logger.error("Failed to fetch log for task %d: %s", id_, exception)
            return
        except json.JSONDecodeError:
            logger.error("Invalid JSON from pueue log %d.", id_)
            return

        if not task_log:
            logger.warning(
                "There are no finished tasks for your specified ids."
            )

        # `task_log` is None when fetching was failed.
        # `task_log` could be {} when there is no log for the task.

        for consumer in self.consumers:
            if consumer.config.enable:
                logger.info("Running consumer: [%s]",
                            consumer.__class__.__name__)
                try:
                    consumer.consume(id_, command, path, result,
                                     exit_code, group, start, end, task_log)
                except Exception as exception:  # pylint: disable=broad-except
                    logger.error(
                        "Consumer [%s] failed: %s",
                        consumer.__class__.__name__, exception
                    )


CONTEXT_SETTINGS = {"help_option_names": ["--help", "-h"]}


@click.group(
    cls=DefaultGroup,
    default="call",
    default_if_no_args=True,
    context_settings=CONTEXT_SETTINGS
)
def cli() -> None:
    """Pueue Notify - Pueue callback for make some noise."""


DEFAULT_OUTPUT_PATH = "%APPDATA%/pueue-assistant/config.example.yaml"


@cli.command(context_settings=CONTEXT_SETTINGS)
@click.option("--output", "-o", "output",
              type=click.Path(exists=False, writable=True, path_type=Path),
              help="Path to the output configuration file. "
              "Defaults to \"%APPDATA%/pueue-assistant/config.example.yaml\"")
def init(output: Path | None) -> None:
    """Generate initial config file."""

    # Default config output path:
    #   "%APPDATA%/pueue-assistant/config.example.yaml"
    if output is None:
        expanded = os.path.expanduser(os.path.expandvars(DEFAULT_OUTPUT_PATH))
        output = Path(expanded)

    print(f"Making config file at \"{output}\".")

    output.parent.mkdir(parents=True, exist_ok=True)

    default_config: dict[str, Any] = {}
    # main defaults

    main_config = OmegaConf.structured(PueueNotify.Config)
    if main_config:
        default_config["main"] = OmegaConf.to_container(
            main_config, resolve=True
        )
    # each consumer defaults
    for consumer_cls in CONSUMER_LIST:
        default_config[consumer_cls.__name__] = OmegaConf.to_container(
            OmegaConf.structured(consumer_cls.Config), resolve=True
        )

    logger.debug("Default config: %r", default_config)
    cfg = OmegaConf.create(default_config)
    output.write_text(OmegaConf.to_yaml(cfg), encoding="utf-8")
    logger.info("Generated config file at %s", output)


DEFAULT_CONFIG_PATH = "%APPDATA%/pueue-assistant/config.yaml"


@cli.command(context_settings=CONTEXT_SETTINGS)
@click.option("--id", "id_", required=True, type=int,
              help="Pueue callback variable.")
@click.option("--command", default=None,
              help="Pueue callback variable.")
@click.option("--path", default=None,
              help="Pueue callback variable.")
@click.option("--result", default=None,
              help="Pueue callback variable.")
@click.option("--exit-code", "exit_code", type=int, default=None,
              help="Pueue callback variable.")
@click.option("--group", default=None,
              help="Pueue callback variable.")
@click.option("--start", type=int, default=None,
              help="Pueue callback variable.")
@click.option("--end", type=int, default=None,
              help="Pueue callback variable.")
@click.option("--config", "-c", "config_file_path",
              type=click.Path(exists=True, readable=True, path_type=Path),
              help="Path to the configuration file. "
              f"Defaults to \"{DEFAULT_CONFIG_PATH}\"")
@click.option("-v", "--verbose", count=True, help="Increase verbosity.")
def call(
    id_: int,
    command: str | None = None,
    path: str | None = None,
    result: str | None = None,
    exit_code: int | None = None,
    group: str | None = None,
    start: int | None = None,
    end: int | None = None,
    config_file_path: Path | None = None,
    verbose: int = 0
) -> None:
    """Pueue callback entry point."""
    setup_logging(verbose)

    logger.debug("Arguments: id = %r", id_)
    logger.debug("Arguments: config_file_path = %r", config_file_path)
    logger.debug("Arguments: verbose = %r", verbose)
    logger.debug("Loaded consumers: %r",
                 [cls.__name__ for cls in CONSUMER_LIST])

    # Default config path:
    #   "%APPDATA%/pueue-assistant/config.yaml"
    if config_file_path is None:
        expanded = os.path.expanduser(os.path.expandvars(DEFAULT_CONFIG_PATH))
        config_file_path = Path(expanded)

    logger.debug("Config file path: %r", config_file_path)

    app = PueueNotify(config_file_path)
    app.run(id_, command, path, result, exit_code, group, start, end)


if __name__ == "__main__":
    cli.main()
