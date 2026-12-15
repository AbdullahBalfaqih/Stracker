"""Download public company/issuer marks. Reference logos do not imply affiliation."""

from pathlib import Path
import hashlib
import json
import httpx

root = Path(__file__).resolve().parent.parent
out = root / "frontend/src/brand-assets"
items = {
    "nvidia": [
        "https://assets.coingecko.com/rwas/images/3/standard/NVDA.png?1779774246",
        "https://images.financialmodelingprep.com/symbol/NVDA.png",
    ],
    "apple": [
        "https://assets.coingecko.com/rwas/images/183/standard/open-uri20260428-58-n9xgpj.?1777362619",
        "https://images.financialmodelingprep.com/symbol/AAPL.png",
    ],
    "tesla": ["https://images.financialmodelingprep.com/symbol/TSLA.png"],
    "microsoft": ["https://images.financialmodelingprep.com/symbol/MSFT.png"],
    "spy": ["https://images.financialmodelingprep.com/symbol/SPY.png"],
    "gld": ["https://images.financialmodelingprep.com/symbol/GLD.png"],
    "coingecko": ["https://superteam.fun/assets/hackathon/long-tail/coingecko-mark.svg"],
    "solana": ["https://assets.coingecko.com/asset_platforms/images/5/small/solana.png?1706606708"],
    "superteam": ["https://superteam.fun/assets/hackathon/long-tail/superteam.svg"],
}
records = []
with httpx.Client(timeout=20, follow_redirects=True) as c:
    for name, urls in items.items():
        for u in urls:
            try:
                r = c.get(u)
                if r.status_code != 200 or "image" not in r.headers.get("content-type", ""):
                    continue
                ext = "svg" if "svg" in r.headers.get("content-type", "") else "png"
                file = out / (name + "." + ext)
                file.write_bytes(r.content)
                records.append(
                    {
                        "name": name,
                        "source": u,
                        "file": str(file.relative_to(root)),
                        "sha256": hashlib.sha256(r.content).hexdigest(),
                    }
                )
                print(name, ext, len(r.content))
                break
            except httpx.HTTPError:
                pass
        else:
            print("UNAVAILABLE:", name)
(root / "frontend/src/brand-assets/sources.json").write_text(json.dumps(records, indent=2) + "\n")
