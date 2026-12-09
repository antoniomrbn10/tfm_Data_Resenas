"""
MVP de Reseñas AI (Streamlit). Diseño: docs/entregas/04_diseno_frontal_ux.md

Ejecutar desde la raíz del repo:
    streamlit run src/app.py

Datos: por defecto, las reseñas INVENTADAS de data/sample/demo_gold.csv (generadas con
`python src/pipeline.py --demo`). Con datos reales, solo en el ordenador del propietario:
    RESENAS_DATOS=real streamlit run src/app.py        (lee data/reviews.db)
Sin descargar el modelo (solo avisos por estrellas):
    RESENAS_SIN_MODELO=1 streamlit run src/app.py
"""
import os
import sqlite3
import unicodedata
from pathlib import Path

import numpy as np
import pandas as pd
import streamlit as st

from score_reviews import DB, STARS_MAX, TEXT_THRESHOLD, build_predictions, hf_scorer

ROOT = Path(__file__).resolve().parents[1]
DEMO_CSV = ROOT / "data" / "sample" / "demo_gold.csv"
REAL = os.environ.get("RESENAS_DATOS") == "real"
NO_MODEL = os.environ.get("RESENAS_SIN_MODELO") == "1"

# Textos de data/plantillas_respuesta.md (validadas con los propietarios)
FIRMA = "El equipo de Cortijo Vistalegre"
CONTACTO = "restaurante@cortijovistalegre.com"
ASPECTOS = {  # reglas sencillas para el dato del borrador; si no hay coincidencia, se omite
    "la espera": ["esper", "tard", "lent", "demora"],
    "el servicio": ["camarer", "servicio", "atenci", "trato", " seca", " seco"],
    "el precio": ["caro", "precio", "cobr", "pagar"],
    "la comida": ["carne", "comida", "plato", "frio", "fria", "cocina", "postre"],
    "la limpieza": ["sucio", "limpi", "higien"],
}


def norm(t: str) -> str:
    t = unicodedata.normalize("NFKD", t.lower())
    return "".join(c for c in t if not unicodedata.combining(c))


def aspecto(texto: str):
    t = norm(texto)
    return next((a for a, kws in ASPECTOS.items() if any(k in t for k in kws)), None)


def borrador(texto: str, rating: int, nivel: str):
    asp = aspecto(texto) if texto else None
    if not texto:  # plantilla 4
        return None if rating <= STARS_MAX else f"Gracias por su valoración. ¡Le esperamos pronto! {FIRMA}"
    if nivel == "alta":  # plantilla 3
        motivo = f", especialmente en {asp}" if asp else ""
        return (f"Lamentamos que su visita no haya estado a la altura de lo que esperaba{motivo}. Nos tomamos muy en "
                f"serio su comentario. Nos gustaría conocer mejor lo ocurrido y poder atenderle como merece: "
                f"¿podría escribirnos a {CONTACTO}?\n{FIRMA}")
    if nivel == "revisar":  # plantilla 2 (versión sin el aspecto positivo)
        sobre = f" sobre {asp}" if asp else ""
        return (f"Gracias por su opinión y por tomarse el tiempo de escribirla. Agradecemos su comentario{sobre}: "
                f"lo tendremos en cuenta para mejorar. Esperamos verle pronto de nuevo.\n{FIRMA}")
    return (f"¡Muchas gracias por su valoración y por sus palabras! Nos alegra mucho que lo haya disfrutado. "  # plantilla 1
            f"Será un placer volver a recibirle en Cortijo Vistalegre.\n{FIRMA}")


def estrellas(n: int) -> str:
    return "★" * n + "☆" * (5 - n) + f" {n}/5"


@st.cache_resource
def get_scorer():
    if NO_MODEL:
        return None
    try:
        return hf_scorer()
    except Exception:  # sin modelo: los avisos por estrellas siguen funcionando
        return None


@st.cache_data(show_spinner="Analizando reseñas…")
def load() -> pd.DataFrame:
    if REAL:
        with sqlite3.connect(DB) as con:
            gold = pd.read_sql("SELECT review_id, rating, has_text, text, created_at FROM gold_reviews", con)
    else:
        gold = pd.read_csv(DEMO_CSV)[["review_id", "rating", "has_text", "text", "created_at"]]
    gold["has_text"] = gold["has_text"].astype(int)
    sc = get_scorer()
    pred = build_predictions(gold, sc if sc else (lambda texts: np.full(len(texts), np.nan)))
    df = gold.merge(pred, on="review_id")
    df["text"] = df["text"].where(df["text"].notna(), "")
    return df.sort_values("created_at", ascending=False).reset_index(drop=True)


st.set_page_config(page_title="Reseñas AI", layout="wide")
ss = st.session_state
ss.setdefault("sel", None)
ss.setdefault("atendidas", set())
ss.setdefault("descartadas", set())

df = load()
df["nivel"] = np.where(df.review_id.isin(ss.descartadas), "ninguna", df.alert_level)
scorer = get_scorer()

st.title("Reseñas AI · Cortijo Vistalegre")
st.caption("Datos reales (ordenador del propietario)" if REAL else "Datos de demostración: reseñas inventadas. "
           "Nada se publica sin que usted lo revise.")
if scorer is None:
    st.warning("Lectura del texto no disponible: los avisos principales (por estrellas) siguen funcionando.")

alta, rev, nada = (df[df.nivel == n].to_dict("records") for n in ("alta", "revisar", "ninguna"))
k1, k2, k3 = st.columns(3)
k1.metric("Atender primero", len(alta))
k2.metric("Echar un vistazo", len(rev))
k3.metric("Sin aviso", len(nada))
if ss.sel is None and (alta or rev):
    ss.sel = (alta or rev)[0]["review_id"]

