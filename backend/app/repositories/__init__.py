"""Data-access layer.

Route handlers and services depend only on the repository *interfaces* defined
here, never on a concrete storage backend. Sprints 1-5 use the in-memory
implementation in `memory.py`; Phase 2 swaps in a Supabase-backed one with the
same method signatures.
"""
from app.repositories.base import Repository
from app.repositories.memory import (
    CustomerRepository,
    MockDB,
    ProductRepository,
    ProfileRepository,
    SaleRepository,
    get_db,
)

__all__ = [
    "Repository",
    "ProfileRepository",
    "CustomerRepository",
    "ProductRepository",
    "SaleRepository",
    "MockDB",
    "get_db",
]
