import asyncio
import httpx
import pytest
from app.config import Settings
from app.providers import Providers, ProviderError, TOKEN_PROGRAMS


def test_mint_rpc_and_mapping_validation():
    def handler(request):
        if request.method == "POST":
            return httpx.Response(
                200,
                json={
                    "result": {
                        "context": {"slot": 123},
                        "value": {
                            "owner": next(iter(TOKEN_PROGRAMS)),
                            "data": {
                                "parsed": {
                                    "type": "mint",
                                    "info": {"isInitialized": True, "decimals": 6, "supply": "1000"},
                                }
                            },
                        },
                    }
                },
            )
        return httpx.Response(
            200,
            json={
                "id": "test",
                "symbol": "TEST",
                "asset_type": "stock",
                "tokens": [{"platforms": {"solana": "So11111111111111111111111111111111111111112"}}],
            },
        )

    async def run():
        p = Providers(
            Settings(environment="test", coingecko_api_key="test"), transport=httpx.MockTransport(handler)
        )
        try:
            proof = await p.mint("So11111111111111111111111111111111111111112")
            assert proof["slot"] == 123 and proof["commitment"] == "finalized"
            assert (await p.rwa_mapping("test", proof["mint"]))["rwa_symbol"] == "TEST"
            with pytest.raises(ProviderError):
                await p.rwa_mapping("test", "different")
        finally:
            await p.close()

    asyncio.run(run())


def test_wrong_solana_account_owner_rejected():
    async def run():
        p = Providers(
            Settings(environment="test"),
            transport=httpx.MockTransport(
                lambda r: httpx.Response(
                    200, json={"result": {"value": {"owner": "SystemProgram", "data": {}}}}
                )
            ),
        )
        try:
            with pytest.raises(ProviderError):
                await p.mint("So11111111111111111111111111111111111111112")
        finally:
            await p.close()

    asyncio.run(run())


def test_keys_in_headers_and_currency_timestamp_parsing():
    requests = []

    def handler(request):
        requests.append(request)
        return httpx.Response(200, json={"c": 123.5, "t": 1000})

    async def run():
        p = Providers(
            Settings(environment="test", finnhub_api_key="private-test-key"),
            transport=httpx.MockTransport(handler),
        )
        try:
            quote = await p.reference("TEST")
            assert quote["price"] == "123.5" and quote["timestamp"] == 1000
            assert "private-test-key" not in str(requests[0].url)
            assert requests[0].headers["X-Finnhub-Token"] == "private-test-key"
        finally:
            await p.close()

    asyncio.run(run())


def test_production_rejects_unsafe_config():
    with pytest.raises(ValueError):
        Settings(environment="production")
