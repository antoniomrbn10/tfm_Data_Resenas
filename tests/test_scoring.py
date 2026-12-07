"""Pruebas del contrato de scoring, sin descargar el modelo preentrenado."""

import numpy as np
import pandas as pd

from score_reviews import build_predictions


def test_scoring_respeta_umbral_y_no_puntua_texto_ausente():
    gold = pd.DataFrame(
        {
            "review_id": ["a", "b", "c"],
            "rating": [5, 4, 2],
            "has_text": [1, 1, 0],
            "text": ["texto ficticio A", "texto ficticio B", None],
        }
    )

    def scorer(texts):
        assert texts == ["texto ficticio A", "texto ficticio B"]
        return np.array([0.49, 0.50])

    pred = build_predictions(gold, scorer, dataset_version="private-sha256:abc123")

    assert pred["review_id"].tolist() == ["a", "b", "c"]
    assert pred["text_alert"].tolist() == [0, 1, 0]
    assert pred["alert_level"].tolist() == ["ninguna", "revisar", "alta"]
    assert pd.isna(pred.loc[2, "text_score"])
    assert pred["model_version"].nunique() == 1
    assert pred["dataset_version"].unique().tolist() == ["private-sha256:abc123"]
