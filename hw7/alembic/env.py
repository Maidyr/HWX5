import os
from logging.config import fileConfig

from sqlalchemy import engine_from_config, pool

from alembic import context

# Модели обязательно импортируются до context.configure: так они попадают
# в Base.metadata, которую Alembic сравнивает при autogenerate.
from app import models  # noqa: F401
from app.db import Base

config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

url = config.get_main_option("sqlalchemy.url")
if not url:
    url = os.getenv("DATABASE_URL")
    if not url:
        raise RuntimeError("Укажите DATABASE_URL или sqlalchemy.url в alembic.ini")
    config.set_main_option("sqlalchemy.url", url.replace("%", "%%"))

target_metadata = Base.metadata


def run_migrations_offline() -> None:
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )
    with connectable.connect() as connection:
        context.configure(connection=connection, target_metadata=target_metadata)
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
