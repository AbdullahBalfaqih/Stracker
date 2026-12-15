import os
from sqlalchemy import create_engine, event
from sqlalchemy.pool import NullPool
from sqlalchemy.orm import DeclarativeBase, sessionmaker
from .config import get_settings


class Base(DeclarativeBase):
    pass


def make_engine(url):
    serverless = os.environ.get("VERCEL") == "1" and url.startswith("postgresql")
    engine = create_engine(
        url,
        **(
            {"poolclass": NullPool, "connect_args": {"prepare_threshold": None, "connect_timeout": 8}}
            if serverless
            else {}
        ),
        pool_pre_ping=True,
        **({"connect_args": {"check_same_thread": False, "timeout": 30}} if url.startswith("sqlite") else {}),
    )
    if url.startswith("sqlite"):

        @event.listens_for(engine, "connect")
        def sqlite_settings(connection, _):
            connection.execute("PRAGMA foreign_keys=ON")
            connection.execute("PRAGMA journal_mode=WAL")

    return engine


engine = make_engine(get_settings().database_url)
SessionLocal = sessionmaker(engine, expire_on_commit=False)


def get_db():
    with SessionLocal() as session:
        yield session
