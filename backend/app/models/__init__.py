# backend/app/models/__init__.py
# Exports the SQLAlchemy models and the Base class (Alembic reads Base.metadata).
from app.models.base import Base
from app.models.link import Link, short_code_counter

__all__ = ["Base", "Link", "short_code_counter"]
