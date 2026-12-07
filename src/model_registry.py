"""Lectura y validación del registro ligero de modelos del proyecto."""

from __future__ import annotations

import json
from pathlib import Path


def _find_registry() -> Path:
    for root in (Path(__file__).resolve().parents[1], Path.cwd()):
        candidate = root / "models" / "registry.json"
        if candidate.is_file():
            return candidate
    raise FileNotFoundError("No se encuentra models/registry.json; ejecuta desde la raíz del proyecto")


REGISTRY_PATH = _find_registry()


def load_registry(path: Path = REGISTRY_PATH) -> dict:
    registry = json.loads(path.read_text(encoding="utf-8"))
    if registry.get("schema_version") != 1 or not registry.get("versions"):
        raise ValueError(f"Registro de modelos inválido: {path}")
    for version in registry["versions"]:
        source = version.get("source", {})
        signature = version.get("signature", {})
        if not source.get("repository") or not source.get("revision"):
            raise ValueError("Cada versión registrada necesita repository y revision")
        if not signature.get("inputs") or not signature.get("outputs"):
            raise ValueError("Cada versión registrada necesita firma de entrada y salida")
    return registry


def get_active_model(path: Path = REGISTRY_PATH) -> dict:
    """Devuelve la versión activa del registro ligero."""
    registry = load_registry(path)
    production = [
        version for version in registry["versions"]
        if version.get("status") == "active"
    ]
    if len(production) != 1:
        raise ValueError("El registro debe declarar exactamente una versión active")
    return {"name": registry["registered_model"], **production[0]}
