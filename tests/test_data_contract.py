"""Contratos e manifiestos probados con datos ficticios y temporales."""

import json

import pytest

from data_contract import DataContractError, validate_gold, validate_raw_reviews
from data_version import private_directory_manifest, public_manifest, verify_public_manifest
from pipeline import build_gold, build_silver


def _raw_review(rating="FOUR"):
    return {
        "name": "accounts/reviews/synthetic-1",
        "starRating": rating,
        "createTime": "2024-01-02T10:00:00Z",
        "updateTime": "2024-01-02T10:00:00Z",
        "comment": "Texto sintético para probar el contrato",
        "reviewer": {"displayName": "Nombre inventado"},
        "reviewReply": None,
    }


def test_rechaza_rating_fuera_del_esquema():
    review = _raw_review(rating="SIX")
    with pytest.raises(DataContractError, match="starRating fuera de rango"):
        validate_raw_reviews([review])


def test_rechaza_campos_obligatorios_ausentes():
    with pytest.raises(DataContractError, match="faltan campos requeridos"):
        validate_raw_reviews([{"name": "review-id"}])


def test_pipeline_satisface_contratos_silver_y_gold():
    silver = build_silver([_raw_review()])
    gold = build_gold(silver)

    assert silver["rating"].between(1, 5).all()
    assert gold["rating"].between(1, 5).all()
    validate_gold(gold)


def test_gold_rechaza_nchars_incoherente():
    gold = build_gold(build_silver([_raw_review()]))
    gold.loc[0, "n_chars"] += 1
    with pytest.raises(DataContractError, match="n_chars"):
        validate_gold(gold)


def test_public_manifest_detecta_cambio_de_archivo(tmp_path):
    item = tmp_path / "sample.json"
    item.write_text('{"reviews": []}', encoding="utf-8")
    manifest_path = tmp_path / "manifest.json"
    manifest = public_manifest(tmp_path, ["sample.json"])
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")

    verify_public_manifest(tmp_path, manifest_path)
    item.write_text('{"reviews": [1]}', encoding="utf-8")

    with pytest.raises(ValueError, match="no coincide"):
        verify_public_manifest(tmp_path, manifest_path)


def test_private_manifest_no_guarda_nombres_ni_contenido(tmp_path):
    private = tmp_path / "bronze"
    private.mkdir()
    (private / "fichero_cliente.json").write_text(
        '{"comment":"Texto privado ficticio de una reseña"}', encoding="utf-8"
    )
    manifest = private_directory_manifest(private)
    serialized = json.dumps(manifest, ensure_ascii=False)

    assert manifest["file_count"] == 1
    assert "fichero_cliente.json" not in serialized
    assert "Texto privado ficticio" not in serialized
    assert len(manifest["file_hashes"][0]) == 64
