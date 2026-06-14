"""User preference storage and management."""
import json
import os
from pathlib import Path
from dataclasses import dataclass, asdict, field
from typing import Optional
from rich.console import Console
from rich.prompt import Prompt, IntPrompt, Confirm

PREFS_FILE = Path.home() / ".rez_agent" / "preferences.json"
console = Console()


@dataclass
class UserPreferences:
    name: str = ""
    email: str = ""
    phone: str = ""
    party_size: int = 2
    preferred_time: str = "7:30 PM"
    cuisine_likes: list[str] = field(default_factory=list)
    cuisine_dislikes: list[str] = field(default_factory=list)
    dietary_restrictions: list[str] = field(default_factory=list)
    price_range: str = "$$"          # $, $$, $$$, $$$$
    neighborhoods: list[str] = field(default_factory=list)
    booking_platform: str = "opentable"  # opentable | resy
    opentable_email: str = ""
    opentable_password: str = ""
    resy_email: str = ""
    resy_password: str = ""
    yelp_api_key: str = ""
    anthropic_api_key: str = ""


def load_preferences() -> Optional[UserPreferences]:
    if not PREFS_FILE.exists():
        return None
    with open(PREFS_FILE) as f:
        data = json.load(f)
    return UserPreferences(**data)


def save_preferences(prefs: UserPreferences) -> None:
    PREFS_FILE.parent.mkdir(parents=True, exist_ok=True)
    with open(PREFS_FILE, "w") as f:
        json.dump(asdict(prefs), f, indent=2)


def collect_preferences() -> UserPreferences:
    console.print("\n[bold cyan]== Rez Agent Setup ==[/bold cyan]\n")
    console.print("Let's set up your dinner reservation preferences.\n")

    prefs = UserPreferences()

    prefs.name = Prompt.ask("[bold]Your full name[/bold]")
    prefs.email = Prompt.ask("[bold]Your email[/bold]")
    prefs.phone = Prompt.ask("[bold]Your phone number[/bold]")
    prefs.party_size = IntPrompt.ask("[bold]Party size[/bold]", default=2)
    prefs.preferred_time = Prompt.ask(
        "[bold]Preferred dinner time[/bold]", default="7:30 PM"
    )

    console.print("\n[bold yellow]Cuisine Preferences[/bold yellow]")
    cuisines_input = Prompt.ask(
        "Cuisines you [green]love[/green] (comma-separated, e.g. Italian, Japanese, Mexican)"
    )
    prefs.cuisine_likes = [c.strip() for c in cuisines_input.split(",") if c.strip()]

    dislikes_input = Prompt.ask(
        "Cuisines you [red]dislike[/red] (comma-separated, leave blank if none)",
        default="",
    )
    prefs.cuisine_dislikes = [c.strip() for c in dislikes_input.split(",") if c.strip()]

    dietary_input = Prompt.ask(
        "Dietary restrictions (e.g. vegetarian, gluten-free, leave blank if none)",
        default="",
    )
    prefs.dietary_restrictions = [d.strip() for d in dietary_input.split(",") if d.strip()]

    price_map = {"1": "$", "2": "$$", "3": "$$$", "4": "$$$$"}
    price_choice = Prompt.ask(
        "\n[bold]Price range[/bold] (1=$, 2=$$, 3=$$$, 4=$$$$)", default="2"
    )
    prefs.price_range = price_map.get(price_choice, "$$")

    neighborhoods_input = Prompt.ask(
        "\nPreferred NYC neighborhoods (comma-separated, leave blank for all NYC)",
        default="",
    )
    prefs.neighborhoods = [n.strip() for n in neighborhoods_input.split(",") if n.strip()]

    console.print("\n[bold yellow]Booking Platform[/bold yellow]")
    platform = Prompt.ask("Booking platform", choices=["opentable", "resy"], default="opentable")
    prefs.booking_platform = platform

    if platform == "opentable":
        prefs.opentable_email = Prompt.ask("OpenTable email")
        prefs.opentable_password = Prompt.ask("OpenTable password", password=True)
    else:
        prefs.resy_email = Prompt.ask("Resy email")
        prefs.resy_password = Prompt.ask("Resy password", password=True)

    console.print("\n[bold yellow]API Keys[/bold yellow]")
    prefs.yelp_api_key = Prompt.ask("Yelp Fusion API key")
    prefs.anthropic_api_key = Prompt.ask("Anthropic API key")

    save_preferences(prefs)
    console.print("\n[bold green]Preferences saved![/bold green]\n")
    return prefs
