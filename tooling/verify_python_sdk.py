"""Offline smoke of the official Python SDK, using a local mock transport."""

import asyncio
import json
from importlib.metadata import version
import httpx
from coingecko_sdk import AsyncCoingecko


async def main():
    def handle(request):
        assert request.headers.get("x-cg-pro-api-key") == "smoke-test-not-a-real-key"
        assert request.url.path == "/api/v3/simple/price"
        return httpx.Response(200, json={"solana": {"usd": 100}})

    async with AsyncCoingecko(
        pro_api_key="smoke-test-not-a-real-key",
        environment="pro",
        http_client=httpx.AsyncClient(transport=httpx.MockTransport(handle)),
    ) as client:
        data = await client.simple.price.get(ids="solana", vs_currencies="usd")
        assert data["solana"].usd == 100
        print(
            json.dumps(
                {
                    "coingecko_sdk": version("coingecko-sdk"),
                    "offline_sdk_smoke": "passed",
                    "live_price": False,
                }
            )
        )


if __name__ == "__main__":
    asyncio.run(main())
