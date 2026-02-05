"""Base scraper class for property listings.

Each portal scraper should inherit from this class and implement the
`fetch_listings` method.  The method should return a list of
dictionaries, one per listing.  Each dictionary should contain
fields such as address, district, property_type, operation, area,
bedrooms, bathrooms, parking, age, price, currency and URL.  The
ETL pipeline will handle deduplication and normalization.

Scraping real websites may be subject to legal and ethical
considerations.  The code here is a placeholder and does not perform
actual scraping.  Instead, it demonstrates the structure and
techniques you would use with a library like Scrapy or requests.
"""

from __future__ import annotations

from typing import List, Dict, Any
import random
import time


class BaseScraper:
    """Abstract base class for all portal scrapers."""

    name: str = "base"
    base_url: str = ""

    def fetch_listings(self, district: str, property_type: str, operation: str) -> List[Dict[str, Any]]:
        """Fetch listings from the portal.

        Subclasses must override this method.  It should perform
        pagination, rotate user agents and respect delays to avoid
        blocking.  The method returns a list of raw listing
        dictionaries.
        """
        raise NotImplementedError

    @staticmethod
    def _simulate_network_delay() -> None:
        """Simulate network delay to avoid rapid-fire requests."""
        time.sleep(random.uniform(1.0, 3.0))
