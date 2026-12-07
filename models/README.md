# Registro de modelos

`registry.json` contiene los metadatos versionados del clasificador usado por el
producto: identificador upstream, revisión inmutable, firma, política y estado
activo. Los pesos se descargan desde Hugging Face a la caché local y no se
versionan en Git.

La versión registrada es un modelo preentrenado que actúa como baseline. Este
proyecto no entrena un candidato propio y, por tanto, no declara aliases
`challenger`/`champion` ni una promoción automática. Una revisión nueva exige
actualizar el registro, ejecutar la evaluación fijada y revisar sus métricas
antes de activarla.
