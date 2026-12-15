"""Build a single-file demo preview; production runs on Next.js App Router."""

import argparse
from pathlib import Path
import shutil
import subprocess

root = Path(__file__).resolve().parent.parent
parser = argparse.ArgumentParser()
parser.add_argument("--output", default=str(root / "frontend-preview.html"))
args = parser.parse_args()
subprocess.run(["npm", "run", "build:portable"], cwd=root / "frontend", check=True)
shutil.copyfile(root / "frontend/portable/index.html", args.output)
print("Portable frontend preview:", args.output)
