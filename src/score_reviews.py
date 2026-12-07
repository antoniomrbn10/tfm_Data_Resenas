"""
Calcula la alerta de cada reseña y escribe la tabla `gold_predictions` (entrega 3).

Lógica (ver docs/entregas/03_machine_learning.md, apartado 5):
  - stars_alert : 1 si la valoración es <= STARS_MAX (3).
  - text_score  : probabilidad de que un modelo preentrenado asigne <= 3 estrellas al TEXTO
                  (sin reentrenar). Vacía si la reseña no tiene texto.
  - text_alert  : 1 si text_score >= TEXT_THRESHOLD (0,5; umbral por defecto, no ajustado).
  - alert_level : 'alta'    si stars_alert
                  'revisar' si no hay stars_alert pero sí text_alert
                  'ninguna' en el resto

Uso (desde la raíz del repo, con data/reviews.db generado por src/pipeline.py):
    python src/score_reviews.py
"""
import sqlite3
from pathlib import Path

import numpy as np
import pandas as pd

from data_version import verify_private_manifest
from model_registry import get_active_model

def _project_root() -> Path:
    """Encuentra la raíz tanto en el checkout como al usar el comando instalado."""
    for candidate in (Path(__file__).resolve().parents[1], Path.cwd()):
        if (candidate / "src").is_dir() and (candidate / "data").is_dir():
            return candidate
    raise RuntimeError("Ejecuta el scorer desde la raíz del proyecto.")


ROOT = _project_root()
DB = ROOT / "data" / "reviews.db"
DATA_MANIFEST = ROOT / "data" / "bronze_manifest.json"

MODEL_RECORD = get_active_model()
PRE_MODEL = MODEL_RECORD["source"]["repository"]
MODEL_REVISION = MODEL_RECORD["source"]["revision"]
MODEL_VERSION = f"{PRE_MODEL}@{MODEL_REVISION}"
STARS_MAX = 3          # alerta por estrellas si rating <= 3
MODEL_MAX_STARS = 3    # el modelo puntúa P(<= 3 estrellas)
TEXT_THRESHOLD = 0.5   # umbral por defecto del modelo (fijado en docs/protocolo_evaluacion.md)


def hf_scorer():
    """Devuelve una función texts -> scores (probabilidad de <= MODEL_MAX_STARS estrellas)."""
    from transformers import pipeline  # import tardío: solo hace falta al puntuar

    clf = pipeline("text-classification", model=PRE_MODEL, revision=MODEL_REVISION,
                   top_k=None, truncation=True, max_length=256)

    def score(texts: list[str]) -> np.ndarray:
        out = clf(list(texts), batch_size=16)
        # etiquetas '1 star' ... '5 stars'
        return np.array([sum(o["score"] for o in r if int(o["label"][0]) <= MODEL_MAX_STARS) for r in out])

    return score


def build_predictions(gold: pd.DataFrame, scorer, dataset_version: str = "unspecified") -> pd.DataFrame:
    out = pd.DataFrame({"review_id": gold["review_id"]})
    out["stars_alert"] = (gold["rating"] <= STARS_MAX).astype(int)

    out["text_score"] = np.nan
    has_text = gold["has_text"] == 1
    if has_text.any():
        out.loc[has_text, "text_score"] = np.round(scorer(gold.loc[has_text, "text"].tolist()), 4)

    out["text_alert"] = (out["text_score"] >= TEXT_THRESHOLD).astype(int)  # NaN -> 0 (sin texto, sin aviso de texto)
    out["alert_level"] = np.where(out["stars_alert"] == 1, "alta",
                          np.where(out["text_alert"] == 1, "revisar", "ninguna"))
    out["model_version"] = MODEL_VERSION
    out["dataset_version"] = dataset_version
    return out


def main(scorer=None) -> pd.DataFrame:
    scorer = scorer or hf_scorer()
    if not DATA_MANIFEST.is_file():
        raise FileNotFoundError(
            "Falta la versión local de los datos. Ejecuta primero "
            "`python scripts/fingerprint_private_data.py`."
        )
    dataset_version = verify_private_manifest(ROOT / "data" / "bronze", DATA_MANIFEST)
    with sqlite3.connect(DB) as con:
        metadata = pd.read_sql("SELECT dataset_version FROM dataset_metadata", con)
        if metadata.empty or metadata.loc[0, "dataset_version"] != dataset_version:
            raise ValueError("La base reviews.db no corresponde a la versión actual de Bronze; regenera el pipeline.")
        gold = pd.read_sql("SELECT review_id, rating, has_text, text FROM gold_reviews", con)
        out = build_predictions(gold, scorer, dataset_version=dataset_version)
        out.to_sql("gold_predictions", con, if_exists="replace", index=False)

    print(f"{len(out)} reseñas | {int((out.text_score.notna()).sum())} con texto puntuado")
    print(out.alert_level.value_counts().to_dict())
    return out


if __name__ == "__main__":
    main()
