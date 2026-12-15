import argparse
import asyncio
import json
import time
from pathlib import Path
from sqlalchemy import select, update
from .config import get_settings
from .db import Base, engine, SessionLocal
from .models import Asset
from .providers import Providers, valid_pubkey
from .schemas import AssetIn


async def discover(rwa_id):
    p = Providers(get_settings())
    try:
        data = await p.discover(rwa_id)
        tokens = [
            {
                "name": t.get("name"),
                "coin_id": t.get("id"),
                "mint": t["platforms"]["solana"],
                "issuer": t.get("issuer_details"),
            }
            for t in data.get("tokens", [])
            if (t.get("platforms") or {}).get("solana")
        ]
        print(
            json.dumps(
                {
                    "rwa_id": data["id"],
                    "symbol": data.get("symbol"),
                    "asset_type": data.get("asset_type"),
                    "solana_tokens": tokens,
                },
                indent=2,
            )
        )
    finally:
        await p.close()


async def add_asset(path, review=False):
    data = AssetIn.model_validate_json(Path(path).read_text())
    if not valid_pubkey(data.mint):
        raise ValueError("Invalid mint public key")
    p = Providers(get_settings())
    try:
        mapping, mint, reference = await asyncio.gather(
            p.rwa_mapping(data.rwa_id, data.mint), p.mint(data.mint), p.reference(data.reference_symbol)
        )
        if (
            mapping["asset_type"] not in ("stock", "etf")
            or mapping["rwa_symbol"].upper() != data.reference_symbol
        ):
            raise ValueError(
                "Only matching USD US-listed stock/ETF reference symbols supported; verify underlying mapping"
            )
        with SessionLocal() as db:
            if review:
                row = db.scalar(select(Asset).where(Asset.mint == data.mint).with_for_update())
                if not row:
                    raise ValueError("Asset not registered; use add-asset first")
                if (row.symbol, row.rwa_id, row.reference_symbol) != (
                    data.symbol,
                    data.rwa_id,
                    data.reference_symbol,
                ):
                    raise ValueError("A ratio review cannot change the asset identity")
                row.units_per_token = data.units_per_token
                row.ratio_review_url = data.ratio_review_url
                row.ratio_reviewed_at = int(time.time())
                row.enabled = True
            else:
                row = Asset(**data.model_dump(), ratio_reviewed_at=int(time.time()))
                db.add(row)
            db.commit()
            print(
                json.dumps(
                    {
                        "asset_id": row.id,
                        "symbol": row.symbol,
                        "mint_slot": mint["slot"],
                        "reference_price": reference["price"],
                    },
                    indent=2,
                )
            )
    finally:
        await p.close()


def main():
    parser = argparse.ArgumentParser(description="Stracker operator CLI (no remote admin endpoints)")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("init-db", help="Development only; production uses alembic upgrade head")
    commands.add_parser("list-assets")
    d = commands.add_parser("discover")
    d.add_argument("rwa_id")
    a = commands.add_parser("add-asset")
    a.add_argument("json_file", help="Reviewed mapping incl. units_per_token and issuer documentation URL")
    review = commands.add_parser("review-asset", help="Explicitly review and update an existing issuer ratio")
    review.add_argument("json_file")
    disable = commands.add_parser("disable-asset")
    disable.add_argument("asset_id")
    args = parser.parse_args()
    if args.command == "init-db":
        if get_settings().environment == "production":
            raise SystemExit("Use alembic upgrade head in production")
        Base.metadata.create_all(engine)
        print("Database initialized; no invented assets or prices seeded.")
    elif args.command == "discover":
        asyncio.run(discover(args.rwa_id))
    elif args.command == "add-asset":
        asyncio.run(add_asset(args.json_file))
    elif args.command == "review-asset":
        asyncio.run(add_asset(args.json_file, review=True))
    elif args.command == "list-assets":
        with SessionLocal() as db:
            print(
                json.dumps(
                    [
                        {"id": a.id, "symbol": a.symbol, "enabled": a.enabled, "mint": a.mint}
                        for a in db.scalars(select(Asset))
                    ],
                    indent=2,
                )
            )
    elif args.command == "disable-asset":
        with SessionLocal() as db:
            result = db.execute(update(Asset).where(Asset.id == args.asset_id).values(enabled=False))
            db.commit()
            print(f"Disabled {result.rowcount} asset(s)")


if __name__ == "__main__":
    main()
