import os
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.environ["SKIP_SEED"] = "1"
os.environ["SELF_REGISTER"] = "0"
os.environ.pop("DB_HOST", None)
os.environ.pop("DATABASE_URL", None)
os.environ.pop("CONSUL_URL", None)
os.environ.pop("GENERATOR_API_KEY", None)


@pytest.fixture()
def client(tmp_path, monkeypatch):
    db_path = tmp_path / "test.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db_path.as_posix()}")
    import dbutil
    import models

    dbutil.configure_engine(f"sqlite:///{db_path.as_posix()}")
    models.Base.metadata.create_all(dbutil.engine)
    import app as appmod

    appmod.app.config["TESTING"] = True
    with appmod.app.test_client() as client:
        yield client
