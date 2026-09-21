"""
Shared test fixtures — JSONB → JSON type compilation for SQLite.

Registers a custom type compiler so SQLite renders JSONB columns as JSON.
This must run before any metadata.create_all() calls.
"""

from sqlalchemy import JSON
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.dialects.sqlite.base import SQLiteTypeCompiler


# Teach SQLite how to compile JSONB — treat it as plain JSON (TEXT).
SQLiteTypeCompiler.visit_JSONB = SQLiteTypeCompiler.visit_JSON  # type: ignore[attr-defined]
