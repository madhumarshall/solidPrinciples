from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent


class CatalogError(RuntimeError):
    pass


class SolidCatalog:
    def __init__(self) -> None:
        try:
            raw = json.loads((ROOT / "data" / "principles.json").read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise CatalogError(f"Could not load SOLID catalog: {exc}") from exc
        self.principles = raw.get("principles", [])
        self.by_id = {item["id"]: item for item in self.principles}
        if len(self.principles) != 5 or len(self.by_id) != 5:
            raise CatalogError("Expected exactly five SOLID principles.")

    def validate_keys(self, keys: set[str]) -> None:
        if keys != set(self.by_id):
            raise CatalogError(
                f"Example catalog mismatch: expected={sorted(self.by_id)}, found={sorted(keys)}"
            )
