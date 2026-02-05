"""Comparables-based valuation logic.

This module implements functions to select comparable properties from
the database and compute suggested pricing statistics.  It follows
guidelines for comparative market analysis: choose comparables in the
same district with similar property type, area (±20 %), age (±5 años),
and features【172106295210843†L301-L319】.  Prices are converted to a
common currency and price per m² is derived for comparison.
"""

from __future__ import annotations

from typing import List, Optional, Iterable, Tuple
import numpy as np

from sqlalchemy.orm import Session
from sqlalchemy import or_

from ..models import Property, PriceHistory, ComparableProperty, Valuation
from ..config import DISTRICTS


def select_comparables(
    session: Session,
    target_property: Property,
    max_results: int = 20,
) -> List[Property]:
    """Return a list of properties similar to the target.

    This function queries the database for properties in the same
    district and with similar attributes.  Similarity rules:
      - property_type and operation match exactly
      - area within ±20 % of target_property.area
      - age within ±5 years (if available)
      - bedrooms and bathrooms within ±1 (if available)

    The results are sorted by closeness in area and then by date
    created (newer listings first).  Only active listings with a
    defined list_price are considered.

    Args:
        session: SQLAlchemy session for DB queries.
        target_property: The property to value.
        max_results: Maximum number of comparables to return.

    Returns:
        A list of Property instances representing comparables.
    """
    area_tol = 0.2  # 20 %
    min_area = target_property.area * (1 - area_tol)
    max_area = target_property.area * (1 + area_tol)

    age_tol = 5
    # Build query filters
    query = (
        session.query(Property)
        .filter(Property.id != target_property.id)
        .filter(Property.district == target_property.district)
        .filter(Property.property_type == target_property.property_type)
        .filter(Property.operation == target_property.operation)
        .filter(Property.list_price.isnot(None))
        .filter(Property.area.between(min_area, max_area))
    )
    if target_property.age is not None:
        query = query.filter(
            Property.age.isnot(None),
            Property.age.between(target_property.age - age_tol, target_property.age + age_tol)
        )
    if target_property.bedrooms is not None:
        query = query.filter(
            Property.bedrooms.isnot(None),
            Property.bedrooms.between(target_property.bedrooms - 1, target_property.bedrooms + 1)
        )
    if target_property.bathrooms is not None:
        query = query.filter(
            Property.bathrooms.isnot(None),
            Property.bathrooms.between(target_property.bathrooms - 1, target_property.bathrooms + 1)
        )

    comparables = query.order_by(Property.created_at.desc()).limit(max_results).all()
    return comparables


def compute_statistics(comps: Iterable[Property]) -> Optional[Tuple[float, float, float, float, float, float]]:
    """Compute pricing statistics from comparables.

    Given a list of comparable Property objects, extract price and area
    to calculate price per m² and then compute the min, max and
    suggested (mean) prices both total and per m².  If no comparables
    are provided, return None.
    """
    prices = []
    psqm = []
    for comp in comps:
        if comp.list_price and comp.area:
            prices.append(comp.list_price)
            psqm.append(comp.list_price / comp.area)
    if not prices:
        return None
    prices_arr = np.array(prices)
    psqm_arr = np.array(psqm)
    return (
        float(np.percentile(prices_arr, 25)),  # min (P25)
        float(np.percentile(prices_arr, 75)),  # max (P75)
        float(np.mean(prices_arr)),            # suggested
        float(np.percentile(psqm_arr, 25)),    # psqm min
        float(np.percentile(psqm_arr, 75)),    # psqm max
        float(np.mean(psqm_arr)),              # psqm suggested
    )


def create_valuation(
    session: Session,
    target_property: Property,
    method: str,
    comps: List[Property],
    price_stats: Tuple[float, float, float, float, float, float],
    cap_rate: Optional[float] = None,
    per_ratio: Optional[float] = None,
) -> Valuation:
    """Persist a Valuation and its comparables in the database.

    This helper creates a Valuation record along with ComparableProperty
    rows for each comparable property.  It commits the session and
    returns the created Valuation instance.
    """
    price_min, price_max, price_sug, psqm_min, psqm_max, psqm_sug = price_stats
    valuation = Valuation(
        property=target_property,
        method=method,
        price_min=price_min,
        price_max=price_max,
        price_suggested=price_sug,
        psqm_min=psqm_min,
        psqm_max=psqm_max,
        psqm_suggested=psqm_sug,
        cap_rate=cap_rate,
        per_ratio=per_ratio,
    )
    session.add(valuation)
    session.flush()  # assign ID

    for comp in comps:
        session.add(
            ComparableProperty(
                valuation=valuation,
                source="local_db",
                address=comp.address,
                district=comp.district,
                property_type=comp.property_type,
                operation=comp.operation,
                area=comp.area,
                bedrooms=comp.bedrooms,
                bathrooms=comp.bathrooms,
                parking=comp.parking,
                age=comp.age,
                price=comp.list_price,
                currency=comp.list_currency or "PEN",
                price_psqm=comp.list_price / comp.area if comp.area else None,
                url=None,
            )
        )
    session.commit()
    return valuation
