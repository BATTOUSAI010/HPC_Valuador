"""Global configuration for the HPC App.

This module centralizes configuration values for the application.  It
declares constants used throughout the project, such as database
connection strings, lists of supported districts and property types,
and file system paths for uploaded media.  Keeping configuration
separate from code makes it easy to adjust settings without
modifying logic.
"""

from pathlib import Path
import os

def getenv(key: str, default: str | None = None) -> str:
    """Return an environment variable or a default.

    Environment variables allow configuration to be overridden without
    touching this file.  If the variable is not set and no default is
    provided, an exception will be raised.
    """
    value = os.getenv(key, default)
    if value is None:
        raise RuntimeError(f"Missing required env var: {key}")
    return value

# Base directory of the project for relative paths
BASE_DIR = Path(__file__).resolve().parent.parent

# Database connection URL; by default use a local SQLite database.
# To switch to PostgreSQL in production, set the HPCS_DB_URL env var
# to something like 'postgresql+psycopg2://user:password@localhost/hpc_db'.
DATABASE_URL = getenv("HPCS_DB_URL", f"sqlite:///{BASE_DIR}/data/hpc_app.db")

# Directory where uploaded photos and documents are stored.  This
# defaults to `<BASE_DIR>/media` but can be overridden via the
# HPCS_MEDIA_ROOT env var.
MEDIA_ROOT = Path(getenv("HPCS_MEDIA_ROOT", str(BASE_DIR / "media")))
MEDIA_ROOT.mkdir(parents=True, exist_ok=True)

# Supported districts grouped by category.  Limiting inputs to these
# values ensures consistent filtering and avoids typos.
LIMA_TOP = [
    "Miraflores", "San Isidro", "San Borja", "Santiago de Surco",
    "Barranco", "La Molina"
]
LIMA_MODERNA = [
    "Jesús María", "Magdalena del Mar", "Lince", "Pueblo Libre",
    "San Miguel", "Surquillo"
]
DISTRICTS = LIMA_TOP + LIMA_MODERNA

# Property types supported by the app.  These values align with the
# user requirements and guide both scraping and valuation logic.
PROPERTY_TYPES = ["Departamento", "Casa", "Local comercial"]

# Types of operations: sale or rent.
OPERATIONS = ["Venta", "Alquiler"]

# Cron schedule for the scraping/valuation update: every 15 days.  The
# APScheduler library accepts cron strings; '0 0 */15 * *' runs at
# midnight every 15 days.  This can be overridden via HPCS_SCHEDULE_CRON.
SCHEDULE_CRON = getenv("HPCS_SCHEDULE_CRON", "0 0 */15 * *")
