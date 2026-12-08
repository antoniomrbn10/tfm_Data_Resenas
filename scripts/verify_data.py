"""Verifica o actualiza el manifiesto de los datos públicos sintéticos."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from data_version import public_manifest, verify_public_manifest  # noqa: E402


PUBLIC_FILES = [
    "data/sample/bronze_demo/demo_reviews_1.json",
    "data/sample/bronze_demo/demo_reviews_2.json",
    "data/sample/demo_silver.csv",
    "data/sample/demo_gold.csv",
    "data/sample/holdout_ids.csv",
    "data/sample/inference_example.csv",
    "data/holdout_labels.csv",
    "resultados/holdout_resultados.csv",
    "resultados/resultados_comparacion.csv",
]
MANIFEST = ROOT / "data" / "sample" / "manifest.json"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--write",
        action="store_true",
        help="actualiza el manifiesto usando solo la lista fija de archivos públicos",
    )
    args = parser.parse_args()
    if args.write:
        manifest = public_manifest(ROOT, PUBLIC_FILES)
        MANIFEST.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"Manifiesto actualizado: {MANIFEST.relative_to(ROOT)}")
    else:
        # La lista aprobada forma parte del contrato: no aceptar rutas añadidas
        # manualmente al manifiesto (por ejemplo, un archivo fuera de la demo).
        saved = json.loads(MANIFEST.read_text(encoding="utf-8"))
        saved_paths = sorted(item.get("path", "") for item in saved.get("files", []))
        if saved_paths != sorted(PUBLIC_FILES):
            raise ValueError("El manifiesto no coincide con la lista fija de datos públicos")
        manifest = verify_public_manifest(ROOT, MANIFEST)
        print(f"Datos públicos íntegros: {manifest['dataset_id']}")


if __name__ == "__main__":
    main()
