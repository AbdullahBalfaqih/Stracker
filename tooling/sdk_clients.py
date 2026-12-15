"""Optional official Python SDK factory; existing HTTP adapter keeps its rate/circuit policy."""

from coingecko_sdk import AsyncCoingecko, Coingecko
from app.config import get_settings


def coingecko_client(*, asynchronous=True):
    s = get_settings()
    key = s.coingecko_api_key.get_secret_value()
    if not key:
        raise ValueError("Configure COINGECKO_API_KEY in .env, not in source code")
    kwargs = {
        "environment": s.coingecko_plan,
        "timeout": 12,
        "max_retries": 2,
        "pro_api_key" if s.coingecko_plan == "pro" else "demo_api_key": key,
    }
    return (AsyncCoingecko if asynchronous else Coingecko)(**kwargs)
