"""Pruebas unitarias del ETL con reseñas ficticias creadas en memoria."""

import pandas as pd

from pipeline import anon_id, build_gold, build_holdout, build_silver, split_comment


def _raw_review(name="accounts/reviews/example-1", rating="FOUR", comment="Texto ficticio suficientemente largo"):
    return {
        "name": name,
        "starRating": rating,
        "createTime": "2024-01-02T10:00:00Z",
        "updateTime": "2024-01-02T10:00:00Z",
        "comment": comment,
        "reviewer": {"displayName": "Nombre Ficticio"},
        "reviewReply": {"comment": "Respuesta ficticia", "updateTime": "2024-01-03T10:00:00Z"},
    }


def test_split_comment_separa_original_y_traduccion():
    original, traduccion = split_comment("Texto original\n(Translated by Google)\nTranslated text")
    assert original == "Texto original"
    assert traduccion == "Translated text"


def test_silver_convierte_rating_deduplica_y_no_conserva_perfil_personal():
    raw = [_raw_review(), _raw_review()]

    silver = build_silver(raw)

    assert len(silver) == 1
    assert silver.loc[0, "rating"] == 4
    assert "reviewer" not in silver.columns
    assert "displayName" not in silver.columns
    assert silver.loc[0, "review_id"] == anon_id(raw[0]["name"])
    assert silver.loc[0, "review_id"] != raw[0]["name"]


def test_gold_tiene_esquema_de_consumo_y_preserva_indicadores():
    silver = build_silver([_raw_review()])

    gold = build_gold(silver)

    assert {
        "review_id", "created_at", "year", "rating", "text", "has_text",
        "n_chars", "lang", "has_reply", "reply_text",
    } == set(gold.columns)
    assert gold.loc[0, "year"] == 2024
    assert bool(gold.loc[0, "has_text"])
    assert bool(gold.loc[0, "has_reply"])


def test_holdout_es_determinista_y_estratificado():
    filas = []
    for i in range(16):
        filas.append({"review_id": f"crit-{i:02}", "rating": 2, "has_text": True})
        filas.append({"review_id": f"rest-{i:02}", "rating": 5, "has_text": True})
    gold = pd.DataFrame(filas)

    primera = build_holdout(gold)
    segunda = build_holdout(gold)

    pd.testing.assert_frame_equal(primera, segunda)
    assert len(primera) == 8
    assert primera["stratum"].value_counts().to_dict() == {"critica": 4, "resto": 4}
