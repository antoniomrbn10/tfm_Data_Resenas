"""Contrato y ejecución de inferencia batch para archivos CSV."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from data_version import sha256_file
from score_reviews import MODEL_VERSION, build_predictions, hf_scorer


REQUIRED_COLUMNS = {"review_id", "rating", "text"}
PREDICTION_COLUMNS = [
    "stars_alert", "text_score", "text_alert", "alert_level", "model_version",
    "dataset_version",
]


def validate_batch(frame: pd.DataFrame) -> pd.DataFrame:
    """Valida el contrato y devuelve una copia con tipos normalizados."""
    missing = REQUIRED_COLUMNS.difference(frame.columns)
    if missing:
        raise ValueError(f"Faltan columnas de entrada: {', '.join(sorted(missing))}")
    collisions = set(PREDICTION_COLUMNS).intersection(frame.columns)
    if collisions:
        raise ValueError(f"La entrada contiene columnas reservadas: {', '.join(sorted(collisions))}")
    if frame.empty:
        raise ValueError("El CSV de entrada no contiene filas")
    result = frame.copy()
    ids = result["review_id"].astype("string").str.strip()
    if ids.isna().any() or ids.eq("").any() or ids.duplicated().any():
        raise ValueError("review_id debe ser no vacío y único")
    result["review_id"] = ids
    rating = pd.to_numeric(result["rating"], errors="coerce")
    if rating.isna().any() or not rating.between(1, 5).all() or not rating.mod(1).eq(0).all():
        raise ValueError("rating debe ser un entero entre 1 y 5")
    result["rating"] = rating.astype(int)
    text = result["text"]
    invalid_text = text.notna() & ~text.map(lambda value: isinstance(value, str))
    if invalid_text.any():
        raise ValueError("text debe ser texto o estar vacío")
    result["text"] = text.map(lambda value: value if isinstance(value, str) and value.strip() else None)
    return result


def predict_batch(frame: pd.DataFrame, scorer, dataset_version: str) -> pd.DataFrame:
    """Aplica la política del producto y conserva las columnas de entrada."""
    inputs = validate_batch(frame)
    has_text = inputs["text"].notna()
    scoring_input = pd.DataFrame({
        "review_id": inputs["review_id"],
        "rating": inputs["rating"],
        "has_text": has_text.astype(int),
        "text": inputs["text"],
    })
    predictions = build_predictions(scoring_input, scorer, dataset_version=dataset_version)
    return pd.concat(
        [inputs.reset_index(drop=True), predictions[PREDICTION_COLUMNS].reset_index(drop=True)],
        axis=1,
    )


def run_batch(input_path: Path, output_path: Path, scorer=None) -> pd.DataFrame:
    if not input_path.is_file():
        raise FileNotFoundError(f"No existe el CSV de entrada: {input_path}")
    if input_path.resolve() == output_path.resolve():
        raise ValueError("El archivo de salida debe ser distinto del archivo de entrada")
    frame = pd.read_csv(input_path, dtype={"review_id": "string", "text": "string"})
    dataset_version = f"file-sha256:{sha256_file(input_path)}"
    predictions = predict_batch(frame, scorer or hf_scorer(), dataset_version)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    predictions.to_csv(output_path, index=False)
    return predictions
