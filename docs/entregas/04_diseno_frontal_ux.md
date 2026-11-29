# Entrega 04 · Diseño del frontal y experiencia de usuario

**Producto:** Reseñas AI, una bandeja que prioriza las reseñas de clientes, avisa de las que requieren atención y prepara borradores de respuesta que una persona revisa.
**Mockup:** [`docs/img/mockup_pantalla_principal.png`](../img/mockup_pantalla_principal.png) · versión en HTML: [`pantalla_principal.html`](../mockup/pantalla_principal.html).
**Datos del mockup:** reseñas **inventadas**. Ningún texto real de clientes aparece en el repositorio.

## 1. Utilidad y valor del producto

- **Usuario:** el propietario o la persona que gestiona las reseñas de un negocio pequeño (en el caso de partida, un restaurante). Tiene poco tiempo y no es técnica.
- **Problema:** responde a mano a cada reseña, con respuestas genéricas o sin responder, y puede pasar por alto las críticas importantes.
- **Qué resuelve la solución:** ordena las reseñas por la atención que necesitan y prepara el texto de la respuesta, para que el tiempo se dedique a las críticas.
- **Funcionalidades esenciales del MVP:**
  1. **Bandeja de dos listas:** *Atender primero* (aviso principal) y *Echar un vistazo* (aviso secundario).
  2. **Panel de la reseña seleccionada:** texto completo, motivo del aviso y borrador de respuesta editable.
  3. **Acciones:** copiar la respuesta, editar el borrador, marcar como atendida y descartar el aviso.
  4. **Probar con una reseña nueva:** se pega un texto y unas estrellas, y el sistema devuelve el nivel de aviso y el borrador (es la base de la demo en vivo).
- **Qué puede decidir el usuario gracias a los resultados:** en qué reseñas dedicar su tiempo y a cuáles responder con un borrador casi listo. La decisión de qué se publica sigue siendo suya.
- **Base en los resultados del modelo:** la entrega 3 mostró que la valoración de 3 estrellas o menos encuentra 9 de las 11 críticas, y que leer el texto encuentra una más a cambio de cuatro avisos de más. Por eso las estrellas son el aviso principal y el texto una lista secundaria.

## 2. Flujo de usuario

```mermaid
flowchart TD
    A[Entra en la bandeja] --> B[Ve el resumen: cuántas reseñas atender,<br/>cuántas ojear y cuántas sin aviso]
    B --> C[Abre la primera de «Atender primero»]
    C --> D[Lee la reseña, el motivo del aviso<br/>y el borrador de respuesta]
    D --> E{¿Qué hace?}
    E -->|Copia el borrador| F[Lo pega en su ficha de Google]
    E -->|Lo edita antes| F
    E -->|No procede| G[Descarta el aviso]
    F --> H[Marca como atendida]
    G --> I[Pasa a la siguiente reseña]
    H --> I
    I --> J[Ojea «Echar un vistazo» y, si quiere,<br/>«ver todas» las reseñas sin aviso]
```

**Recorrido principal (comprobar la bandeja):**
1. **Qué introduce:** nada. Al abrir la herramienta ya ve las reseñas ordenadas.
2. **Qué ve primero:** el número de reseñas que debe atender, ojear y que no tienen aviso.
3. **Qué hace:** selecciona una reseña de *Atender primero*, la lee, comprueba por qué se avisa y revisa el borrador.
4. **Qué recibe:** un texto de respuesta listo para copiar, con el dato tomado de la reseña resaltado.
5. **Qué puede hacer después:** copiarlo, editarlo, marcar como atendida (se puede deshacer) o descartar el aviso.

**Recorrido de la demo (reseña nueva):** pega el texto de una reseña, elige las estrellas y pulsa *Analizar*. Recibe el nivel de aviso (alta, revisar o ninguna), la puntuación del texto y el borrador de respuesta, y puede copiarlo igual que en la bandeja.

