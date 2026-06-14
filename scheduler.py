"""Daily scheduler — runs the agent once per day at a configured time."""
import time
import signal
import sys
from datetime import datetime, date, timedelta

import schedule
from rich.console import Console

from config import UserPreferences, load_preferences
from agent import run_agent

console = Console()
_shutdown = False


def _signal_handler(sig, frame):
    global _shutdown
    console.print("\n[yellow]Shutting down scheduler...[/yellow]")
    _shutdown = True


def _daily_job(prefs: UserPreferences) -> None:
    target = date.today() + timedelta(days=1)
    console.print(f"\n[bold cyan][{datetime.now().strftime('%Y-%m-%d %H:%M')}] Running daily reservation job[/bold cyan]")
    try:
        run_agent(prefs, target_date=target)
    except Exception as e:
        console.print(f"[bold red]Agent error:[/bold red] {e}")


def start_scheduler(run_time: str = "09:00") -> None:
    """Start the daily scheduler. run_time is HH:MM in 24h format."""
    prefs = load_preferences()
    if not prefs:
        console.print("[red]No preferences found. Run 'python main.py setup' first.[/red]")
        sys.exit(1)

    signal.signal(signal.SIGINT, _signal_handler)
    signal.signal(signal.SIGTERM, _signal_handler)

    schedule.every().day.at(run_time).do(_daily_job, prefs=prefs)

    console.print(f"[bold green]Scheduler started.[/bold green] Booking daily at [cyan]{run_time}[/cyan].")
    console.print("Press Ctrl+C to stop.\n")

    while not _shutdown:
        schedule.run_pending()
        time.sleep(30)

    console.print("[dim]Scheduler stopped.[/dim]")
