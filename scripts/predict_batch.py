"""Predice un CSV con columnas review_id,rating,text y escribe otro CSV."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from predict_batch import run_batch  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, help="CSV con review_id, rating y text")
    parser.add_argument("output", type=Path, help="ruta del CSV de predicciones")
    args = parser.parse_args()
    predictions = run_batch(args.input, args.output)
    print(f"Predicciones: {len(predictions)} filas -> {args.output}")


if __name__ == "__main__":
    main()
