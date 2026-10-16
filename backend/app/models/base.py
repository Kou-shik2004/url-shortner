# backend/app/models/base.py
# SQLAlchemy declarative Base that every model inherits from.
from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    pass
