import os

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

DEFAULT_DATABASE_URL = "postgresql+psycopg://postgres:postgres@localhost:5432/hw7"


class Base(DeclarativeBase):
    """Базовый класс всех ORM-моделей."""


database_url = os.getenv("DATABASE_URL", DEFAULT_DATABASE_URL)
engine = create_engine(database_url)
SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)
