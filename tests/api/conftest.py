import sys
from pathlib import Path

import psycopg
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from test_database import ADMIN, APP_PASSWORD, database_url, disposable_database, migrate  # noqa: E402


@pytest.fixture(scope="session")
def api_database():
    if not ADMIN:
        pytest.skip("EBRAIN_TEST_DB_URL not set")
    with disposable_database() as name:
        migrate(name, "head")
        with psycopg.connect(database_url(name), autocommit=True) as admin:
            admin.execute(f"alter role ebrain_app password '{APP_PASSWORD}'")
        yield name


@pytest.fixture
def service(api_database):
    from api_world import Service

    return Service(api_database)
