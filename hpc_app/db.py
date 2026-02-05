"""Database utilities for the HPC App.

This module encapsulates the SQLAlchemy engine and session maker.  It
provides helper functions to initialize the database and create all
defined tables.  By isolating database logic here, other modules can
import `SessionLocal` to interact with the database without worrying
about engine configuration.
"""

import os
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base
from .config import DATABASE_URL

# Create SQLAlchemy engine.  The echo flag can be set via an
# environment variable to log SQL statements for debugging.
engine = create_engine(DATABASE_URL, echo=(os.getenv("HPCS_DB_ECHO", "false").lower() == "true"))

# Base class for declarative models.
Base = declarative_base()

# Session factory bound to our engine.  Each request or task should
# instantiate its own SessionLocal instance and close it after use.
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def init_db() -> None:
    """Create all tables defined on Base subclasses.

    This function should be called during application startup or
    migrations to ensure that the database schema is created.  In a
    production system you might instead use Alembic for migrations.
    """
    import importlib
    # Import models to ensure they are registered with the declarative base
    importlib.import_module("hpc_app.models")
    Base.metadata.create_all(bind=engine)
