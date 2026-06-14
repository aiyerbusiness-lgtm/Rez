"""Browser-based reservation booking via Playwright."""
import asyncio
import re
from dataclasses import dataclass
from typing import Optional
from datetime import datetime, date

from playwright.async_api import async_playwright, Browser, Page, TimeoutError as PlaywrightTimeout
from rich.console import Console

console = Console()


@dataclass
class BookingResult:
    success: bool
    restaurant_name: str
    date: str
    time: str
    party_size: int
    confirmation_number: Optional[str] = None
    error: Optional[str] = None


async def _opentable_book(
    page: Page,
    restaurant_name: str,
    party_size: int,
    reservation_date: date,
    preferred_time: str,
    email: str,
    password: str,
    name: str,
    phone: str,
) -> BookingResult:
    date_str = reservation_date.strftime("%Y-%m-%d")

    try:
        # Search for the restaurant on OpenTable
        search_url = (
            f"https://www.opentable.com/s?term={requests_encode(restaurant_name)}"
            f"&covers={party_size}&dateTime={date_str}T{_to_24h(preferred_time)}"
        )
        await page.goto(search_url, timeout=30_000)
        await page.wait_for_load_state("networkidle", timeout=15_000)

        # Click the first restaurant result
        first_result = page.locator('[data-test="restaurant-result"]').first
        await first_result.click(timeout=10_000)
        await page.wait_for_load_state("networkidle", timeout=15_000)

        # Select the closest available time slot
        time_btn = page.locator(f'[data-test="time-button"]:has-text("{preferred_time}")')
        if not await time_btn.count():
            time_btn = page.locator('[data-test="time-button"]').first
        await time_btn.click(timeout=10_000)
        await page.wait_for_load_state("networkidle", timeout=10_000)

        # Log in or fill guest details
        email_field = page.locator('input[name="email"], input[type="email"]').first
        if await email_field.is_visible():
            await email_field.fill(email)
            pwd_field = page.locator('input[name="password"], input[type="password"]').first
            if await pwd_field.is_visible():
                await pwd_field.fill(password)
                await page.locator('button[type="submit"]').first.click()
                await page.wait_for_load_state("networkidle", timeout=15_000)

        # Fill first/last name and phone if prompted
        first_name_field = page.locator('input[name="firstName"]')
        if await first_name_field.is_visible():
            parts = name.split(" ", 1)
            await first_name_field.fill(parts[0])
            if len(parts) > 1:
                await page.locator('input[name="lastName"]').fill(parts[1])

        phone_field = page.locator('input[name="phoneNumber"], input[name="phone"]').first
        if await phone_field.is_visible():
            await phone_field.fill(phone)

        # Complete the booking
        confirm_btn = page.locator('button:has-text("Complete reservation"), button:has-text("Confirm")')
        await confirm_btn.first.click(timeout=10_000)
        await page.wait_for_load_state("networkidle", timeout=20_000)

        # Grab confirmation number
        body_text = await page.inner_text("body")
        conf_match = re.search(r"(?:confirmation|booking)[^\d]*(\d{6,12})", body_text, re.I)
        conf_number = conf_match.group(1) if conf_match else "N/A"

        return BookingResult(
            success=True,
            restaurant_name=restaurant_name,
            date=date_str,
            time=preferred_time,
            party_size=party_size,
            confirmation_number=conf_number,
        )

    except PlaywrightTimeout as e:
        return BookingResult(
            success=False,
            restaurant_name=restaurant_name,
            date=date_str,
            time=preferred_time,
            party_size=party_size,
            error=f"Timeout: {e}",
        )
    except Exception as e:
        return BookingResult(
            success=False,
            restaurant_name=restaurant_name,
            date=date_str,
            time=preferred_time,
            party_size=party_size,
            error=str(e),
        )


async def _resy_book(
    page: Page,
    restaurant_name: str,
    party_size: int,
    reservation_date: date,
    preferred_time: str,
    email: str,
    password: str,
    name: str,
    phone: str,
) -> BookingResult:
    date_str = reservation_date.strftime("%Y-%m-%d")

    try:
        await page.goto("https://resy.com", timeout=30_000)
        await page.wait_for_load_state("networkidle", timeout=15_000)

        # Search
        search_input = page.locator('input[placeholder*="Search"], input[name="search"]').first
        await search_input.fill(restaurant_name)
        await page.wait_for_timeout(1500)

        suggestion = page.locator('[data-test="suggestion"], .search-suggestion').first
        await suggestion.click(timeout=10_000)
        await page.wait_for_load_state("networkidle", timeout=15_000)

        # Set date and party size
        date_input = page.locator('input[name="date"]').first
        if await date_input.is_visible():
            await date_input.fill(date_str)

        # Find and click the right time slot
        time_btn = page.locator(f'button:has-text("{preferred_time}")').first
        if not await time_btn.count():
            time_btn = page.locator(".ReservationButton, .timeslot-button").first
        await time_btn.click(timeout=10_000)
        await page.wait_for_load_state("networkidle", timeout=10_000)

        # Log in
        email_field = page.locator('input[type="email"]').first
        if await email_field.is_visible():
            await email_field.fill(email)
            pwd_field = page.locator('input[type="password"]').first
            await pwd_field.fill(password)
            await page.locator('button[type="submit"]').first.click()
            await page.wait_for_load_state("networkidle", timeout=15_000)

        # Confirm
        confirm_btn = page.locator('button:has-text("Reserve"), button:has-text("Book")').first
        await confirm_btn.click(timeout=10_000)
        await page.wait_for_load_state("networkidle", timeout=20_000)

        body_text = await page.inner_text("body")
        conf_match = re.search(r"(?:confirmation|booking)[^\d]*(\d{6,12})", body_text, re.I)
        conf_number = conf_match.group(1) if conf_match else "N/A"

        return BookingResult(
            success=True,
            restaurant_name=restaurant_name,
            date=date_str,
            time=preferred_time,
            party_size=party_size,
            confirmation_number=conf_number,
        )

    except PlaywrightTimeout as e:
        return BookingResult(
            success=False,
            restaurant_name=restaurant_name,
            date=date_str,
            time=preferred_time,
            party_size=party_size,
            error=f"Timeout: {e}",
        )
    except Exception as e:
        return BookingResult(
            success=False,
            restaurant_name=restaurant_name,
            date=date_str,
            time=preferred_time,
            party_size=party_size,
            error=str(e),
        )


async def book_reservation(
    platform: str,
    restaurant_name: str,
    party_size: int,
    reservation_date: date,
    preferred_time: str,
    email: str,
    password: str,
    name: str,
    phone: str,
    headless: bool = True,
) -> BookingResult:
    async with async_playwright() as pw:
        browser: Browser = await pw.chromium.launch(headless=headless)
        context = await browser.new_context(
            user_agent=(
                "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/120.0.0.0 Safari/537.36"
            )
        )
        page = await context.new_page()

        try:
            if platform == "opentable":
                result = await _opentable_book(
                    page, restaurant_name, party_size, reservation_date,
                    preferred_time, email, password, name, phone,
                )
            else:
                result = await _resy_book(
                    page, restaurant_name, party_size, reservation_date,
                    preferred_time, email, password, name, phone,
                )
        finally:
            await browser.close()

    return result


def _to_24h(time_str: str) -> str:
    """Convert '7:30 PM' to '19:30' for URL params."""
    try:
        t = datetime.strptime(time_str.strip(), "%I:%M %p")
        return t.strftime("%H:%M")
    except ValueError:
        return "19:30"


def requests_encode(s: str) -> str:
    from urllib.parse import quote_plus
    return quote_plus(s)
