"""Validaciones de esquema e integridad para las capas de datos."""

from __future__ import annotations

from collections.abc import Iterable

import pandas as pd


STAR_RATINGS = {"ONE", "TWO", "THREE", "FOUR", "FIVE"}
RAW_REQUIRED = {"name", "starRating", "createTime", "updateTime"}
SILVER_REQUIRED = {
    "review_id", "rating", "created_at", "updated_at", "text_original",
    "text_translation", "reply_text", "reply_time", "was_edited",
}
GOLD_REQUIRED = {
    "review_id", "created_at", "year", "rating", "text", "has_text",
    "n_chars", "lang", "has_reply", "reply_text",
}
PERSONAL_FIELDS = {"displayName", "reviewer_name", "author_name", "profile_name"}


class DataContractError(ValueError):
    """Indica que un conjunto de datos no cumple el contrato del pipeline."""


def validate_raw_reviews(reviews: Iterable[dict]) -> None:
    """Valida los campos mínimos de Bronze antes de transformar los registros."""
    reviews = list(reviews)
    if not reviews:
        raise DataContractError("Bronze está vacío: no hay reseñas para procesar")
    for index, review in enumerate(reviews):
        missing = RAW_REQUIRED.difference(review)
        if missing:
            raise DataContractError(
                f"Reseña {index}: faltan campos requeridos: {', '.join(sorted(missing))}"
            )
        if not isinstance(review["name"], str) or not review["name"].strip():
            raise DataContractError(f"Reseña {index}: `name` debe ser texto no vacío")
        if review["starRating"] not in STAR_RATINGS:
            raise DataContractError(f"Reseña {index}: starRating fuera de rango")
        for field in ("createTime", "updateTime"):
            if pd.isna(pd.to_datetime(review[field], utc=True, errors="coerce")):
                raise DataContractError(f"Reseña {index}: {field} no es una fecha válida")
        if review.get("comment") is not None and not isinstance(review["comment"], str):
            raise DataContractError(f"Reseña {index}: comment debe ser texto o null")


def validate_silver(frame: pd.DataFrame) -> None:
    """Comprueba columnas, claves, tipos y rangos de Silver."""
    missing = SILVER_REQUIRED.difference(frame.columns)
    if missing:
        raise DataContractError(f"Silver: faltan columnas: {', '.join(sorted(missing))}")
    leaked = PERSONAL_FIELDS.intersection(frame.columns)
    if leaked:
        raise DataContractError(f"Silver contiene campos personales: {', '.join(sorted(leaked))}")
    if frame["review_id"].isna().any() or frame["review_id"].duplicated().any():
        raise DataContractError("Silver: review_id debe existir y ser único")
    if not frame["rating"].between(1, 5).all():
        raise DataContractError("Silver: rating debe estar entre 1 y 5")
    if frame[["created_at", "updated_at"]].isna().any().any():
        raise DataContractError("Silver: las fechas de creación y actualización son obligatorias")


def validate_gold(frame: pd.DataFrame) -> None:
    """Comprueba esquema y consistencia básica de Gold."""
    missing = GOLD_REQUIRED.difference(frame.columns)
    if missing:
        raise DataContractError(f"Gold: faltan columnas: {', '.join(sorted(missing))}")
    if frame["review_id"].isna().any() or frame["review_id"].duplicated().any():
        raise DataContractError("Gold: review_id debe existir y ser único")
    if not frame["rating"].between(1, 5).all():
        raise DataContractError("Gold: rating debe estar entre 1 y 5")
    if not (frame["has_text"].astype(bool) == frame["text"].notna()).all():
        raise DataContractError("Gold: has_text debe coincidir con la presencia de text")
    longitud = frame["text"].fillna("").str.len()
    if not (longitud == frame["n_chars"]).all():
        raise DataContractError("Gold: n_chars no coincide con la longitud del texto")
