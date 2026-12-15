#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
command -v python >/dev/null || { echo 'Python 3.11+ is required'; exit 1; }
command -v npm >/dev/null || { echo 'Install Node.js 22+ (includes npm) first'; exit 1; }
python -m pip install -r requirements.lock
npm ci
export PATH="$PWD/node_modules/.bin:$PATH"
npm exec -- skills add coingecko/skills -y --agent claude-code cursor codex
npm exec -- skills add https://github.com/solana-foundation/solana-dev-skill -y --agent claude-code cursor codex
npm run tools:verify
npx tsc --noEmit
python tooling/verify_python_sdk.py
printf '\nInstalled. Optional network check: npm run mcp:probe\n'
printf 'API credentials and Pro OAuth are never fabricated. Configure your own .env.\n'
