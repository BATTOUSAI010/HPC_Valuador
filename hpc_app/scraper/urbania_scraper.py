"""Scraper for Urbania portal.

Urbania is one of Peru's largest real estate listing platforms.  The
scraper outlined here provides a stub implementation that simulates
fetching data.  In a production application you would use Scrapy or
requests with BeautifulSoup to crawl listing pages, parse HTML and
extract structured data.  The simulation returns a handful of
mock listings for demonstration purposes.
"""

from __future__ import annotations

from typing import List, Dict, Any
import uuid

from .base_scraper import BaseScraper


class UrbaniaScraper(BaseScraper):
    name = "urbania"
    base_url = "https://urbania.pe"

    def fetch_listings(self, district: str, property_type: str, operation: str) -> List[Dict[str, Any]]:
        """Return simulated listings for the given filters.

        In a real scraper you would construct search URLs, handle
        pagination and parse the HTML.  Here we generate a few
        example listings with randomized values to illustrate the
        expected output format.
        """
        listings: List[Dict[str, Any]] = []
        for i in range(3):
            property_id = str(uuid.uuid4())
            listings.append(
                {
                    "source": self.name,
                    "address": f"Av. Fake {i+1}, {district}",
                    "district": district,
                    "property_type": property_type,
                    "operation": operation,
                    "area": 80 + i * 5,
                    "bedrooms": 2 + i,
                    "bathrooms": 2,
                    "parking": 1,
                    "age": 5 + i,
                    "price": 400_000 + i * 50_000,
                    "currency": "PEN",
                    "url": f"{self.base_url}/inmueble/{property_id}",
                }
            )
        return listings
