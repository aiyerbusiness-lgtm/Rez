# Rez Agent — Autonomous NYC Dinner Reservation Booker

An autonomous AI agent powered by Claude that finds and books dinner reservations in NYC every day based on your taste preferences.

## How it works

```
You → taste preferences → Claude AI → Yelp search → picks best restaurant → books via OpenTable/Resy
```

1. **Setup**: You describe what you like (cuisines, price range, neighborhoods, dietary needs)
2. **Discovery**: Claude searches Yelp for top-rated restaurants matching your vibe
3. **Decision**: Claude picks the best option (highest rated, most reviewed, best fit)
4. **Booking**: Playwright automates the booking on OpenTable or Resy — no human needed

## Setup

### 1. Install dependencies

```bash
pip install -r requirements.txt
playwright install chromium
```

### 2. Get your API keys

| Key | Where to get it |
|-----|----------------|
| **Yelp Fusion API key** | [yelp.com/developers](https://www.yelp.com/developers) → Create App → API Key |
| **Anthropic API key** | [console.anthropic.com](https://console.anthropic.com) |

### 3. Create accounts

- **OpenTable**: [opentable.com](https://www.opentable.com) — free account
- **Resy**: [resy.com](https://resy.com) — free account (better for NYC hot spots)

### 4. Run setup

```bash
python main.py setup
```

This walks you through entering your preferences, API keys, and booking credentials. Everything is saved locally at `~/.rez_agent/preferences.json`.

## Usage

### Book a reservation right now (for tomorrow)

```bash
python main.py run
```

### Book for a specific date

```bash
python main.py run --date 2025-12-31
```

### Run the daily scheduler (books every day at 9 AM)

```bash
python main.py schedule
```

### Custom schedule time

```bash
python main.py schedule --time 08:00
```

Keep the scheduler running in the background (e.g. with `screen`, `tmux`, or as a systemd service).

## Preferences you can set

| Preference | Example |
|------------|---------|
| Cuisine likes | `Italian, Japanese, Mexican, Thai` |
| Cuisine dislikes | `Fast food, chains` |
| Dietary restrictions | `vegetarian, gluten-free` |
| Price range | `$` / `$$` / `$$$` / `$$$$` |
| Preferred time | `7:30 PM` |
| Party size | `2` |
| NYC neighborhoods | `West Village, SoHo, Tribeca` |
| Booking platform | `opentable` or `resy` |

## Architecture

```
main.py        CLI entry point (setup / run / schedule)
agent.py       Claude-powered agentic loop with tool use
restaurant.py  Yelp Fusion API — restaurant search & details
booking.py     Playwright browser automation — OpenTable & Resy
scheduler.py   Daily job runner using the `schedule` library
config.py      Preference storage (~/.rez_agent/preferences.json)
```

## Notes

- The agent books for **tomorrow** by default so you have same-day notice
- If a restaurant is fully booked, Claude will automatically try the next best option
- Bookings run headlessly (no browser window) — set `headless=False` in `booking.py` to watch
- Your credentials are stored locally and never sent anywhere except the booking platforms