**Reseñas sin aviso:** la línea «ver todas» muestra la lista de reseñas sin aviso con su borrador ya preparado, para revisarlas rápido y copiarlas. **No se publican solas**: sin aviso no significa que sea positiva, y el MVP no tiene acceso a la API de Google para publicar. Esta pantalla secundaria no se ha maquetado en esta entrega.

## 3. Diseño del frontal

![Mockup de la pantalla principal](../img/mockup_pantalla_principal.png)

**Estructura de la pantalla principal:**

| Zona | Contenido |
|---|---|
| **Cabecera** | Nombre del negocio, fecha de última actualización y tres contadores: atender primero, echar un vistazo y sin aviso |
| **Banner** | Aviso de que son datos de demostración y de que nada se publica sin revisión |
| **Columna izquierda** | Lista *Atender primero* (valoración de 1 a 3 estrellas, incluidas las reseñas sin texto), lista *Echar un vistazo* (4-5 estrellas con queja sugerida por el texto), enlace «ver todas» y el cuadro *Probar con una reseña nueva* |
| **Panel derecho** | Reseña completa, motivo del aviso (estrellas y puntuación del texto con una barra y el umbral marcado), borrador de respuesta, botones de acción y una nota sobre cómo leer los avisos |

## 4. Experiencia de usuario

### Decisiones de diseño

| Criterio | Cómo se resuelve |
|---|---|
| **Claridad** | Las listas se llaman por lo que el usuario debe hacer («Atender primero», «Echar un vistazo»), no por conceptos del modelo. La puntuación del texto se muestra con una barra y el umbral para que no sea un número suelto |
| **Jerarquía** | Primero el resumen y la lista que importa; el aviso secundario queda debajo y con un trazo más discreto. En el panel, lo primero es la reseña y su motivo, y después el borrador |
| **Consistencia** | Todas las reseñas usan la misma tarjeta (estrellas, etiqueta, extracto, antigüedad). Los dos niveles se distinguen igual en toda la pantalla |
| **Control** | El borrador es editable, se puede descartar un aviso y «marcar como atendida» se puede deshacer. Ninguna acción publica nada en Google |
| **Feedback** | La reseña seleccionada queda resaltada, y tras copiar o marcar, el estado de la tarjeta cambia para que el usuario sepa qué ha ocurrido |
| **Accesibilidad** | Los niveles no dependen del color: «Alta» usa borde sólido y el símbolo ▲, «Revisar» usa borde discontinuo y el símbolo ◇, y ambos llevan la etiqueta escrita. Las estrellas se muestran también como número (1/5) |

### Decisiones concretas y su motivo

- **Dos listas separadas y no una lista con colores.** Mezclar el aviso fiable (9 de 10 acertados en la evaluación) con el poco fiable (1 de 5) haría que el usuario tratase ambos con el mismo peso.
- **Se muestra de dónde sale cada aviso.** La explicación es verificable: la reseña original, las estrellas y la puntuación del texto están en el mismo panel, sin cambiar de pantalla.
- **Un borrador editable, no una respuesta definitiva.** Es una recomendación que deja elegir: el dato tomado de la reseña se resalta para que el usuario lo compruebe antes de usarlo.
- **Una advertencia visible sobre los límites.** Un recuadro recuerda que el aviso secundario se equivoca a menudo, que la puntuación sirve para ordenar y no es una probabilidad, y que una reseña sin aviso no garantiza que sea positiva.
- **Una pantalla, un flujo.** No hay gráficos de evolución ni filtros complejos: el usuario no necesita explorar datos, necesita decidir qué leer primero.

### Gestión de errores y resultados inciertos

| Situación | Qué muestra la interfaz |
|---|---|
| **Reseña sin texto** | Se avisa solo por estrellas, con la nota «Sin texto: se avisa únicamente por la valoración» |
| **Texto muy corto o ambiguo** | La puntuación del texto se presenta como orientativa; el aviso principal depende de las estrellas, que son fiables |
| **El modelo no está disponible o falla** | El aviso principal (estrellas) sigue funcionando, porque no depende del modelo. Se indica «Lectura del texto no disponible» y se mantiene la lista *Atender primero* |
| **Datos desactualizados** | Se muestra la fecha de la última actualización y un botón para actualizar |
| **Dato del borrador que no se pudo extraer** | El campo se deja vacío y resaltado para que la persona lo rellene, en lugar de inventarlo |
| **Error al copiar o marcar** | Se conserva la selección, se explica qué ha fallado y se permite reintentar |

