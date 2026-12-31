"""Run from apps/api with uv run python scripts/export_openapi.py."""

import json
import sys
from pathlib import Path

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "app"))

from main import app  # noqa: E402

if __name__ == "__main__":
    (root / "openapi.json").write_text(
        json.dumps(app.openapi(), ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
