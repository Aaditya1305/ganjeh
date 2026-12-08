from __future__ import annotations

import os

import pytest

from ganjeh_core.crypto import MasterKey, generate_key

TEST_DB = os.environ.get("GANJEH_TEST_DATABASE_URL")
TEST_REDIS = os.environ.get("GANJEH_TEST_REDIS_URL")


@pytest.fixture
def master() -> MasterKey:
    return MasterKey(generate_key())
