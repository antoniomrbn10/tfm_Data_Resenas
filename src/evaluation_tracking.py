"""Métricas comparables y trazabilidad de evaluaciones, sin guardar reseñas."""

from __future__ import annotations

import json
import subprocess
import uuid
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

from model_registry import get_active_model


def _project_root() -> Path:
    for root in (Path(__file__).resolve().parents[1], Path.cwd()):
        if (root / "src").is_dir() and (root / "data").is_dir():
            return root
    raise RuntimeError("Ejecuta el seguimiento de evaluación desde la raíz del proyecto")


ROOT = _project_root()
DB_PATH = ROOT / "data" / "reviews.db"
LABELS_PATH = ROOT / "data" / "holdout_labels.csv"
OUTPUT_DIR = ROOT / "data" / "evaluation_runs"


def binary_metrics(actual, predicted) -> dict:
    """Devuelve métricas binarias y recuentos con convención positiva=1."""
    y_true = np.asarray(actual, dtype=bool)
    y_pred = np.asarray(predicted, dtype=bool)
    if y_true.shape != y_pred.shape or y_true.size == 0:
        raise ValueError("Las etiquetas y predicciones deben tener igual tamaño no vacío")
    tp = int(np.sum(y_true & y_pred))
    fp = int(np.sum(~y_true & y_pred))
    tn = int(np.sum(~y_true & ~y_pred))
    fn = int(np.sum(y_true & ~y_pred))
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    return {
        "n": int(y_true.size), "tp": tp, "fp": fp, "tn": tn, "fn": fn,
        "precision": round(precision, 6), "recall": round(recall, 6), "f1": round(f1, 6),
    }


def evaluate_systems(frame: pd.DataFrame) -> dict:
    """Compara las reglas fijadas y el modelo sobre las mismas filas etiquetadas."""
    required = {"rating", "text_alert", "etiqueta"}
    missing = required.difference(frame.columns)
    if missing:
        raise ValueError(f"Faltan columnas de evaluación: {', '.join(sorted(missing))}")
    evaluable = frame[frame["etiqueta"].isin(["SI", "NO"])].copy()
    if evaluable.empty:
        raise ValueError("No hay filas SI/NO para evaluar")
    actual = evaluable["etiqueta"].eq("SI")
    by_name = {
        "estrellas_le_2": evaluable["rating"].le(2),
        "estrellas_le_3": evaluable["rating"].le(3),
        "modelo_texto": evaluable["text_alert"].eq(1),
        "combinacion": evaluable["rating"].le(3) | evaluable["text_alert"].eq(1),
    }
    return {name: binary_metrics(actual, predicted) for name, predicted in by_name.items()}


def _git_revision() -> str | None:
    try:
        return subprocess.run(
            ["git", "rev-parse", "HEAD"], cwd=ROOT, check=True,
            capture_output=True, text=True,
        ).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return None


def create_evaluation_report(frame: pd.DataFrame, dataset_version: str) -> dict:
    model = get_active_model()
    return {
        "run_id": str(uuid.uuid4()),
        "created_at": datetime.now(timezone.utc).isoformat(),
        "git_revision": _git_revision(),
        "dataset_version": dataset_version,
        "model": {
            "registered_name": model["name"],
            "version": model["version"],
            "role": model["role"],
            "repository": model["source"]["repository"],
            "revision": model["source"]["revision"],
        },
        "evaluation": {
            "positive_label": "SI",
            "excluded_labels": ["EXCLUIDA"],
            "decision_policy": model["decision_policy"],
            "systems": evaluate_systems(frame),
        },
        "contains_review_text": False,
        "contains_review_ids": False,
    }


def run_evaluation(db_path: Path = DB_PATH, labels_path: Path = LABELS_PATH,
                   output_dir: Path = OUTPUT_DIR) -> Path:
    import sqlite3

    if not labels_path.is_file():
        raise FileNotFoundError(f"No existe el archivo de etiquetas: {labels_path}")
    labels = pd.read_csv(labels_path)
    if not {"review_id", "etiqueta"}.issubset(labels.columns):
        raise ValueError("holdout_labels.csv debe contener review_id y etiqueta")
    if labels["review_id"].duplicated().any():
        raise ValueError("holdout_labels.csv contiene review_id duplicados")
    if not set(labels["etiqueta"].dropna()).issubset({"SI", "NO", "EXCLUIDA"}):
        raise ValueError("Etiquetas permitidas: SI, NO y EXCLUIDA")

    with sqlite3.connect(db_path) as connection:
        metadata = pd.read_sql_query("SELECT dataset_version FROM dataset_metadata", connection)
        predictions = pd.read_sql_query("SELECT review_id, text_alert, dataset_version FROM gold_predictions", connection)
        gold = pd.read_sql_query("SELECT review_id, rating FROM gold_reviews", connection)
        holdout = pd.read_sql_query("SELECT review_id FROM holdout_reviews", connection)
    if metadata.empty or not predictions["dataset_version"].eq(metadata.loc[0, "dataset_version"]).all():
        raise ValueError("Las predicciones y la metadata no corresponden a la misma versión de datos")
    frame = (holdout.merge(gold, on="review_id", validate="one_to_one")
             .merge(predictions.drop(columns="dataset_version"), on="review_id", validate="one_to_one")
             .merge(labels, on="review_id", validate="one_to_one"))
    if len(frame) != len(labels):
        raise ValueError("No todas las etiquetas corresponden al hold-out y las predicciones")
    report = create_evaluation_report(frame, str(metadata.loc[0, "dataset_version"]))
    output_dir.mkdir(parents=True, exist_ok=True)
    report_path = output_dir / f"{report['run_id']}.json"
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return report_path


def main() -> None:
    path = run_evaluation()
    print(f"Evaluación registrada: {path.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
