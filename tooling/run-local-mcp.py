"""Launch installed official MCP over stdio; no shell interpolation or keys in argv."""

import os
from pathlib import Path
import shutil
import sys
from dotenv import load_dotenv

root = Path(__file__).resolve().parent.parent
load_dotenv(root / ".env")
plan = os.environ.get("COINGECKO_PLAN", "pro")
key_name = "COINGECKO_PRO_API_KEY" if plan == "pro" else "COINGECKO_DEMO_API_KEY"
key = os.environ.get(key_name) or os.environ.get("COINGECKO_API_KEY")
if not key:
    sys.exit("Local CoinGecko MCP needs COINGECKO_API_KEY in .env. Use the free remote MCP without a key.")
env = {**os.environ, key_name: key, "COINGECKO_ENVIRONMENT": plan}
node = root / "node_modules/.bin/node"
executable = str(node) if node.exists() else shutil.which("node")
if not executable:
    sys.exit("Run npm ci first (Node.js required).")
entry = root / "node_modules/@coingecko/coingecko-mcp/index.js"
if not entry.exists():
    sys.exit("Run npm ci to install the official MCP package.")
os.chdir(root)
os.execve(executable, [executable, str(entry), "--transport", "stdio", "--code-allow-http-gets"], env)
