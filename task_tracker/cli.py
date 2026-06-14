"""CLI commands for the Task Tracker."""

from typing import Optional

import click
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

from . import __version__
from .db import add_task, complete_task, delete_task, get_stats, list_tasks

console = Console()
err_console = Console(stderr=True)

PRIORITY_STYLES = {
    "high": ("red", "🔴"),
    "medium": ("yellow", "🟡"),
    "low": ("green", "🟢"),
}

STATUS_STYLES = {
    "pending": ("bold yellow", "◻"),
    "done": ("bold green", "✅"),
}


def _format_tasks(tasks: list[dict]) -> Table:
    """Format a list of tasks into a Rich table."""
    table = Table(show_header=True, header_style="bold cyan", border_style="dim")
    table.add_column("#", style="dim", width=4)
    table.add_column("Description", min_width=30)
    table.add_column("Priority", width=10)
    table.add_column("Status", width=10)
    table.add_column("Created", width=20)

    for task in tasks:
        tid = str(task["id"])

        desc = task["description"]
        if len(desc) > 50:
            desc = desc[:47] + "..."

        priority = task.get("priority", "medium")
        pri_color, pri_icon = PRIORITY_STYLES.get(priority, ("white", "⚪"))
        priority_str = f"{pri_icon} {priority.capitalize()}"

        status = task.get("status", "pending")
        sta_color, sta_icon = STATUS_STYLES.get(status, ("white", "?"))
        status_str = f"{sta_icon} {status.capitalize()}"

        created = task.get("created_at", "")
        if created:
            created = str(created)[:19].replace("T", " ")

        table.add_row(
            tid,
            Text(desc),
            Text(priority_str, style=pri_color),
            Text(status_str, style=sta_color),
            Text(created, style="dim"),
        )

    return table


@click.group()
@click.version_option(__version__, prog_name="task")
def cli():
    """📋 Task Tracker — Manage your tasks with PostgreSQL persistence."""


@cli.command()
@click.argument("description")
@click.option(
    "--priority",
    "-p",
    type=click.Choice(["low", "medium", "high"]),
    default="medium",
    help="Task priority level",
)
def add(description: str, priority: str):
    """Add a new task."""
    task_id = add_task(description, priority)
    _, pri_icon = PRIORITY_STYLES.get(priority, ("", ""))
    console.print(
        f"✅ Added task #[bold]{task_id}[/] {pri_icon} {description} "
        f"([italic]{priority}[/])"
    )


@cli.command(name="list")
@click.option(
    "--status",
    "-s",
    type=click.Choice(["pending", "done"]),
    help="Filter by status",
)
def list_cmd(status: Optional[str]):
    """List tasks, optionally filtered by status."""
    tasks = list_tasks(status)
    if not tasks:
        console.print("[dim]No tasks found.[/]")
        return

    table = _format_tasks(tasks)
    status_label = f" ({status})" if status else ""
    console.print(f"\n[bold cyan]📋 Tasks{status_label}[/]")
    console.print(table)
    console.print(f"[dim]Total: {len(tasks)} task{'s' if len(tasks) != 1 else ''}[/]")


@cli.command()
@click.argument("task_id", type=int)
def done(task_id: int):
    """Mark a task as completed."""
    if complete_task(task_id):
        console.print(f"✅ Task #[bold]{task_id}[/] marked as done!")
    else:
        err_console.print(f"[red]❌ Task #[bold]{task_id}[/] not found or already done.[/]")


@cli.command()
@click.argument("task_id", type=int)
def delete(task_id: int):
    """Delete a task."""
    if delete_task(task_id):
        console.print(f"🗑️  Task #[bold]{task_id}[/] deleted.")
    else:
        err_console.print(f"[red]❌ Task #[bold]{task_id}[/] not found.[/]")


@cli.command()
def stats():
    """Show task statistics."""
    s = get_stats()
    total = s["total"]

    panel = Panel.fit(
        Text.assemble(
            ("📊 Task Statistics\n", "bold cyan"),
            ("\n"),
            (f"Total:       ", "dim"),
            (f"{total}\n", "bold"),
            (f"Pending:     ", "dim"),
            (f"{s['pending']} ", "bold yellow"),
            (f"({(s['pending'] / total * 100) if total else 0:.0f}%)\n"),
            (f"Done:        ", "dim"),
            (f"{s['done']} ", "bold green"),
            (f"({(s['done'] / total * 100) if total else 0:.0f}%)\n"),
            (f"\n", ""),
            ("Priority Breakdown (pending):\n", "italic"),
            (f"  🔴 High:   ", "red"),
            (f"{s['high_priority']}\n", "bold"),
            (f"  🟡 Medium: ", "yellow"),
            (f"{s['medium_priority']}\n", "bold"),
            (f"  🟢 Low:    ", "green"),
            (f"{s['low_priority']}", "bold"),
        ),
        title="Task Stats",
        border_style="cyan",
    )
    console.print(panel)
