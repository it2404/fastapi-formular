import os
import tempfile
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

_tmp_dir = Path(tempfile.mkdtemp(prefix="dotaznik-test-"))
os.environ["DATABASE_URL"] = f"sqlite:///{(_tmp_dir / 'test.db').as_posix()}"
os.environ["SEED_DEMO"] = "false"
os.environ["ADMIN_USERNAME"] = "admin"
os.environ["ADMIN_PASSWORD"] = "admin"


@pytest.fixture(scope="module")
def client():
    from app.main import app

    with TestClient(app) as test_client:
        yield test_client
