import asyncio
from logging.config import fileConfig

from asyncpg.exceptions import CannotConnectNowError
from sqlalchemy.exc import OperationalError
from sqlalchemy.ext.asyncio import create_async_engine

from alembic import context
from app.db.base import Base
from config import settings

import app.db.models  # noqa: F401

config = context.config

database_url = settings.database.uri
config.set_main_option("sqlalchemy.url", database_url)

fileConfig(config.config_file_name)

target_metadata = Base.metadata


async def wait_for_db(engine, retries=10, delay=3):
    for attempt in range(retries):
        try:
            async with engine.connect():
                print("База данных доступна.")
                return
        except (OperationalError, CannotConnectNowError):
            print(
                f"Попытка {attempt + 1} не удалась, база данных еще не доступна. "
                f"Повтор через {delay} секунд."
            )
            await asyncio.sleep(delay)
    raise RuntimeError("Не удалось подключиться к базе данных после нескольких попыток.")


def run_migrations_offline() -> None:
    url = config.get_main_option("sqlalchemy.url")
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )

    with context.begin_transaction():
        context.run_migrations()


async def run_migrations_online() -> None:
    engine = create_async_engine(database_url, echo=False)
    try:
        await wait_for_db(engine)

        async with engine.connect() as connection:
            await connection.run_sync(do_run_migrations)
    finally:
        await engine.dispose()


def do_run_migrations(connection) -> None:
    context.configure(connection=connection, target_metadata=target_metadata)

    with context.begin_transaction():
        context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    asyncio.run(run_migrations_online())
