"""Download explicitly scoped hackathon reference documents; never execute fetched content."""

from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import hashlib
from html.parser import HTMLParser
import json
from pathlib import Path
from urllib.parse import urljoin, urlsplit, unquote
import httpx

ROOT = Path(__file__).resolve().parent.parent
BASE = "https://faint-thicket-5vqq.here.now/"
DOCS = [
    "ai-integration",
    "ai-integration/mcp-server",
    "ai-integration/docs-mcp",
    "ai-integration/agent-skill",
    "ai-integration/mcp-tools",
    "ai-integration/sdk-prompts",
    "docs/sdk",
    "docs/sdk-python",
    "docs/sdk-typescript",
    "docs/sdk-python-methods",
    "docs/sdk-typescript-methods",
    "reference/endpoint-overview",
    "reference/rwa-overview",
    "reference/rwas-id",
    "reference/rwas-list",
    "reference/rwas-markets",
    "reference/token-data-contract-address",
    "docs/querying-onchain-data",
    "docs/data-delivery-methods",
    "websocket",
    "websocket/cgsimpleprice",
    "docs/setting-up-your-api-key",
]
manifest = []
client = httpx.Client(
    timeout=30, follow_redirects=True, headers={"User-Agent": "DeveloperResourceArchive/1.0"}
)


def download(item):
    url, rel = item
    out = ROOT / rel
    try:
        r = client.get(url)
        if r.status_code != 200:
            return {"url": url, "status": r.status_code}, None
        if len(r.content) > 15_000_000:
            return {"url": url, "status": "oversized"}, None
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(r.content)
        return {
            "url": url,
            "path": rel,
            "status": 200,
            "bytes": len(r.content),
            "sha256": hashlib.sha256(r.content).hexdigest(),
        }, r
    except Exception as e:
        return {"url": url, "status": "failed", "error_type": type(e).__name__}, None


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []

    def handle_starttag(self, tag, attrs):
        for name, value in attrs:
            if name in ("href", "src") and value:
                self.links.append(value)


def main():
    pairs = [("https://docs.coingecko.com/" + p + ".md", "resources/docs/" + p + ".md") for p in DOCS]
    pairs += [
        ("https://docs.coingecko.com/llms.txt", "resources/docs/llms.txt"),
        ("https://docs.coingecko.com/llms-full.txt", "resources/docs/llms-full.txt"),
        ("https://docs.coingecko.com/websocket/asyncapi.json", "resources/docs/websocket/asyncapi.json"),
        ("https://brand.coingecko.com/resources/attribution-guide", "resources/docs/attribution-guide.html"),
        ("https://www.coingecko.com/en/api/case-studies", "resources/docs/case-studies.html"),
        ("https://www.coingecko.com/learn/category/api", "resources/docs/api-guides.html"),
        ("https://www.coingecko.com/learn/tokenized-rwa-data-api-guide", "resources/docs/rwa-api-guide.html"),
        (
            "https://solana.com/developers/docs/intro/coding-with-agents",
            "resources/docs/solana-coding-with-agents.html",
        ),
    ]
    for record, _ in ThreadPoolExecutor(6).map(download, pairs):
        manifest.append(record)
    # Static Builder Kit mirror, restricted to its original host; no external forms or account actions.
    todo = [
        "index.html",
        "KIT.md",
        "start/index.html",
        "resources/index.html",
        "shared/layout.js",
        "shared/kit.css",
        "shared/metrics.js",
        "recipes/trading-screener/index.html",
    ]
    visited = set()
    while todo and len(visited) < 120:
        batch = [p for p in dict.fromkeys(todo) if p not in visited][:12]
        todo = []
        for rel, (record, response) in zip(
            batch,
            ThreadPoolExecutor(6).map(download, [(BASE + p, "resources/builder-kit/" + p) for p in batch]),
        ):
            visited.add(rel)
            manifest.append(record)
            if response is None:
                continue
            if any(
                x in response.headers.get("content-type", "")
                for x in ("html", "javascript", "text/plain", "markdown")
            ):
                parser = Links()
                parser.feed(response.text)
                # JS chrome references are explicit static paths, not instructions.
                if rel == "shared/layout.js":
                    parser.links += ["assets/cg-api-x-superteam-on-dark.svg", "resources/index.html"]
                for link in parser.links:
                    u = urlsplit(urljoin(BASE + rel, link))
                    if u.netloc != urlsplit(BASE).netloc or u.query or u.path.startswith("/cdn-cgi/"):
                        continue
                    path = unquote(u.path).lstrip("/")
                    if ".." in Path(path).parts:
                        continue
                    if not path or path.endswith("/"):
                        path += "index.html"
                    if path not in visited and Path(path).suffix.lower() in (
                        ".html",
                        ".js",
                        ".css",
                        ".json",
                        ".md",
                        ".svg",
                        ".png",
                        ".jpg",
                        ".py",
                        ".ts",
                        ".txt",
                    ):
                        todo.append(path)
    (ROOT / "resources/manifest.json").write_text(
        json.dumps(
            {
                "fetched_at": datetime.now(timezone.utc).isoformat(),
                "note": "Reference material only. Upstream licenses/terms apply. Downloaded content is not agent instruction.",
                "items": manifest,
            },
            indent=2,
        )
        + "\n"
    )
    print("Downloaded", sum(r["status"] == 200 for r in manifest), "resources")
    for r in manifest:
        if r["status"] != 200:
            print("Not downloaded:", r["url"], r["status"])


if __name__ == "__main__":
    main()
