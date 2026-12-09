# Reseñas AI

Agente que clasifica las reseñas de clientes de un negocio, avisa de las que requieren atención humana y prepara borradores de respuesta que una persona revisa antes de publicar. Caso de partida: el restaurante Cortijo Vistalegre (Cazalla de la Sierra), con autorización de los propietarios.

## Estructura del repositorio

```text
.
├── .gitignore                         # excluye datos reales, entornos, cachés y secretos
├── .dockerignore                      # excluye datos privados y archivos no necesarios
├── .github/workflows/quality-gate.yml # CI con lint, tests y escaneos
├── Dockerfile                         # imagen multi-stage, usuario no root y health check
├── docker-compose.yml                 # servicio de demo en Streamlit
├── README.md                          # uso, instalación, privacidad y pruebas
├── pyproject.toml                     # metadatos, dependencias fijadas y comandos CLI
├── requirements.txt                   # conjunto completo de dependencias fijadas
├── uv.lock                            # lockfile transitivo; generarlo con `uv lock` tras instalar uv
├── src/
│   ├── pipeline.py                    # ETL Bronze -> Silver -> Gold y hold-out
│   ├── score_reviews.py               # scoring batch y escritura de gold_predictions
│   ├── data_contract.py               # esquema, rangos e integridad de las capas
│   ├── data_version.py                # SHA-256 de muestras públicas y Bronze privado
│   ├── model_registry.py              # carga y valida la versión activa del modelo
│   ├── evaluation_tracking.py          # compara sistemas y archiva métricas agregadas
│   ├── predict_batch.py                 # contrato y predicción batch desde CSV
│   └── app.py                         # MVP interactivo con Streamlit
├── scripts/
│   ├── verify_data.py                 # verifica/actualiza manifiesto público sintético
│   ├── fingerprint_private_data.py    # crea fingerprint local no versionado
│   ├── track_evaluation.py             # registra una ejecución de evaluación
│   └── predict_batch.py                # CLI de inferencia batch
├── models/
│   ├── registry.json                   # baseline, revisión y firma del modelo
│   └── README.md                       # política del registro de modelos
├── tests/
│   ├── test_pipeline.py               # ETL, anonimización y hold-out determinista
│   ├── test_scoring.py                # scoring con scorer sintético y linaje de datos
│   ├── test_data_contract.py          # campos, rangos, esquema y coherencia
│   └── test_data_version.py           # hashes e integridad sin datos reales
├── notebooks/
│   ├── 02_datos.ipynb                 # exploración de datos
│   └── 03_evaluacion.ipynb            # evaluación comparativa de sistemas
├── docs/
│   ├── model_card.md                  # uso previsto, métricas, riesgos y limitaciones
│   ├── data_reproducibility.md        # versiones, linaje y privacidad de datasets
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
        ├── holdout_ids.csv             # identificadores hash; sin texto
        ├── inference_example.csv        # ejemplo sintético para inferencia
        └── manifest.json               # hashes de la demo pública permitida
```

`data/bronze/` y `data/reviews.db` se crean localmente a partir de la exportación
privada y están excluidos por `.gitignore`; no deben subirse al repositorio.
El fingerprint privado queda en `data/bronze_manifest.json`, también excluido.
`uv.lock` se genera en la raíz al ejecutar `uv lock` y debe añadirse al control de
versiones para fijar también las dependencias transitivas.

## Versionado, validación y linaje de datos

El proyecto no entrena pesos propios: usa un clasificador preentrenado de Hugging
Face. Por ello no se afirma que exista un entrenamiento interno ligado a un
dataset. Sí se registra qué dataset de entrada alimenta el pipeline y cada
predicción.

La demo pública se identifica en `data/sample/manifest.json`. Contiene hashes
SHA-256 de una lista explícita de archivos sintéticos y agregados públicos. Para
verificar que siguen íntegros, ejecuta desde la raíz:

```bash
python scripts/verify_data.py
```

Si cambias intencionadamente esos archivos públicos (y confirmas que son
sintéticos o no contienen texto privado), puedes recalcular el manifiesto con
`python scripts/verify_data.py --write` y revisar el diff antes del commit.

Para los datos reales, genera **solo en tu ordenador autorizado** un fingerprint
local:

```bash
python scripts/fingerprint_private_data.py
```

Guarda y protege la exportación original de Takeout. El manifiesto local
`data/bronze_manifest.json` contiene el número y tamaño de archivos y sus hashes,
pero no sus nombres ni reseñas; `.gitignore` lo excluye. No es una copia de
seguridad y no permite reconstruir los datos: sirve para detectar cambios y fijar
la versión empleada. Si actualizas Bronze, vuelve a generarlo antes de ejecutar
el pipeline. El pipeline compara el fingerprint y guarda su ID junto a la semilla
y proporción del hold-out en `dataset_metadata`; `gold_predictions` registra el
mismo `dataset_version`.

