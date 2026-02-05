"""Task scheduler for the HPC App.

This script defines scheduled jobs to periodically run scrapers and
recompute valuations.  APScheduler is used to set up a cron‑like
schedule based on the configuration string.  Running this module as
a script will start the scheduler and block until terminated.
"""

from __future__ import annotations

from datetime import datetime
from typing import List

# APScheduler is optional; if it's not installed, the scheduler can still be imported
# and the run_scrapers/run_valuations functions can be executed manually.
try:
    from apscheduler.schedulers.blocking import BlockingScheduler  # type: ignore
    from apscheduler.triggers.cron import CronTrigger  # type: ignore
except ImportError:
    # Provide fallbacks so that this module can be imported even if APScheduler is missing.
    BlockingScheduler = None  # type: ignore
    CronTrigger = None  # type: ignore

from .config import SCHEDULE_CRON, DISTRICTS, PROPERTY_TYPES, OPERATIONS
from .db import SessionLocal, init_db
from .models import Property
from .scraper.urbania_scraper import UrbaniaScraper
from .scraper.adondevivir_scraper import AdondeVivirScraper
from .scraper.properati_scraper import ProperatiScraper
from .valuation.comparables import select_comparables, compute_statistics, create_valuation
from .valuation.ml_model import train_model, predict_price


def run_scrapers() -> None:
    """Fetch new listings from each portal and persist them."""
    init_db()
    scrapers = [UrbaniaScraper(), AdondeVivirScraper(), ProperatiScraper()]
    with SessionLocal() as session:
        for district in DISTRICTS:
            for ptype in PROPERTY_TYPES:
                for op in OPERATIONS:
                    for scraper in scrapers:
                        listings = scraper.fetch_listings(district, ptype, op)
                        for item in listings:
                            # Basic duplicate check: avoid inserting if same URL already exists
                            existing = (
                                session.query(Property)
                                .filter(Property.address == item["address"])
                                .filter(Property.district == item["district"])
                                .first()
                            )
                            if existing:
                                continue
                            prop = Property(
                                address=item["address"],
                                district=item["district"],
                                property_type=item["property_type"],
                                operation=item["operation"],
                                area=item["area"],
                                bedrooms=item.get("bedrooms"),
                                bathrooms=item.get("bathrooms"),
                                parking=item.get("parking"),
                                age=item.get("age"),
                                list_price=item["price"],
                                list_currency=item["currency"],
                                status="Scraped",
                                description=f"Fuente: {item['source']}",
                            )
                            session.add(prop)
                    session.commit()
    print(f"{datetime.now()}: se completó la tarea de scraping")


def run_valuations() -> None:
    """Compute valuations for all properties without a recent valuation."""
    init_db()
    with SessionLocal() as session:
        model, _ = train_model(session)
        properties = session.query(Property).all()
        for prop in properties:
            comps = select_comparables(session, prop, max_results=20)
            stats = compute_statistics(comps) if comps else None
            ml_price = predict_price(model, prop) if model else None
            if stats:
                price_min, price_max, price_sug, psqm_min, psqm_max, psqm_sug = stats
            else:
                price_min = price_max = price_sug = psqm_min = psqm_max = psqm_sug = None
            cap_rate = None  # Calculation of cap rate would require rental data and expenses
            per_ratio = None
            create_valuation(
                session,
                prop,
                method="comparables_ml",
                comps=comps,
                price_stats=(price_min or 0, price_max or 0, price_sug or 0, psqm_min or 0, psqm_max or 0, psqm_sug or 0),
                cap_rate=cap_rate,
                per_ratio=per_ratio,
            )
    print(f"{datetime.now()}: se completó la tarea de valoración")


def start_scheduler() -> None:
    """Start the blocking scheduler with configured jobs."""
    scheduler = BlockingScheduler()
    # Schedule the scraping and valuation jobs using the configured cron expression
    cron_trigger = CronTrigger.from_crontab(SCHEDULE_CRON)
    scheduler.add_job(run_scrapers, cron_trigger, name="Scraping quincenal")
    scheduler.add_job(run_valuations, cron_trigger, name="Valoración quincenal", next_run_time=None)
    print("Scheduler iniciado. Esperando próximas ejecuciones…")
    scheduler.start()


if __name__ == "__main__":
    start_scheduler()
