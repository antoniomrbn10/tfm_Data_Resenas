"""Crea un manifiesto local del Bronze privado, excluido del repositorio."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from data_version import write_private_manifest  # noqa: E402


def main() -> None:
    output = ROOT / "data" / "bronze_manifest.json"
    manifest = write_private_manifest(ROOT / "data" / "bronze", output)
    print(f"ID local: {manifest['dataset_id']}")
    print(f"Manifiesto local (no versionar): {output.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
