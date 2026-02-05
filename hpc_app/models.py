"""SQLAlchemy models for the HPC App.

These ORM classes define the schema for storing scraped listings,
properties entered by users, historical pricing data and valuation
results.  The models are intentionally simple and can be extended
as the application evolves.  Relationships are used to link
properties to their photos, price histories and valuation records.
"""

from datetime import datetime
from typing import Optional, List

from sqlalchemy import (
    Column,
    Integer,
    String,
    Float,
    DateTime,
    ForeignKey,
    Enum,
    Text,
)
from sqlalchemy.orm import relationship

from .db import Base
from .config import PROPERTY_TYPES, OPERATIONS


class Property(Base):
    __tablename__ = "properties"

    id = Column(Integer, primary_key=True, index=True)
    # Basic identification fields
    address = Column(String(255), nullable=False)
    district = Column(String(100), nullable=False)
    property_type = Column(String(50), nullable=False)  # should be one of PROPERTY_TYPES
    operation = Column(String(20), nullable=False)  # should be one of OPERATIONS

    # Physical characteristics
    area = Column(Float, nullable=False)  # area in m2 of construction
    area_land = Column(Float, nullable=True)  # optional land area
    bedrooms = Column(Integer, nullable=True)
    bathrooms = Column(Integer, nullable=True)
    parking = Column(Integer, nullable=True)
    age = Column(Integer, nullable=True)  # age of the property in years
    condition = Column(String(50), nullable=True)  # new, remodelled, etc.

    # Location coordinates (optional; may be filled after geocoding)
    latitude = Column(Float, nullable=True)
    longitude = Column(Float, nullable=True)

    # Listing details
    list_price = Column(Float, nullable=True)
    list_currency = Column(String(3), nullable=True)  # 'PEN' or 'USD'
    status = Column(String(30), nullable=True)  # new, negotiation, reserved, sold, etc.
    description = Column(Text, nullable=True)

    # Audit fields
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    photos: List["Photo"] = relationship("Photo", back_populates="property")
    prices: List["PriceHistory"] = relationship("PriceHistory", back_populates="property")
    valuations: List["Valuation"] = relationship("Valuation", back_populates="property")


class Photo(Base):
    __tablename__ = "photos"

    id = Column(Integer, primary_key=True, index=True)
    property_id = Column(Integer, ForeignKey("properties.id", ondelete="CASCADE"))
    file_path = Column(String(255), nullable=False)
    uploaded_at = Column(DateTime, default=datetime.utcnow)

    property: Property = relationship("Property", back_populates="photos")


class PriceHistory(Base):
    __tablename__ = "price_history"

    id = Column(Integer, primary_key=True, index=True)
    property_id = Column(Integer, ForeignKey("properties.id", ondelete="CASCADE"))
    date = Column(DateTime, nullable=False)
    price = Column(Float, nullable=False)
    currency = Column(String(3), nullable=False)
    operation = Column(String(20), nullable=False)  # 'Venta' or 'Alquiler'

    property: Property = relationship("Property", back_populates="prices")


class Valuation(Base):
    __tablename__ = "valuations"

    id = Column(Integer, primary_key=True, index=True)
    property_id = Column(Integer, ForeignKey("properties.id", ondelete="CASCADE"))
    method = Column(String(20), nullable=False)  # 'comparables' or 'ml'
    created_at = Column(DateTime, default=datetime.utcnow)

    # Suggested price statistics (in PEN)
    price_min = Column(Float, nullable=True)
    price_max = Column(Float, nullable=True)
    price_suggested = Column(Float, nullable=True)

    psqm_min = Column(Float, nullable=True)
    psqm_max = Column(Float, nullable=True)
    psqm_suggested = Column(Float, nullable=True)

    cap_rate = Column(Float, nullable=True)
    per_ratio = Column(Float, nullable=True)

    property: Property = relationship("Property", back_populates="valuations")
    comparables: List["ComparableProperty"] = relationship("ComparableProperty", back_populates="valuation")


class ComparableProperty(Base):
    __tablename__ = "comparable_properties"

    id = Column(Integer, primary_key=True, index=True)
    valuation_id = Column(Integer, ForeignKey("valuations.id", ondelete="CASCADE"))

    # Store snapshot of the comparable property at the time of valuation
    source = Column(String(50), nullable=False)  # e.g. 'urbania', 'adondevivir'
    address = Column(String(255), nullable=False)
    district = Column(String(100), nullable=False)
    property_type = Column(String(50), nullable=False)
    operation = Column(String(20), nullable=False)
    area = Column(Float, nullable=False)
    bedrooms = Column(Integer, nullable=True)
    bathrooms = Column(Integer, nullable=True)
    parking = Column(Integer, nullable=True)
    age = Column(Integer, nullable=True)
    price = Column(Float, nullable=False)
    currency = Column(String(3), nullable=False)
    price_psqm = Column(Float, nullable=True)
    url = Column(String(255), nullable=True)  # link to the original listing

    valuation: Valuation = relationship("Valuation", back_populates="comparables")
