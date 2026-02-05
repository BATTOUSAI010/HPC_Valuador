"""Scraper for Adondevivir portal.

This module defines a stub scraper for Adondevivir.  The interface is
identical to other scrapers: call `fetch_listings` with a district,
property type and operation to obtain raw listing dictionaries.  In
a full implementation you would crawl the site with proper delays and
header rotation to avoid being blocked.
"""

from __future__ import annotations

from typing import List, Dict, Any
import uuid

from .base_scraper import BaseScraper


class AdondeVivirScraper(BaseScraper):
    name = "adondevivir"
    base_url = "https://www.adondevivir.com"

    def fetch_listings(self, district: str, property_type: str, operation: str) -> List[Dict[str, Any]]:
        listings: List[Dict[str, Any]] = []
        for i in range(3):
            property_id = str(uuid.uuid4())
            listings.append(
                {
                    "source": self.name,
                    "address": f"Calle Falsa {i+10}, {district}",
                    "district": district,
                    "property_type": property_type,
                    "operation": operation,
                    "area": 70 + i * 10,
                    "bedrooms": 1 + i,
                    "bathrooms": 1 + (i % 2),
                    "parking": i % 3,
                    "age": 10 + i,
                    "price": 350_000 + i * 75_000,
                    "currency": "PEN",
                    "url": f"{self.base_url}/inmueble/{property_id}",
                }
            )
        return listings
