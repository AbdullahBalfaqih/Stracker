"""Optional real PostgreSQL races. TEST_POSTGRES_URL must point to a disposable *_test database."""

from concurrent.futures import ThreadPoolExecutor
import time
import base58
import pytest
from nacl.signing import SigningKey
from fastapi import HTTPException
from sqlalchemy.orm import sessionmaker
from app.security import new_challenge, verify_challenge, rate_limit
from app.worker import acquire_lease


def postgres_factory(db):
    if db.bind.dialect.name != "postgresql":
        pytest.skip("Real PostgreSQL required")
    return sessionmaker(db.bind, expire_on_commit=False)


def test_concurrent_nonce_consumption(db):
    factory = postgres_factory(db)
    key = SigningKey.generate()
    c = new_challenge(db, base58.b58encode(bytes(key.verify_key)).decode())
    signature = base58.b58encode(key.sign(c["message"].encode()).signature).decode()

    def verify(_):
        with factory() as session:
            try:
                verify_challenge(session, c["challenge_id"], signature)
                return 200
            except HTTPException as e:
                return e.status_code

    with ThreadPoolExecutor(max_workers=2) as pool:
        assert sorted(pool.map(verify, range(2))) == [200, 401]


def test_concurrent_lease_election(db):
    factory = postgres_factory(db)
    now = int(time.time())

    def attempt(owner):
        with factory() as session:
            return acquire_lease(session, str(owner), now)

    with ThreadPoolExecutor(max_workers=8) as pool:
        assert sum(pool.map(attempt, range(8))) == 1


def test_concurrent_rate_budget(db):
    factory = postgres_factory(db)

    def attempt(_):
        with factory() as session:
            try:
                rate_limit(session, "shared-wallet", "concurrency-test", 5)
                return 200
            except HTTPException as e:
                return e.status_code

    with ThreadPoolExecutor(max_workers=10) as pool:
        result = list(pool.map(attempt, range(10)))
    assert result.count(200) == 5 and result.count(429) == 5
