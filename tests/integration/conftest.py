from __future__ import annotations

from collections.abc import AsyncIterator

import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from ganjeh_core.crypto import MasterKey, generate_key
from ganjeh_core.db import migrate
from ganjeh_core.db.session import make_engine, make_sessionmaker
from ganjeh_core.store import Store
from tests.conftest import TEST_DB, TEST_REDIS

pytestmark = pytest.mark.integration

TABLES = "reminders, transactions, item_tags, chunk_terms, chunks, items, users"


def pytest_collection_modifyitems(items: list[pytest.Item]) -> None:
    for item in items:
        if "integration" in str(item.fspath):
            item.add_marker(pytest.mark.integration)
            if TEST_DB is None:
                item.add_marker(pytest.mark.skip(reason="GANJEH_TEST_DATABASE_URL not set"))


@pytest.fixture(scope="session")
def database_url() -> str:
    assert TEST_DB is not None
    migrate.downgrade(TEST_DB, "base")
    migrate.upgrade(TEST_DB)
    return TEST_DB


@pytest.fixture(scope="session")
def redis_url() -> str:
    if TEST_REDIS is None:
        pytest.skip("GANJEH_TEST_REDIS_URL not set")
    return TEST_REDIS


@pytest.fixture
async def sessions(database_url: str) -> AsyncIterator[async_sessionmaker[AsyncSession]]:
    engine = make_engine(database_url)
    async with engine.begin() as conn:
        await conn.execute(text(f"TRUNCATE {TABLES} RESTART IDENTITY CASCADE"))
    yield make_sessionmaker(engine)
    await engine.dispose()


@pytest.fixture(scope="session")
def master_key() -> MasterKey:
    return MasterKey(generate_key())


@pytest.fixture
def store(master_key: MasterKey) -> Store:
    return Store(master_key)
