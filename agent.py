"""Claude-powered autonomous reservation agent."""
import asyncio
import json
from datetime import date, timedelta
from typing import Any

import anthropic
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from config import UserPreferences
from restaurant import Restaurant, search_restaurants, get_restaurant_details
from booking import book_reservation, BookingResult

console = Console()

# Tool definitions for Claude
TOOLS: list[dict] = [
    {
        "name": "search_restaurants",
        "description": (
            "Search for NYC restaurants on Yelp matching the user's cuisine preferences, "
            "price range, and neighborhood. Returns a ranked list of candidates."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "cuisines": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Cuisine types to search for (e.g. ['Italian', 'Japanese'])",
                },
                "price_range": {
                    "type": "string",
                    "enum": ["$", "$$", "$$$", "$$$$"],
                    "description": "Price range symbol",
                },
                "neighborhoods": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "NYC neighborhoods to search in (empty = all NYC)",
                },
            },
            "required": ["cuisines", "price_range"],
        },
    },
    {
        "name": "get_restaurant_details",
        "description": "Fetch detailed info (hours, attributes, photos) for a specific restaurant by its Yelp ID.",
        "input_schema": {
            "type": "object",
            "properties": {
                "restaurant_id": {"type": "string", "description": "Yelp business ID"},
            },
            "required": ["restaurant_id"],
        },
    },
    {
        "name": "book_reservation",
        "description": (
            "Book a dinner reservation at the chosen restaurant using the user's preferred "
            "booking platform (OpenTable or Resy)."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "restaurant_name": {"type": "string"},
                "reservation_date": {
                    "type": "string",
                    "description": "ISO date string YYYY-MM-DD",
                },
                "preferred_time": {
                    "type": "string",
                    "description": "Time like '7:30 PM'",
                },
            },
            "required": ["restaurant_name", "reservation_date", "preferred_time"],
        },
    },
]


def _restaurants_to_text(restaurants: list[Restaurant]) -> str:
    lines = []
    for i, r in enumerate(restaurants[:10], 1):
        lines.append(
            f"{i}. {r.name} | {r.cuisine} | {r.price} | {r.rating}★ ({r.review_count} reviews) | {r.address}"
        )
    return "\n".join(lines)


def _handle_tool_call(
    tool_name: str,
    tool_input: dict[str, Any],
    prefs: UserPreferences,
    target_date: date,
) -> Any:
    if tool_name == "search_restaurants":
        restaurants = search_restaurants(
            api_key=prefs.yelp_api_key,
            cuisines=tool_input.get("cuisines", prefs.cuisine_likes),
            price_range=tool_input.get("price_range", prefs.price_range),
            neighborhoods=tool_input.get("neighborhoods", prefs.neighborhoods),
            party_size=prefs.party_size,
        )
        if not restaurants:
            return {"error": "No restaurants found. Try different criteria."}
        return {"restaurants": [
            {
                "id": r.id,
                "name": r.name,
                "cuisine": r.cuisine,
                "address": r.address,
                "rating": r.rating,
                "review_count": r.review_count,
                "price": r.price,
            }
            for r in restaurants[:15]
        ]}

    elif tool_name == "get_restaurant_details":
        details = get_restaurant_details(prefs.yelp_api_key, tool_input["restaurant_id"])
        return details or {"error": "Could not fetch details"}

    elif tool_name == "book_reservation":
        platform = prefs.booking_platform
        email = prefs.opentable_email if platform == "opentable" else prefs.resy_email
        password = prefs.opentable_password if platform == "opentable" else prefs.resy_password

        res_date_str = tool_input.get("reservation_date", target_date.isoformat())
        try:
            res_date = date.fromisoformat(res_date_str)
        except ValueError:
            res_date = target_date

        result: BookingResult = asyncio.run(
            book_reservation(
                platform=platform,
                restaurant_name=tool_input["restaurant_name"],
                party_size=prefs.party_size,
                reservation_date=res_date,
                preferred_time=tool_input.get("preferred_time", prefs.preferred_time),
                email=email,
                password=password,
                name=prefs.name,
                phone=prefs.phone,
            )
        )
        if result.success:
            return {
                "success": True,
                "restaurant": result.restaurant_name,
                "date": result.date,
                "time": result.time,
                "party_size": result.party_size,
                "confirmation_number": result.confirmation_number,
            }
        else:
            return {"success": False, "error": result.error}

    return {"error": f"Unknown tool: {tool_name}"}


