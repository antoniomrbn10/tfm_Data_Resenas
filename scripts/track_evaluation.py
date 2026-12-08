"""Registra métricas agregadas de la evaluación del hold-out."""

from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from evaluation_tracking import main  # noqa: E402


if __name__ == "__main__":
    main()