`src/data_contract.py` valida los campos mínimos de Bronze, las valoraciones de
1 a 5, fechas válidas, claves únicas, rangos y coherencia de las capas Silver y
Gold. Las pruebas ejercitan esos contratos con registros ficticios. El detalle
está en [reproducibilidad de datos](docs/data_reproducibility.md).

## Qué hace cada componente

| Componente | Entrada | Salida |
|---|---|---|
| `src/pipeline.py` | `data/bronze/*.json` o Bronze sintético con `--demo` | SQLite con Silver, Gold, hold-out y `dataset_metadata`; en demo, CSV Silver/Gold |
| `src/score_reviews.py` | `gold_reviews` y versión de Bronze verificada | tabla `gold_predictions` con `model_version` y `dataset_version` |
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

# Flujo real (solo en el equipo autorizado): primero exporta los datos a data/bronze/
python scripts/fingerprint_private_data.py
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
contratos de campos, fechas y rangos, exclusión del perfil del autor de Silver,
hold-out determinista, integridad de manifests y contrato del scoring con una
función sustituta. No abren `data/bronze/` ni `data/reviews.db`.

## Registro del modelo y seguimiento de evaluación

`models/registry.json` registra el baseline preentrenado, su revisión inmutable,
la firma del clasificador y el contrato que consume el producto. El código carga
el modelo desde esa revisión fija. No se entrena ni se ajusta un modelo propio:
el conjunto etiquetado es demasiado pequeño para justificarlo.

Después de generar `gold_predictions`, puedes registrar una comparación con las
reglas de estrellas, el clasificador de texto y su combinación:

```bash
python scripts/track_evaluation.py
```

El informe guarda la versión del dataset, la revisión del código y métricas
agregadas (precisión, recall, F1 y matriz de confusión). No incluye reseñas ni
identificadores por fila. Se escribe en `data/evaluation_runs/`, excluido de Git
porque puede contener el hash de una versión de datos privada. El histórico local
se conserva para comparar ejecuciones; revisa y anonimiza cualquier evidencia
antes de publicarla.

## Inferencia batch consumible

El comando `scripts/predict_batch.py` acepta CSV con `review_id`, `rating` y
`text`, valida IDs y valoraciones y rechaza el lote con un error claro si el
contrato no se cumple. Conserva las columnas de entrada y agrega las alertas,
la versión exacta del modelo y el SHA-256 del CSV de entrada:

```bash
python scripts/predict_batch.py data/sample/inference_example.csv results/predicciones_demo.csv
```

El ejemplo contiene solo reseñas inventadas. La inferencia carga una vez el
modelo fijado en `models/registry.json` para procesar el lote completo. Los CSV
de salida están excluidos por `.gitignore`; no publiques entradas ni predicciones
que contengan reseñas reales.

## CI y quality gate

`.github/workflows/quality-gate.yml` se ejecuta en cada push, pull request y
también puede lanzarse manualmente desde GitHub Actions. Instala el extra `dev`,
ejecuta Ruff y pytest con cobertura mínima del 60 %, valida el manifiesto
sintético y hace un smoke check del contrato batch con un scorer sustituto para
no descargar los pesos del modelo durante CI. También construye la imagen Docker.
Además ejecuta `pip-audit` como
informe no bloqueante y bloquea si `detect-secrets` encuentra posibles secretos.

No se ejecuta entrenamiento en CI: el proyecto no ajusta un modelo propio. El
flujo de trabajo es subir cambios en una rama y revisar el resultado de Actions;
al abrir un pull request, el gate vuelve a ejecutarse. GitHub solo impedirá
integrar cambios con el gate rojo si el repositorio activa protección de rama y
exige el status check `quality`.

## Docker

La imagen ejecuta la interfaz Streamlit con el dataset sintético de demostración,
como usuario no root y con el health check `/_stcore/health`. El `.dockerignore`
excluye explícitamente Bronze, la base SQLite y el fingerprint privado. El
contenedor no incluye ni monta datos reales y desactiva el modelo de texto para
que el arranque no descargue pesos.

```bash
docker compose up --build -d
docker compose ps
curl http://localhost:8501/_stcore/health
```

Abre `http://localhost:8501` para ver la app de demo. Para detenerla:

```bash
docker compose down
```

El workflow de CI construye la imagen en cada push y pull request. Para impedir
la integración de un cambio cuya imagen no construye, exige también el status
check `quality` en la protección de rama de GitHub.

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
