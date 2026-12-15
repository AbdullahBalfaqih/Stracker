import os

os.environ["ENVIRONMENT"] = "test"
os.environ["DATABASE_URL"] = "sqlite:///:memory:"
os.environ["ALLOW_FIXTURE_DEMO"] = "true"

import pytest  # noqa: E402
from sqlalchemy import create_engine  # noqa: E402
from sqlalchemy.orm import sessionmaker  # noqa: E402
from sqlalchemy.pool import StaticPool  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from app.db import Base, get_db  # noqa: E402
from app.main import app  # noqa: E402
from app.models import Asset, now  # noqa: E402


@pytest.fixture
def db():
    test_url = os.environ.get("TEST_POSTGRES_URL")
    if test_url:
        if not test_url.rstrip("/").endswith("_test"):
            raise ValueError("TEST_POSTGRES_URL must target a disposable database ending in _test")
        engine = create_engine(test_url)
    else:
        engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    with sessionmaker(engine, expire_on_commit=False)() as session:
        yield session
    Base.metadata.drop_all(engine)
    engine.dispose()


@pytest.fixture
def client(db):
    def override():
        yield db

    app.dependency_overrides[get_db] = override
    with TestClient(app) as client:
        yield client
    app.dependency_overrides.clear()


@pytest.fixture
def asset(db):
    a = Asset(
        symbol="TESTx",
        name="Synthetic test only",
        mint="So11111111111111111111111111111111111111112",
        rwa_id="test",
        reference_symbol="TEST",
        units_per_token="1",
        ratio_review_url="https://example.com/test-only",
        ratio_reviewed_at=now(),
    )
    db.add(a)
    db.commit()
    return a
