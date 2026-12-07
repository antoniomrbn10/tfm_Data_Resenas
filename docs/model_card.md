# Model card: clasificador de reseñas

## Identificación

- **Modelo:** `nlptown/bert-base-multilingual-uncased-sentiment`.
- **Tipo:** Transformer multilingüe preentrenado para clasificación de sentimiento
  en cinco niveles de estrellas.
- **Versión:** revisión inmutable `8f6f4e3a8f70be4b65d3a4a8762b6d781cda240d`,
  guardada junto a la firma en [`models/registry.json`](../models/registry.json)
  y usada por el código de inferencia. Véanse los
  [archivos de esa revisión](https://huggingface.co/nlptown/bert-base-multilingual-uncased-sentiment/tree/8f6f4e3a8f70be4b65d3a4a8762b6d781cda240d).
- **Integración:** `src/score_reviews.py`, función `hf_scorer()`.
- **Uso batch:** `scripts/predict_batch.py`, CSV con `review_id`, `rating` y `text`; la salida conserva la entrada y añade `stars_alert`, `text_score`, `text_alert`, `alert_level`, `model_version` y `dataset_version`.

## Uso previsto

Producir una señal secundaria para ordenar reseñas de 4–5 estrellas cuyo texto
podría requerir revisión. Las valoraciones de 1–3 estrellas generan el aviso
principal independientemente del modelo. El resultado es una ayuda a la revisión
humana, no una decisión automática ni una respuesta publicada al cliente.

## Datos y evaluación

La evaluación documentada usa reseñas del Cortijo Vistalegre y etiquetas humanas
basadas en el texto. El conjunto reservado contiene 107 ejemplos evaluables y 11
casos positivos; dos casos dudosos se excluyeron con análisis de sensibilidad.
El protocolo está en `docs/protocolo_evaluacion.md` y los resultados en
`docs/entregas/03_machine_learning.md`.

| Sistema | Críticas detectadas | Falsas alarmas | No detectadas | Precisión | Recall |
|---|---:|---:|---:|---:|---:|
| Estrellas ≤ 2 | 8 | 0 | 3 | 1,00 | 0,73 |
| Estrellas ≤ 3 | 9 | 1 | 2 | 0,90 | 0,82 |
| Modelo sobre texto | 8 | 4 | 3 | 0,67 | 0,73 |
| Combinación | 10 | 5 | 1 | 0,67 | 0,91 |

Los intervalos de confianza se solapan y el número de positivos es pequeño; las
diferencias son orientativas y no concluyentes. El score no está calibrado y no
debe interpretarse como probabilidad real de que una reseña sea crítica.

## Límites, riesgos y supervisión

- El modelo se afinó para reseñas de productos y puntuaciones por estrellas, no
  para decidir si una crítica de restaurante necesita respuesta personal.
- Puede fallar ante ironía, quejas matizadas, errores ortográficos y reseñas que
  mezclan elogios con críticas.
- Un único negocio y un solo etiquetador limitan la generalización.
- El texto libre puede contener datos personales. No se debe enviar reseñas reales
  a servicios externos ni publicar muestras derivadas sin revisión de privacidad.
- Las alertas y borradores se revisan por una persona; la aplicación no publica
  respuestas automáticamente.

## Entorno y reproducibilidad

Las dependencias están declaradas en `pyproject.toml` y `requirements.txt`. El
registro ligero conserva la revisión del modelo, su papel de baseline activo y
su firma. Los informes locales de evaluación guardan el hash del dataset, la
revisión del código y métricas agregadas, sin reseñas ni IDs por fila. La revisión
del modelo queda fijada, aunque no se calcula un checksum local del archivo de
pesos descargado.

La versión de Bronze se verifica localmente con un fingerprint SHA-256 excluido
del repositorio. El pipeline fija esa versión en `dataset_metadata` y el scorer
la copia a cada predicción (`dataset_version`). Este proyecto emplea un modelo
preentrenado y no ajusta sus pesos con las reseñas; por tanto, ese linaje no debe
interpretarse como una versión de entrenamiento. Consulta
[`docs/data_reproducibility.md`](data_reproducibility.md) para el alcance y las
limitaciones del manifiesto.
