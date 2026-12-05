# Reseñas AI

Aplicación de apoyo para clasificar reseñas de clientes, priorizar las que
requieren atención humana y preparar borradores que una persona revisa antes de
publicar. Caso de partida: Cortijo Vistalegre (Cazalla de la Sierra), con
autorización de sus propietarios.

## Estructura del repositorio

```text
.
├── .gitignore                         # excluye datos reales, entornos, cachés y secretos
├── README.md                          # uso, instalación, privacidad y pruebas
├── pyproject.toml                     # metadatos, dependencias fijadas y comandos CLI
├── requirements.txt                   # conjunto completo de dependencias fijadas
├── uv.lock                            # lockfile transitivo; generarlo con `uv lock` tras instalar uv
├── src/
│   ├── pipeline.py                    # ETL Bronze -> Silver -> Gold y hold-out
│   ├── score_reviews.py               # scoring batch y escritura de gold_predictions
│   └── app.py                         # MVP interactivo con Streamlit
├── tests/
│   ├── test_pipeline.py               # ETL, anonimización y hold-out determinista
│   └── test_scoring.py                # contrato de scoring con scorer sintético
├── notebooks/
│   ├── 02_datos.ipynb                 # exploración de datos
│   └── 03_evaluacion.ipynb            # evaluación comparativa de sistemas
├── docs/
│   ├── model_card.md                  # uso previsto, métricas, riesgos y limitaciones
│   ├── guia_etiquetado.md             # criterio humano para las etiquetas
│   ├── protocolo_evaluacion.md        # protocolo fijado antes de evaluar
│   ├── img/
│   │   └── mockup_pantalla_principal.png
│   ├── mockup/
│   │   └── pantalla_principal.html
│   └── entregas/
│       ├── 01_ideas_producto.md
│       ├── 02_datos_y_preparacion.md
│       ├── 03_machine_learning.md
│       └── 04_diseno_frontal_ux.md
├── resultados/                        # métricas agregadas; sin textos de reseñas
│   ├── holdout_resultados.csv
│   └── resultados_comparacion.csv
└── data/
    ├── plantillas_respuesta.md        # plantillas revisadas con los propietarios
    ├── holdout_labels.csv             # identificador y etiqueta; sin texto
    └── sample/                        # datos sintéticos para demo reproducible
        ├── bronze_demo/
        │   ├── demo_reviews_1.json
        │   └── demo_reviews_2.json
        ├── demo_silver.csv
        ├── demo_gold.csv
        └── holdout_ids.csv             # identificadores hash; sin texto
```

`data/bronze/` y `data/reviews.db` se crean localmente a partir de la exportación
privada y están excluidos por `.gitignore`; no deben subirse al repositorio.
`uv.lock` se genera en la raíz al ejecutar `uv lock` y debe añadirse al control de
versiones para fijar también las dependencias transitivas.

## Qué hace cada componente

| Componente | Entrada | Salida |
|---|---|---|
| `src/pipeline.py` | `data/bronze/*.json` o Bronze sintético con `--demo` | SQLite con `silver_reviews`, `gold_reviews`, `holdout_reviews`; en demo, CSV Silver/Gold |
| `src/score_reviews.py` | `gold_reviews` de `data/reviews.db` | tabla `gold_predictions` en la misma base |
| `src/app.py` | Demo Gold o tablas de SQLite | interfaz Streamlit para revisar avisos y editar borradores |

Las reseñas de 1–3 estrellas se priorizan por estrellas. El modelo de texto añade
una señal secundaria para algunas reseñas de 4–5 estrellas. Ninguna respuesta se
publica automáticamente.

## Requisitos e instalación

Python 3.11 o 3.12. `pyproject.toml` declara metadatos, dependencias directas con
versiones fijadas y los comandos de consola `resenas-pipeline` y `resenas-score`.
Para crear un entorno e instalar todo (incluido el modelo, la app y herramientas
de desarrollo):

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -e ".[dev,ml,app,notebooks]"
uv lock
```

El archivo `uv.lock` aparece tras ejecutar ese último comando. Añádelo al commit
junto con `pyproject.toml` para que el árbol transitivo también quede fijado.

PyTorch y Transformers ocupan varios GB y solo hacen falta para inferencia de
texto. Los tests no descargan el modelo ni requieren los datos privados.

## Ejecutar el proyecto

Desde la raíz del repositorio:

```bash
# Demo con reseñas inventadas incluidas en el repositorio
python src/pipeline.py --demo

# Flujo real (solo en el equipo autorizado): crea antes data/bronze/*.json
python src/pipeline.py
python src/score_reviews.py

# Interfaz de demo
streamlit run src/app.py
```

`python src/score_reviews.py` descarga el modelo
`nlptown/bert-base-multilingual-uncased-sentiment` la primera vez (~670 MB). La
demo de Streamlit puede ejecutarse sin el modelo con
`RESENAS_SIN_MODELO=1 streamlit run src/app.py`. Para usar datos reales localmente,
configura `RESENAS_DATOS=real`; no uses esa opción en una demo pública.

## Tests y calidad

Instala únicamente las dependencias de desarrollo para ejecutar la suite sintética:

```bash
python -m pip install -e ".[dev]"
python -m pytest
python -m pytest --cov=pipeline --cov=score_reviews --cov-report=term-missing
```

Los tests construyen sus entradas ficticias en memoria o en directorios temporales.
Comprueban conversión de datos, deduplicación, anonimización del identificador,
exclusión del perfil del autor de Silver, hold-out determinista y contrato del
scoring con una función sustituta. No abren `data/bronze/` ni `data/reviews.db`.

## Datos y privacidad

Los datos reales son reseñas de clientes. Se elimina el nombre público del autor
al crear Silver y el identificador interno se sustituye por un hash. Sin embargo,
el texto libre todavía puede identificar a alguien: eliminar un nombre o aplicar
hashes a IDs **no anonimiza el texto**. En el repositorio público solo se usan las
reseñas ficticias de `data/sample/bronze_demo/`; no publiques muestras derivadas
de reseñas reales sin una revisión y anonimización específica del texto.

El proyecto no publica en Google ni envía respuestas automáticamente. La API de
Google Business Profile no está disponible para este caso; la exportación de datos
se realiza manualmente con Takeout.

## Evaluación y documentación

La evaluación final se ejecuta en `notebooks/03_evaluacion.ipynb` y sigue el
protocolo de `docs/protocolo_evaluacion.md`. Las métricas, el análisis de errores
y las limitaciones se documentan en `docs/entregas/03_machine_learning.md` y en
la [model card](docs/model_card.md).

- [Entrega 1 · Ideas de producto](docs/entregas/01_ideas_producto.md)
- [Entrega 2 · Datos y preparación](docs/entregas/02_datos_y_preparacion.md)
- [Entrega 3 · Machine Learning](docs/entregas/03_machine_learning.md)
- [Entrega 4 · Diseño frontal y experiencia de usuario](docs/entregas/04_diseno_frontal_ux.md)