### Validación pendiente

El diseño aún no se ha probado con una persona real. La prueba prevista es la «prueba de cinco segundos» de la sesión 4, con los propietarios del restaurante: enseñarles la pantalla durante cinco segundos y preguntar *¿qué está pasando, qué dato importa y qué haría ahora?*

## 5. Continuidad hacia el MVP final

**Tecnología elegida: Streamlit.** Es una herramienta en Python, que es donde ya están los datos y el modelo. Lee la base de datos, puede llamar al modelo al pulsar *Analizar* y permite una demo en vivo sin montar un servidor aparte. Frente a las alternativas:

| Opción | Por qué no |
|---|---|
| Power BI / Tableau | Están pensados para explorar y filtrar datos; no recogen un texto libre ni ejecutan el modelo al enviarlo |
| HTML + JavaScript | Habría que construir un backend aparte para llamar al modelo de Python |
| React | Implica una API y más trabajo del que cabe en el plazo |

### Qué se implementa para la presentación final (demo en vivo)

| Parte del frontal | MVP |
|---|---|
| Bandeja con las dos listas y los contadores | Sí |
| Panel de la reseña con motivo del aviso y borrador editable | Sí |
| Copiar respuesta (con el bloque de código de Streamlit, que incluye botón de copiar) | Sí |
| Marcar como atendida y descartar aviso (estado durante la sesión) | Sí |
| *Probar con una reseña nueva* (llama al modelo) | Sí |
| Lista «ver todas» de reseñas sin aviso | Sí, en versión básica |
| Relleno del dato del borrador mediante reglas sencillas (espera, servicio, precio, comida, limpieza); si no hay coincidencia, lo rellena la persona | Sí |

### Mejoras futuras

- **Publicar en Google** desde la herramienta. Necesita la API de Business Profile, cuyo acceso no fue aprobado.
- **Guardar los estados** (atendida, descartada) en la base de datos entre sesiones.
- **Varios negocios** y filtros por fecha o por puntuación.
- **Aprender de las correcciones** del usuario (por ejemplo, cuando mueve una reseña a *Atender primero*).
- **Extraer el aspecto criticado con un modelo de lenguaje**, en lugar de reglas.
- **Actualización automática** de las reseñas.

### Cómo conecta la interfaz con los datos y el modelo

| Elemento de la pantalla | Origen |
|---|---|
| Listas y contadores | `gold_predictions.alert_level` (`alta`, `revisar`, `ninguna`) |
| Estrellas y fecha | `gold_reviews.rating`, `gold_reviews.created_at` |
| Texto de la reseña | `gold_reviews.text` |
| Puntuación del texto y umbral | `gold_predictions.text_score` y el umbral 0,5 de [`src/score_reviews.py`](../../src/score_reviews.py) |
| Borrador de respuesta | Plantillas de [`data/plantillas_respuesta.md`](../../data/plantillas_respuesta.md) |
| *Probar con una reseña nueva* | La misma función de puntuación de `src/score_reviews.py`, aplicada al texto introducido |

**Datos de la demo:** se usan las reseñas inventadas del repositorio (`data/sample/bronze_demo/`, procesadas con `python src/pipeline.py --demo`), de modo que la demo funciona sin datos reales. Con los datos reales, en el ordenador del propietario, la misma aplicación leería `data/reviews.db`.

**Orden de trabajo hasta el 9 de diciembre:**
1. Pantalla con las dos listas y el panel, leyendo los datos de demostración.
2. Cuadro *Probar con una reseña nueva* conectado al modelo.
3. Borrador, relleno del dato y acciones.
4. Prueba con los propietarios, ajustes y ensayo de la demo en el ordenador con el que se presentará.
