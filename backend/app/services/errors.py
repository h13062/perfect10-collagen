"""Domain-level exceptions.

Services raise these; a single handler in app.main maps them to HTTP responses,
so route handlers never need try/except around business rules.
"""
from __future__ import annotations


class ServiceError(Exception):
    """Base class for expected, client-facing errors."""

    status_code = 400


class NotFoundError(ServiceError):
    status_code = 404


class ForbiddenError(ServiceError):
    status_code = 403


class ConflictError(ServiceError):
    status_code = 409


class ValidationError(ServiceError):
    status_code = 422