izq, der = st.columns([1, 1.4], gap="large")


def tarjeta(r, nivel):
    sello = "▲ ALTA" if nivel == "alta" else "◇ REVISAR"
    hecho = " · ✓ atendida" if r["review_id"] in ss.atendidas else ""
    with st.container(border=True):
        st.markdown(f"**{estrellas(r['rating'])}** &nbsp; `{sello}`{hecho}")
        st.write(f"«{r['text'][:110]}»" if r["text"] else "Sin texto: se avisa únicamente por la valoración.")
        score = f" · puntuación del texto {r['text_score']:.2f}" if pd.notna(r["text_score"]) else ""
        st.caption(f"{r['created_at']}{score}" + (" · aviso secundario" if nivel == "revisar" else ""))
        if st.button("Abrir", key=f"open_{r['review_id']}"):
            ss.sel = r["review_id"]
            st.rerun()


with izq:
    st.subheader("Atender primero")
    st.caption("Valoración de 1 a 3 estrellas")
    for r in alta:
        tarjeta(r, "alta")
    st.subheader("Echar un vistazo")
    st.caption("4-5 estrellas, pero el texto sugiere una queja")
    for r in rev:
        tarjeta(r, "revisar")
    if not (alta or rev):
        st.info("No hay avisos pendientes.")
    with st.expander(f"{len(nada)} reseñas sin aviso · ver todas"):
        st.caption("Sin aviso no significa que sea positiva: léala antes de copiar.")
        for r in nada:
            st.markdown(f"**{estrellas(r['rating'])}** · {r['created_at']}")
            st.write(f"«{r['text']}»" if r["text"] else "Sin texto.")
            b = borrador(r["text"], r["rating"], "ninguna")
            if b:
                st.code(b, language=None)
    st.subheader("Probar con una reseña nueva")
    with st.form("nueva"):
        txt = st.text_area("Texto de la reseña", placeholder="Esperamos mucho y la carne llegó fría.")
        est = st.radio("Estrellas", [1, 2, 3, 4, 5], index=3, horizontal=True)
        ok = st.form_submit_button("Analizar", type="primary")
    if ok:
        score = float(scorer([txt])[0]) if (scorer and txt.strip()) else float("nan")
        nivel = "alta" if est <= STARS_MAX else ("revisar" if score >= TEXT_THRESHOLD else "ninguna")
        st.markdown(f"**Resultado: {nivel.upper()}** · {estrellas(est)}")
        st.caption(f"Puntuación del texto: {score:.2f} (umbral {TEXT_THRESHOLD})" if score == score
                   else "Puntuación del texto no disponible (sin texto o sin modelo).")
        b = borrador(txt.strip(), est, nivel)
        st.code(b, language=None) if b else st.info("Sin texto: no hay borrador; lo revisa una persona.")

with der:
    r = next((x for x in df.to_dict("records") if x["review_id"] == ss.sel), None)
    if r is None:
        st.info("Seleccione una reseña de la lista.")
    else:
        nivel = r["nivel"]
        st.subheader(f"Reseña de {r['rating']} estrella{'s' if r['rating'] != 1 else ''} · {r['created_at']}")
        st.caption("Estado: " + ("atendida" if r["review_id"] in ss.atendidas else "pendiente de atender"))
        st.markdown(f"> {r['text']}" if r["text"] else "_Sin texto._")
        c1, c2 = st.columns(2)
        c1.markdown(f"**Estrellas:** {estrellas(r['rating'])}  \nEl aviso principal salta con {STARS_MAX} o menos.")
        if pd.notna(r["text_score"]):
            c2.markdown(f"**Lo que lee el texto:** puntuación {r['text_score']:.2f} (umbral {TEXT_THRESHOLD})")
            c2.progress(min(max(float(r["text_score"]), 0.0), 1.0))
        else:
            c2.markdown("**Lo que lee el texto:** no disponible")
        b = borrador(r["text"], r["rating"], nivel)
        if b is None:
            st.info("Sin texto: no hay borrador. Esta reseña la atiende una persona.")
        else:
            st.markdown("**Borrador de respuesta** (editable)")
            if r["text"] and not aspecto(r["text"]) and nivel != "ninguna":
                st.caption("No se pudo identificar el motivo: añádalo si procede.")
            editado = st.text_area("Borrador", value=b, key=f"d_{r['review_id']}", height=170, label_visibility="collapsed")
            st.caption("Versión para copiar")
            st.code(editado, language=None)
        a1, a2, _ = st.columns([1.3, 1.1, 2])
        if r["review_id"] in ss.atendidas:
            if a1.button("Deshacer «atendida»"):
                ss.atendidas.discard(r["review_id"])
                st.rerun()
        elif a1.button("Marcar como atendida", type="primary"):
            ss.atendidas.add(r["review_id"])
            st.rerun()
        if nivel != "ninguna" and a2.button("Descartar aviso"):
            ss.descartadas.add(r["review_id"])
            st.rerun()
        st.caption("Esta pantalla no publica nada en Google: copie la respuesta y péguela en su ficha. "
                   "«Atendida» solo cambia el estado aquí y se puede deshacer.")
        st.info("**Cómo leer los avisos.** «Alta» es el aviso principal (1 a 3 estrellas). «Revisar» es secundario: el "
                "texto sugiere una queja aunque las estrellas sean altas, y se equivoca con frecuencia. La puntuación "
                "sirve para ordenar, no es una probabilidad.")
