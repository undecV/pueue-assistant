"""
A terminal-based assistant for monitoring and displaying the status of tasks
managed by Pueue, using a rich TUI (Textual User Interface) built with the
Textual and Rich libraries.
"""

import logging
# from pathlib import Path
import subprocess
import json
from typing import Any
from datetime import datetime, timedelta, timezone
import time

import click
from rich.logging import RichHandler
from rich.table import Table
from textual.app import App, ComposeResult
from textual.widgets import Footer, Header, Static
from textual.containers import ScrollableContainer
from textual.timer import Timer
from textual.binding import Binding


log: logging.Logger = logging.getLogger(__name__)

if __name__ == "__main__":
    log.setLevel(logging.DEBUG)

    console_handler = RichHandler()
    console_handler.setFormatter(logging.Formatter("%(message)s"))
    log.addHandler(console_handler)


def pueue_status() -> Table:
    """Live print pueue status."""
    fetch_time = time.time_ns()
    try:
        out = subprocess.check_output("pueue status --json")
    except subprocess.CalledProcessError as exception:
        raise exception
    data = json.loads(out)

    # target_file = Path(os.getenv("LOCALAPPDATA")) / "pueue" / "state.json"
    # data: dict | None = None
    # while not data:
    #     try:
    #         with target_file.open("r") as file_pointer:
    #             data = json.load(file_pointer)
    #     except json.JSONDecodeError:
    #         log.warning("JSON Decode Failed.")
    #         time.sleep(0.5)
    #         continue

    assert isinstance(data, dict)

    fetch_time = time.time_ns() - fetch_time
    render_time = time.time_ns()

    rainbow = ["red", "green", "yellow", "blue", "magenta", "cyan"]

    groups: dict[str, dict[str, Any]] = {}

    for group_index, (group_name, group_info) in enumerate(
        data["groups"].items()
    ):
        group_info["color"] = rainbow[group_index % len(rainbow)]
        groups[group_name] = group_info

    table = Table(expand=True)
    table.add_column("ID", justify="right")
    table.add_column("Group")
    table.add_column("Label", ratio=2, no_wrap=True)
    table.add_column("Status")
    table.add_column("Start")
    table.add_column("End")
    table.add_column("Delta")

    for task in reversed(data["tasks"].values()):
        group: str = task["group"]
        status, start, end, cost = task_status_formatter(task["status"])
        row = [
            str(task["id"]),
            f"[{groups[group]["color"]}]{group}[/]",
            task["label"] or task["command"],
            status,
            start,
            end,
            cost,
        ]
        table.add_row(*row)
    render_time = time.time_ns() - render_time
    print("fetch_time", fetch_time)
    print("render_time", render_time)
    table.caption = (
        f"Now: {datetime.now().isoformat()}, "
        f"Fetch: {fetch_time} ns, Render: {render_time} ns"
    )
    return table


def task_status_formatter(status: dict[str, Any]) -> tuple[str, str, str, str]:
    """
    Args:
        "status": {
            "Done": {
                "enqueued_at": "2025-05-22T19:15:55.315124900+08:00",
                "start": "2025-05-22T19:15:55.427679500+08:00",
                "end": "2025-05-22T19:16:19.090254200+08:00",
                "result": "Success"
            }
        }

    Returns:
        tuple[str, str, str, str]: status, start, end, cost
    """

    def time_formatter(t: datetime) -> str:
        return t.time().isoformat("seconds")

    def timedelta_formatter(delta: timedelta) -> str:
        return "+" + str(delta)

    def task_time_formatter(
        start: str | None = None, end: str | None = None
    ) -> tuple[str, str, str]:
        start_string: str = ""
        end_string: str = ""
        cost_string: str = ""

        start_time = None if not start else datetime.fromisoformat(start)
        start_string = "" if not start_time else time_formatter(start_time)
        end_time = None if not end else datetime.fromisoformat(end)
        end_string = "" if not end_time else time_formatter(end_time)

        match start_time, end_time:
            case datetime(), datetime():
                cost_string = timedelta_formatter(end_time - start_time)
            case datetime(), None:
                cost_string = timedelta_formatter(
                    datetime.now(timezone.utc) - start_time
                )

        return start_string, end_string, cost_string

    match status:
        case {"Queued": {"enqueued_at": _}}:
            return "[yellow]Queued[/]", "", "", ""

        case {"Running": {"enqueued_at": _, "start": start}}:
            return "[cyan]Running[/]", *task_time_formatter(start)

        case {
            "Done": {
                "enqueued_at": _,
                "start": start,
                "end": end,
                "result": {"Failed": exitcode},
            }
        }:
            return f"[red]Failed: {exitcode}[/]", *task_time_formatter(
                start, end
            )

        case {
            "Done": {
                "enqueued_at": _,
                "start": start,
                "end": end,
                "result": "Success",
            }
        }:
            return "[green]Success[/]", *task_time_formatter(start, end)

        case {
            "Done": {
                "enqueued_at": _,
                "start": start,
                "end": end,
                "result": {"FailedToSpawn": message},
            }
        }:
            return f"[red]FailedToSpawn: {message}[/]", *task_time_formatter(
                start, end
            )
        case _:
            return repr(status), "", "", ""


