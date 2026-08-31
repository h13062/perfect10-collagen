"""Repository interface shared by every entity.

Records cross this boundary as plain ``dict`` objects (JSON-ish), which is what
both the in-memory store and Supabase/PostgREST return. Services are responsible
for validating them into Pydantic models.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any, Optional

Record = dict[str, Any]


class Repository(ABC):
    """CRUD contract. Concrete repos may add entity-specific finders on top."""

    @abstractmethod
    def list(self, **filters: Any) -> list[Record]:
        """Return all records matching the given equality filters (unfiltered if none)."""

    @abstractmethod
    def get(self, record_id: str) -> Optional[Record]:
        """Return one record by id, or None if it does not exist."""

    @abstractmethod
    def create(self, data: Record) -> Record:
        """Insert a record. Missing ``id``/``created_at`` are generated."""

    @abstractmethod
    def update(self, record_id: str, changes: Record) -> Optional[Record]:
        """Apply a partial update. Returns the updated record, or None if not found."""

    @abstractmethod
    def delete(self, record_id: str) -> bool:
        """Hard-delete a record. Returns True if a row was removed."""
