"""Hashes y manifiestos para datos públicos sintéticos y datos privados locales."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _public_text_fingerprint(path: Path) -> tuple[str, int]:
    """Hash público estable entre Windows y Linux (normaliza finales de línea)."""
    content = path.read_bytes().replace(b"\r\n", b"\n").replace(b"\r", b"\n")
    return hashlib.sha256(content).hexdigest(), len(content)


def public_manifest(root: Path, relative_paths: list[str]) -> dict:
    """Construye un manifiesto solo desde una lista explícita de archivos públicos."""
    files = []
    for relative in sorted(relative_paths):
        path = (root / relative).resolve()
        if root.resolve() not in path.parents:
            raise ValueError(f"Ruta fuera del repositorio: {relative}")
        if not path.is_file():
            raise FileNotFoundError(f"No existe el archivo público versionado: {relative}")
        digest, size = _public_text_fingerprint(path)
        files.append({"path": relative.replace("\\", "/"), "sha256": digest, "bytes": size})
    aggregate = hashlib.sha256(
        "\n".join(f"{item['path']}:{item['sha256']}" for item in files).encode("utf-8")
    ).hexdigest()
    return {
        "schema_version": 1,
        "dataset_id": f"demo-sha256:{aggregate}",
        "kind": "synthetic_public_demo",
        "files": files,
    }


def verify_public_manifest(root: Path, manifest_path: Path) -> dict:
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    expected = manifest.get("files", [])
    if not expected:
        raise ValueError("El manifiesto no contiene archivos")
    calculated = public_manifest(root, [item["path"] for item in expected])
    if calculated != manifest:
        raise ValueError("El manifiesto no coincide: faltan, cambiaron o se añadieron datos públicos")
    return manifest


def private_directory_manifest(directory: Path, *, source: str = "Google Takeout privado") -> dict:
    """Resume Bronze privado sin incluir nombres de archivo ni reseñas en el JSON."""
    paths = sorted(directory.glob("*.json"))
    if not paths:
        raise FileNotFoundError(f"No se encontraron JSON en {directory}")
    entries = sorted((sha256_file(path), path.stat().st_size) for path in paths)
    aggregate = hashlib.sha256(
        "\n".join(f"{digest}:{size}" for digest, size in entries).encode("ascii")
    ).hexdigest()
    return {
        "schema_version": 1,
        "dataset_id": f"private-sha256:{aggregate}",
        "source": source,
        "file_count": len(entries),
        "total_bytes": sum(size for _, size in entries),
        "file_hashes": [digest for digest, _ in entries],
    }


def write_private_manifest(directory: Path, output: Path) -> dict:
    manifest = private_directory_manifest(directory)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return manifest


def load_private_dataset_id(manifest_path: Path) -> str:
    """Carga el identificador de la versión local del Bronze privado."""
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    dataset_id = manifest.get("dataset_id", "")
    if not dataset_id.startswith("private-sha256:"):
        raise ValueError(f"Manifiesto privado inválido: {manifest_path}")
    return dataset_id


def verify_private_manifest(directory: Path, manifest_path: Path) -> str:
    """Comprueba que Bronze coincide con su fingerprint local y devuelve su ID."""
    dataset_id = load_private_dataset_id(manifest_path)
    observed_id = private_directory_manifest(directory)["dataset_id"]
    if observed_id != dataset_id:
        raise ValueError(
            "Bronze cambió desde que se creó el manifiesto. Vuelve a ejecutar "
            "`python scripts/fingerprint_private_data.py` antes de procesar."
        )
    return dataset_id
