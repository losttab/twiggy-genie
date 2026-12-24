import os
from urllib.parse import urlsplit

import pytest

from app.database import open_pool


@pytest.fixture(scope="module")
def pool():
    if os.getenv("TWIGGY_TEST_CLUSTER") != "1":
        pytest.skip("Run tests/run_postgres.py for isolated commerce integration tests")
    url = os.environ["TEST_DATABASE_URL"]
    uri = urlsplit(url)
    if (url != os.environ["DATABASE_URL"] or uri.hostname != "127.0.0.1"
            or uri.query != "sslmode=disable" or uri.username != "twiggy_test"):
        pytest.fail("Expected the disposable loopback PostgreSQL cluster")
    db = open_pool()
    try:
        yield db
    finally:
        db.close()
