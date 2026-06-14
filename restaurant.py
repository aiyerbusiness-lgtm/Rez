"""Yelp Fusion API integration for NYC restaurant discovery."""
import requests
from dataclasses import dataclass
from typing import Optional
from rich.console import Console

YELP_SEARCH_URL = "https://api.yelp.com/v3/businesses/search"

console = Console()

PRICE_MAP = {"$": "1", "$$": "2", "$$$": "3", "$$$$": "4"}


@dataclass
class Restaurant:
    id: str
    name: str
    cuisine: str
    address: str
    neighborhood: str
    rating: float
    review_count: int
    price: str
    phone: str
    url: str
    opentable_url: Optional[str] = None


def search_restaurants(
    api_key: str,
    cuisines: list[str],
    price_range: str,
    neighborhoods: list[str],
    party_size: int = 2,
    limit: int = 20,
) -> list[Restaurant]:
    headers = {"Authorization": f"Bearer {api_key}"}
    location = "New York, NY"
    price_level = PRICE_MAP.get(price_range, "2")

    all_results: list[Restaurant] = []

    search_terms = cuisines if cuisines else ["restaurant"]
    search_locations = neighborhoods if neighborhoods else [location]

    for term in search_terms:
        for loc in search_locations:
            search_loc = f"{loc}, New York, NY" if loc != location else location
            params = {
                "term": f"{term} restaurant",
                "location": search_loc,
                "limit": limit,
                "price": price_level,
                "sort_by": "rating",
                "categories": "restaurants",
            }
            try:
                resp = requests.get(YELP_SEARCH_URL, headers=headers, params=params, timeout=10)
                resp.raise_for_status()
                businesses = resp.json().get("businesses", [])
                for biz in businesses:
                    categories = [c["title"] for c in biz.get("categories", [])]
                    cuisine_label = categories[0] if categories else term
                    loc_data = biz.get("location", {})
                    neighborhood = loc_data.get("city", "NYC")

                    restaurant = Restaurant(
                        id=biz["id"],
                        name=biz["name"],
                        cuisine=cuisine_label,
                        address=", ".join(
                            filter(None, [
                                loc_data.get("address1"),
                                loc_data.get("city"),
                                loc_data.get("state"),
                            ])
                        ),
                        neighborhood=neighborhood,
                        rating=biz.get("rating", 0),
                        review_count=biz.get("review_count", 0),
                        price=biz.get("price", price_range),
                        phone=biz.get("phone", ""),
                        url=biz.get("url", ""),
                    )
                    all_results.append(restaurant)
            except requests.RequestException as e:
                console.print(f"[yellow]Yelp search warning: {e}[/yellow]")

    # Deduplicate by restaurant ID and sort by rating
    seen: set[str] = set()
    unique: list[Restaurant] = []
    for r in sorted(all_results, key=lambda x: x.rating, reverse=True):
        if r.id not in seen:
            seen.add(r.id)
            unique.append(r)

    return unique


def get_restaurant_details(api_key: str, restaurant_id: str) -> dict:
    headers = {"Authorization": f"Bearer {api_key}"}
    url = f"https://api.yelp.com/v3/businesses/{restaurant_id}"
    try:
        resp = requests.get(url, headers=headers, timeout=10)
        resp.raise_for_status()
        return resp.json()
    except requests.RequestException:
        return {}