def run_agent(prefs: UserPreferences, target_date: date | None = None) -> None:
    if target_date is None:
        target_date = date.today() + timedelta(days=1)

    client = anthropic.Anthropic(api_key=prefs.anthropic_api_key)

    dislikes_clause = (
        f" Avoid: {', '.join(prefs.cuisine_dislikes)}." if prefs.cuisine_dislikes else ""
    )
    dietary_clause = (
        f" Dietary restrictions: {', '.join(prefs.dietary_restrictions)}." if prefs.dietary_restrictions else ""
    )
    neighborhood_clause = (
        f" Preferred neighborhoods: {', '.join(prefs.neighborhoods)}." if prefs.neighborhoods else " Anywhere in NYC."
    )

    system_prompt = f"""You are an autonomous NYC dinner reservation agent. Your job is to:
1. Search for excellent restaurants matching the user's preferences
2. Pick the single best option based on rating, reviews, and fit
3. Book a reservation for that restaurant

User preferences:
- Cuisine likes: {', '.join(prefs.cuisine_likes) or 'any'}
- Price range: {prefs.price_range}
- Party size: {prefs.party_size}
- Preferred time: {prefs.preferred_time}
{dislikes_clause}{dietary_clause}{neighborhood_clause}

Be decisive. Search, pick the best restaurant (highest rated, best reviewed, matching preferences),
then immediately book it. Do not ask for confirmation — just book it.
Target date: {target_date.isoformat()}"""

    messages: list[dict] = [
        {
            "role": "user",
            "content": (
                f"Please find and book a dinner reservation for {target_date.strftime('%A, %B %d, %Y')}. "
                f"Party of {prefs.party_size} at {prefs.preferred_time}."
            ),
        }
    ]

    console.print(Panel(
        f"[bold cyan]Rez Agent[/bold cyan] — booking dinner for [yellow]{target_date.strftime('%B %d, %Y')}[/yellow]",
        expand=False,
    ))

    # Agentic loop
    while True:
        response = client.messages.create(
            model="claude-opus-4-8",
            max_tokens=4096,
            system=system_prompt,
            tools=TOOLS,
            messages=messages,
        )

        # Collect text output
        for block in response.content:
            if block.type == "text" and block.text:
                console.print(f"[dim]{block.text}[/dim]")

        # Check stop condition
        if response.stop_reason == "end_turn":
            console.print("[bold green]Agent finished.[/bold green]")
            break

        if response.stop_reason != "tool_use":
            console.print(f"[yellow]Unexpected stop reason: {response.stop_reason}[/yellow]")
            break

        # Process tool calls
        tool_results = []
        for block in response.content:
            if block.type != "tool_use":
                continue

            console.print(f"[bold blue]→ Tool:[/bold blue] {block.name}")
            console.print(f"  [dim]{json.dumps(block.input, indent=2)}[/dim]")

            result = _handle_tool_call(block.name, block.input, prefs, target_date)

            # Pretty-print booking results
            if block.name == "book_reservation":
                _display_booking_result(result)

            tool_results.append({
                "type": "tool_result",
                "tool_use_id": block.id,
                "content": json.dumps(result),
            })

        # Append assistant turn + tool results
        messages.append({"role": "assistant", "content": response.content})
        messages.append({"role": "user", "content": tool_results})


def _display_booking_result(result: dict) -> None:
    if result.get("success"):
        table = Table(title="Reservation Confirmed", style="green")
        table.add_column("Field", style="bold")
        table.add_column("Value")
        table.add_row("Restaurant", result.get("restaurant", ""))
        table.add_row("Date", result.get("date", ""))
        table.add_row("Time", result.get("time", ""))
        table.add_row("Party Size", str(result.get("party_size", "")))
        table.add_row("Confirmation #", result.get("confirmation_number", "N/A"))
        console.print(table)
    else:
        console.print(f"[bold red]Booking failed:[/bold red] {result.get('error', 'Unknown error')}")
