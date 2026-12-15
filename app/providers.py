"""Fixed-origin provider clients. No user-provided upstream URLs, keys in headers only."""

import asyncio
from collections import defaultdict, deque
import random
import time
from urllib.parse import quote
import base58
import httpx
from .domain import decimal_value, digest

TOKEN_PROGRAMS = {
    "TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA",
    "TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb",
}


class ProviderError(Exception):
    def __init__(self, provider, code):
        self.provider, self.code = provider, code
        super().__init__(f"{provider}:{code}")


def valid_pubkey(value):
    try:
        return len(base58.b58decode(value)) == 32
    except (ValueError, TypeError):
        return False


class Providers:
    def __init__(self, settings, transport=None):
        self.settings = settings
        self.client = httpx.AsyncClient(
            timeout=httpx.Timeout(12), follow_redirects=False, transport=transport
        )
        self.calls = defaultdict(deque)
        self.failures = defaultdict(int)
        self.open_until = defaultdict(float)
        self.cache = {}

    async def close(self):
        await self.client.aclose()

    async def request(self, provider, method, url, **kwargs):
        if time.monotonic() < self.open_until[provider]:
            raise ProviderError(provider, "circuit_open")
        for attempt in range(3):
            now = time.monotonic()
            bucket = self.calls[provider]
            while bucket and bucket[0] <= now - 60:
                bucket.popleft()
            if len(bucket) >= self.settings.provider_rpm:
                raise ProviderError(provider, "local_rate_budget_exhausted")
            bucket.append(now)
            try:
                response = await self.client.request(method, url, **kwargs)
                if response.status_code == 429 or response.status_code >= 500:
                    raise ProviderError(
                        provider, "rate_limited" if response.status_code == 429 else "upstream_unavailable"
                    )
                if response.status_code != 200:
                    raise ProviderError(provider, f"http_{response.status_code}")
                if len(response.content) > 2_000_000:
                    raise ProviderError(provider, "oversized_response")
                result = response.json()
                self.failures[provider] = 0
                return result
            except (httpx.HTTPError, ValueError):
                error = ProviderError(provider, "transport_or_json_error")
            except ProviderError as exc:
                if exc.code.startswith("http_") or exc.code == "oversized_response":
                    raise
                error = exc
            self.failures[provider] += 1
            if attempt < 2:
                await asyncio.sleep((2**attempt) + random.random() / 2)
        if self.failures[provider] >= 3:
            self.open_until[provider] = time.monotonic() + 60
        raise error

    async def cg(self, path, params=None):
        key = self.settings.coingecko_api_key.get_secret_value()
        if not key:
            raise ProviderError("coingecko", "not_configured")
        pro = self.settings.coingecko_plan == "pro"
        base = "https://pro-api.coingecko.com/api/v3" if pro else "https://api.coingecko.com/api/v3"
        return await self.request(
            "coingecko",
            "GET",
            base + path,
            params=params,
            headers={"x-cg-pro-api-key" if pro else "x-cg-demo-api-key": key},
        )

    async def discover(self, rwa_id):
        return await self.cg(
            f"/rwas/{quote(rwa_id, safe='')}", {"tokens": "true", "tokenized_market_data": "false"}
        )

    async def rwa_mapping(self, rwa_id, mint):
        key = ("rwa", rwa_id, mint)
        if key in self.cache and self.cache[key][0] > time.time():
            return self.cache[key][1]
        data = await self.discover(rwa_id)
        match = next(
            (t for t in data.get("tokens", []) if (t.get("platforms") or {}).get("solana") == mint), None
        )
        if not match:
            raise ProviderError("coingecko", "mint_not_in_rwa")
        proof = {
            "rwa_id": data["id"],
            "rwa_symbol": data.get("symbol"),
            "asset_type": data.get("asset_type"),
            "token": match,
            "verified_at": int(time.time()),
            "payload_sha256": digest(data),
        }
        self.cache[key] = (time.time() + 900, proof)
        return proof

    async def token(self, mint):
        data = await self.cg(f"/onchain/networks/solana/tokens/{mint}")
        a = data["data"]["attributes"]
        if a.get("address") != mint:
            raise ProviderError("coingecko", "address_mismatch")
        return {
            "price": str(decimal_value(a["price_usd"], positive=True)),
            "liquidity": str(decimal_value(a["total_reserve_in_usd"]))
            if a.get("total_reserve_in_usd") is not None
            else None,
            "timestamp": int(a["last_trade_timestamp"]) if a.get("last_trade_timestamp") else None,
            "timestamp_kind": "last_trade_proxy_not_price_publication_time",
            "currency": "USD",
            "mint": mint,
            "source": "CoinGecko Onchain",
            "payload_sha256": digest(data),
        }

    async def reference(self, symbol):
        key = self.settings.finnhub_api_key.get_secret_value()
        if not key:
            raise ProviderError("finnhub", "not_configured")
        data = await self.request(
            "finnhub",
            "GET",
            "https://finnhub.io/api/v1/quote",
            params={"symbol": symbol},
            headers={"X-Finnhub-Token": key},
        )
        if data.get("error"):
            raise ProviderError("finnhub", "api_error")
        return {
            "price": str(decimal_value(data.get("c"), positive=True)),
            "timestamp": int(data.get("t") or 0) or None,
            "currency": "USD",
            "symbol": symbol,
            "source": "Finnhub",
            "payload_sha256": digest(data),
        }

    async def market(self):
        cache_key = ("market",)
        if cache_key in self.cache and self.cache[cache_key][0] > time.time():
            return self.cache[cache_key][1]
        key = self.settings.finnhub_api_key.get_secret_value()
        if not key:
            raise ProviderError("finnhub", "not_configured")
        data = await self.request(
            "finnhub",
            "GET",
            "https://finnhub.io/api/v1/stock/market-status",
            params={"exchange": "US"},
            headers={"X-Finnhub-Token": key},
        )
        if not isinstance(data.get("isOpen"), bool):
            raise ProviderError("finnhub", "market_status_unknown")
        result = {
            "open": data["isOpen"],
            "session": data.get("session"),
            "holiday": data.get("holiday"),
            "checked_at": int(time.time()),
            "source": "Finnhub market-status",
            "payload_sha256": digest(data),
        }
        self.cache[cache_key] = (time.time() + 30, result)
        return result

    async def mint(self, address):
        if not valid_pubkey(address):
            raise ProviderError("solana", "invalid_pubkey")
        cache_key = ("mint", address)
        if cache_key in self.cache and self.cache[cache_key][0] > time.time():
            return self.cache[cache_key][1]
        data = await self.request(
            "solana",
            "POST",
            self.settings.solana_rpc_url.get_secret_value(),
            json={
                "jsonrpc": "2.0",
                "id": 1,
                "method": "getAccountInfo",
                "params": [address, {"encoding": "jsonParsed", "commitment": "finalized"}],
            },
        )
        result = data.get("result") or {}
        value = result.get("value") or {}
        parsed = (value.get("data") or {}).get("parsed") or {}
        info = parsed.get("info") or {}
        if (
            value.get("owner") not in TOKEN_PROGRAMS
            or parsed.get("type") != "mint"
            or info.get("isInitialized") is not True
        ):
            raise ProviderError("solana", "not_initialized_spl_mint")
        proof = {
            "mint": address,
            "owner_program": value["owner"],
            "slot": result["context"]["slot"],
            "decimals": info["decimals"],
            "supply_raw": info["supply"],
            "mint_authority": info.get("mintAuthority"),
            "freeze_authority": info.get("freezeAuthority"),
            "token_2022_extensions": info.get("extensions", []),
            "verified_at": int(time.time()),
            "commitment": "finalized",
        }
        self.cache[cache_key] = (time.time() + 300, proof)
        return proof
