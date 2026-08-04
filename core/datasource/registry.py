"""
Central registry of supported SQL database dialects.

Database-specific behaviour is defined in per-database YAML **profiles**
located in ``core/datasource/db_profiles/``.  Each profile inherits from
``_defaults.yml`` and may override any key.

Public API
----------
``DB_PROFILES``
    Full profile data for every registered database.  New code should prefer
    this over ``DEFAULT_DRIVERS``.

``DEFAULT_DRIVERS``
    Backward-compatible view exposing only the minimal driver metadata
    (``drivername``, ``default_port``, ``version_query``, ``limit_style``).
    Consumed by ``core.datasource.utils.CreateStrings``,
    ``core.datasource.connector``, and legacy call-sites in
    ``sql_alchemy.py``.

To add a new standard RDBMS database, create a single YAML file in
``db_profiles/``.  No Python files need to change unless the database
has non-standard behaviour that the profile schema cannot express.
"""

import os
from typing import Any, Dict

import yaml

# ---------------------------------------------------------------------------
# Profile loading helpers
# ---------------------------------------------------------------------------

_PROFILES_DIR = os.path.join(os.path.dirname(__file__), "db_profiles")


def _load_yaml(path: str) -> Dict[str, Any]:
    """Read a YAML file and return its contents as a dict."""
    with open(path) as fh:
        return yaml.safe_load(fh) or {}


def _deep_merge(base: Dict[str, Any], override: Dict[str, Any]) -> Dict[str, Any]:
    """Recursively merge *override* into *base*.

    - Dict values are merged recursively.
    - All other types in *override* replace the base value.
    """
    result: Dict[str, Any] = dict(base)
    for key, value in override.items():
        if key in result and isinstance(result[key], dict) and isinstance(value, dict):
            result[key] = _deep_merge(result[key], value)
        else:
            result[key] = value
    return result


def load_db_profiles() -> Dict[str, Dict[str, Any]]:
    """Load all per-database YAML profiles, merged with defaults.

    Returns
    -------
    dict
        Mapping of ``db_type`` (filename stem) → full profile dict.
    """
    defaults_path = os.path.join(_PROFILES_DIR, "_defaults.yml")
    defaults: Dict[str, Any] = _load_yaml(defaults_path) if os.path.exists(defaults_path) else {}

    profiles: Dict[str, Dict[str, Any]] = {}

    if not os.path.isdir(_PROFILES_DIR):
        return profiles

    for filename in sorted(os.listdir(_PROFILES_DIR)):
        if filename.startswith("_") or not filename.endswith(".yml"):
            continue
        db_type = filename[:-4]  # strip .yml
        filepath = os.path.join(_PROFILES_DIR, filename)
        profile_data = _load_yaml(filepath)
        profiles[db_type] = _deep_merge(defaults, profile_data)

    return profiles


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

# Full profile data — the new primary source of truth.
DB_PROFILES: Dict[str, Dict[str, Any]] = load_db_profiles()

# Backward-compatible subset used by utils.CreateStrings, connector.py, etc.
# Keys match the original DEFAULT_DRIVERS schema exactly.
DEFAULT_DRIVERS: Dict[str, Dict[str, Any]] = {
    db_type: {
        "drivername": profile["drivername"],
        "default_port": profile.get("default_port"),
        "version_query": profile["version_query"],
        "limit_style": profile.get("limit_style", "limit"),
        # Extra keys that certain drivers require (e.g. driver_name for MSSQL)
        **{k: profile[k] for k in ("driver_name",) if k in profile},
    }
    for db_type, profile in DB_PROFILES.items()
}

# ---------------------------------------------------------------------------
# Limit-style constants (documentation only, kept for reference)
# ---------------------------------------------------------------------------
# "limit"              → SELECT ... LIMIT N          (MySQL, Postgres, Snowflake, etc.)
# "top"                → SELECT TOP N ...            (SQL Server)
# "first"              → SELECT FIRST N ...          (Firebird)
# "fetch_first"        → ... FETCH FIRST N ROWS ONLY (Oracle, schema-specific quoting)
# "fetch_first_simple" → ... FETCH FIRST N ROWS ONLY (Db2 and similar)
# ---------------------------------------------------------------------------
