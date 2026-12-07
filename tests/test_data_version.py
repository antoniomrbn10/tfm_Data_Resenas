"""Pruebas de versionado sin leer datos privados."""

import json

from data_version import private_directory_manifest, public_manifest, verify_public_manifest


def test_manifiesto_publico_versiona_hash_y_verifica_integridad(tmp_path):
    file = tmp_path / "demo.json"
    file.write_text('{"synthetic": true}', encoding="utf-8")
    manifest_path = tmp_path / "manifest.json"
    manifest = public_manifest(tmp_path, ["demo.json"])
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")

    assert manifest["kind"] == "synthetic_public_demo"
    assert manifest["dataset_id"].startswith("demo-sha256:")
    assert verify_public_manifest(tmp_path, manifest_path) == manifest


def test_manifiesto_privado_no_publica_nombres_ni_contenido(tmp_path):
    raw = tmp_path / "private"
    raw.mkdir()
    (raw / "takeout.json").write_text('{"comment": "review text"}', encoding="utf-8")

    serialized = json.dumps(private_directory_manifest(raw))

    assert "takeout.json" not in serialized
    assert "review text" not in serialized
