#!/usr/bin/env python3
"""
Rez Agent — Autonomous NYC dinner reservation booker.

Usage:
  python main.py setup              # Configure preferences (first-time setup)
  python main.py run                # Book a reservation for tomorrow right now
  python main.py run --date 2025-12-31  # Book for a specific date
  python main.py schedule           # Start the daily scheduler (books every day at 9 AM)
  python main.py schedule --time 08:30  # Schedule at a custom time (HH:MM, 24h)
"""
import sys
import argparse
from datetime import date

from rich.console import Console
from rich.panel import Panel

console = Console()


def cmd_setup():
    from config import collect_preferences
    collect_preferences()


def cmd_run(target_date: date | None):
    from config import load_preferences
    from agent import run_agent

    prefs = load_preferences()
    if not prefs:
        console.print("[red]No preferences found. Run 'python main.py setup' first.[/red]")
        sys.exit(1)

    run_agent(prefs, target_date=target_date)


def cmd_schedule(run_time: str):
    from scheduler import start_scheduler
    start_scheduler(run_time=run_time)


def main():
    console.print(Panel.fit(
        "[bold cyan]Rez Agent[/bold cyan] — Autonomous NYC Dinner Reservation Booker",
        border_style="cyan",
    ))

    parser = argparse.ArgumentParser(description="Rez Agent — NYC dinner reservation booker")
    subparsers = parser.add_subparsers(dest="command")

    subparsers.add_parser("setup", help="First-time setup: configure your preferences")

    run_parser = subparsers.add_parser("run", help="Book a reservation right now")
    run_parser.add_argument(
        "--date",
        type=str,
        default=None,
        help="Target date YYYY-MM-DD (default: tomorrow)",
    )

    sched_parser = subparsers.add_parser("schedule", help="Run the daily scheduler")
    sched_parser.add_argument(
        "--time",
        type=str,
        default="09:00",
        help="Time to run daily in HH:MM 24h format (default: 09:00)",
    )

    args = parser.parse_args()

    if args.command == "setup":
        cmd_setup()
    elif args.command == "run":
        target = None
        if args.date:
            try:
                target = date.fromisoformat(args.date)
            except ValueError:
                console.print(f"[red]Invalid date format: {args.date}. Use YYYY-MM-DD.[/red]")
                sys.exit(1)
        cmd_run(target)
    elif args.command == "schedule":
        cmd_schedule(args.time)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