class PueueStatusApp(App):
    """A Textual app to show Pueue status."""

    interval: float
    update_timer: Timer
    is_update_timer_running: bool
    static: Static

    BINDINGS = [
        Binding("q", "quit", "Quit the app"),
        Binding("n", "change_interval()", "Change update interval"),
        Binding("p", "toggle_update()", "Pause / Resume"),
    ]

    intervals: list[float] = [0.5, 1.0, 1.5, 2.0, 3.0, 5.0]

    def __init__(self, interval: float = 2.0):
        super().__init__()
        self.interval = interval
        self.title = "Pueue Status"
        self.sub_title = f"Interval: {self.interval}"

    def compose(self) -> ComposeResult:
        """Create child widgets for the app."""
        yield Header(icon="📥", show_clock=True)
        self.static = Static()
        yield ScrollableContainer(self.static)
        yield Footer()

    def on_mount(self) -> None:
        """on_mount"""
        self.update_timer = self.set_interval(
            self.interval, self.action_update_static
        )
        self.is_update_timer_running = True
        self.action_update_static()

    def action_update_static(self) -> None:
        """update_table"""
        self.static.update(pueue_status())

    def action_toggle_update(self) -> None:
        """toggle_update"""
        if self.is_update_timer_running:
            self.update_timer.pause()
            self.is_update_timer_running = False
            self.sub_title = "Interval: Paused"
        else:
            self.update_timer.resume()
            self.is_update_timer_running = True
            self.sub_title = f"Interval: {self.interval}"

    def action_change_interval(self) -> None:
        """change_interval"""
        index = (
            0
            if self.interval not in self.intervals
            else self.intervals.index(self.interval)
        )
        self.interval = self.intervals[(index + 1) % len(self.intervals)]
        self.update_timer.stop()
        self.update_timer = self.set_interval(
            self.interval, self.action_update_static
        )
        self.is_update_timer_running = True
        self.sub_title = f"Interval: {self.interval}"


CONTEXT_SETTINGS = {"help_option_names": ["--help", "-h"]}


@click.command(context_settings=CONTEXT_SETTINGS)
@click.option(
    "-n",
    "--interval",
    "interval",
    default=2.0,
    type=click.FloatRange(0.1, 60, clamp=True),
)
@click.option(
    "-v",
    "--verbose",
    "verbose",
    count=True,
    help="Increase verbosity (-v for INFO, -vv for DEBUG)",
)
def cli(interval: float, verbose: int):
    """Print pueue status."""
    log.setLevel(
        [logging.WARNING, logging.INFO, logging.DEBUG][min(verbose, 2)]
    )

    log.debug("Argument: interval = %r", interval)
    log.debug("Argument: verbose = %r", verbose)

    app = PueueStatusApp(interval)
    app.run()


if __name__ == "__main__":
    cli.main()
    # import sys

    # if len(sys.argv) == 1:
    #     cli.main(["--help"])
    # else:
    #     cli.main()
