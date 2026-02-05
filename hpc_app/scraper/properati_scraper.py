"""Scraper for Properati portal.

Properati is another real estate portal with listings across Latin
America.  As with other scrapers, this stub generates example
records.  In reality you would need to handle authentication,
pagination and API rate limits.
"""

from __future__ import annotations

from typing import List, Dict, Any
import uuid

from .base_scraper import BaseScraper


class ProperatiScraper(BaseScraper):
    name = "properati"
    base_url = "https://www.properati.com.pe"

    def fetch_listings(self, district: str, property_type: str, operation: str) -> List[Dict[str, Any]]:
        listings: List[Dict[str, Any]] = []
        for i in range(3):
            property_id = str(uuid.uuid4())
            listings.append(
                {
                    "source": self.name,
                    "address": f"Jr. Imaginario {i+20}, {district}",
                    "district": district,
                    "property_type": property_type,
                    "operation": operation,
                    "area": 60 + i * 8,
                    "bedrooms": 1 + i,
                    "bathrooms": 1 + (i % 2),
                    "parking": 1,
                    "age": 3 + i,
                    "price": 300_000 + i * 60_000,
                    "currency": "PEN",
                    "url": f"{self.base_url}/inmueble/{property_id}",
                }
            )
        return listings
