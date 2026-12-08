# Versionado, contratos y linaje de datos

## Alcance

El proyecto utiliza un modelo de sentimiento preentrenado; no entrena ni ajusta
pesos propios. El objetivo de esta entrega es identificar las entradas del
pipeline, detectar cambios y comprobar que las capas Bronze, Silver y Gold
respetan su contrato. El versionado por hash identifica el contenido, pero no
lo almacena ni permite recuperarlo.

## Demo pública

La demo se limita a registros ficticios y a resultados agregados permitidos.
`data/sample/manifest.json` identifica los archivos de una lista fija con SHA-256,
tamaño y un ID agregado. Los hashes y tamaños de estos archivos de texto
normalizan finales de línea para que el manifiesto coincida en Windows y Linux;
el fingerprint privado conserva los bytes originales. La lista se declara en `scripts/verify_data.py`; el
verificador falla si falta un archivo, cambia su contenido o aparece una ruta
extra en el manifiesto.

Desde la raíz del proyecto:

```bash
python scripts/verify_data.py
```

La actualización intencionada requiere revisar previamente que los archivos son
públicos y sintéticos:

```bash
python scripts/verify_data.py --write
git diff -- data/sample/manifest.json
```

El ID usa el prefijo `demo-sha256:` para distinguirlo del fingerprint local.
La demo del pipeline (`python src/pipeline.py --demo`) no lee Bronze privado.

## Datos reales locales

La exportación de Google Takeout se mantiene únicamente en `data/bronze/` en el
equipo autorizado. Antes de procesarla, se genera un manifiesto local:

```bash
python scripts/fingerprint_private_data.py
python src/pipeline.py
python src/score_reviews.py
```

`data/bronze_manifest.json` queda excluido por `.gitignore`. Incluye un ID
`private-sha256:`, número y tamaño total de archivos y hashes individuales; no
incluye nombres de archivo ni reseñas. Es sensible porque los hashes pueden
servir para confirmar si se conoce un archivo candidato: no debe publicarse ni
compartirse. No permite restaurar los datos; conserva una copia protegida de la
exportación original por separado.

El pipeline verifica el fingerprint antes de leer Bronze y persiste el ID,
semilla y proporción del hold-out en `dataset_metadata` dentro de
`data/reviews.db`. El scorer vuelve a verificar la huella y exige que el ID de la
base coincida con el actual. Cada fila de `gold_predictions` conserva también
`dataset_version` y `model_version`. Si Bronze cambia, vuelve a generar el
fingerprint y después ejecuta de nuevo el pipeline antes del scorer.

## Contratos de datos

`src/data_contract.py` comprueba:

- Bronze: campos mínimos, rating conocido, fechas válidas y tipos de texto.
- Silver: columnas requeridas, clave `review_id` única, rating de 1 a 5 y fechas
  presentes; no se admite que el perfil del autor aparezca como columna.
- Gold: columnas requeridas, clave única, rating de 1 a 5 y coherencia entre
  `text`, `has_text` y `n_chars`.

Una infracción detiene el procesamiento con `DataContractError`; evita que un
archivo defectuoso llegue silenciosamente a las siguientes capas. Las pruebas
usan registros ficticios y directorios temporales: no leen la exportación real ni
la base local.

## Límites

- SHA-256 comprueba igualdad del contenido; no es una copia de seguridad, un
  control de acceso ni una garantía de anonimización.
- El manifiesto de Bronze es local y no se comparte con el repositorio público.
- El linaje se limita a la versión de datos, la semilla y proporción del
  hold-out, y el identificador de modelo registrado en las predicciones. No hay
  tracking de ejecuciones de entrenamiento porque el proyecto no entrena el
  modelo preentrenado.
- Los cambios de esquema requieren modificar el contrato, las transformaciones
  y sus pruebas de forma coordinada.
