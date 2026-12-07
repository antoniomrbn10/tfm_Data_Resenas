# Model card: clasificador de reseñas

## Identificación

- **Modelo:** `nlptown/bert-base-multilingual-uncased-sentiment`.
- **Tipo:** Transformer multilingüe preentrenado para clasificación de sentimiento
  en cinco niveles de estrellas.
- **Versión:** identificada actualmente por el nombre del repositorio de Hugging
  Face. El código aún no fija un revision/commit concreto; fijarlo es una mejora
  pendiente para que una descarga futura reproduzca exactamente los pesos.
- **Integración:** `src/score_reviews.py`, función `hf_scorer()`.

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

Las dependencias están declaradas en `pyproject.toml` y `requirements.txt`. La
versión/revisión exacta del modelo de Hugging Face y un hash del artefacto no se
persisten aún en cada ejecución. El seguimiento del modelo y de los datos por
ejecución queda como mejora MLOps posterior.

La versión de Bronze se verifica localmente con un fingerprint SHA-256 excluido
del repositorio. El pipeline fija esa versión en `dataset_metadata` y el scorer
la copia a cada predicción (`dataset_version`). Este proyecto emplea un modelo
preentrenado y no ajusta sus pesos con las reseñas; por tanto, ese linaje no debe
interpretarse como una versión de entrenamiento. Consulta
[`docs/data_reproducibility.md`](data_reproducibility.md) para el alcance y las
limitaciones del manifiesto.
