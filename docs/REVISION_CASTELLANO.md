# Revisión de castellano de los entregables y sus plantillas (issue #32)

Lista de verificación del DoD de `docs/historia_usuario.md` aplicada el 2026-11-02 a los
entregables de `03_hallazgos/` y `04_informe/`, a `01_plan/plan.md` y a las plantillas que
los generan (`platform/c4a/report.py`, `platform/c4a/htmlmap.py`). No incluye los
entregables firmados de la auditoría móvil (`movil_*`): cambiarlos invalidaría su firma.

| Ítem del DoD | Cómo se revisó | Resultado | Corrección |
|---|---|---|---|
| Tildes (también en mayúsculas) | Búsqueda de palabras frecuentes sin tilde (descripción, artículo, validación, catálogo, canónica, «Más»…) en texto legible, excluyendo identificadores de código y nombres de columna | 6 casos en `03_hallazgos/README.md` | Corregidos en el archivo |
| Signos de apertura ¿ ¡ | Búsqueda de `?` y `!` sin su signo de apertura fuera de código, URL y expresiones regulares | Sin casos en texto legible | — |
| Comillas « » | Búsqueda de comillas rectas en prosa, fuera de bloques de código | Sin casos en prosa; las comillas rectas que quedan están dentro de comandos de reproducción, vectores o JSON, donde son sintaxis | — |
| Coma decimal | Revisión de cifras en texto y tablas legibles | La prioridad combinada se mostraba con punto (p. ej. 10.8) | `report.py` y `htmlmap.py` la muestran con coma (10,8) |

## Excepciones deliberadas (no son errores)

- **CVSS:** puntajes y vectores conservan la notación de FIRST (punto decimal,
  `CVSS:4.0/AV:N/…`). Son identificadores normalizados; el principio «el CVSS conserva
  versión y vector» de la constitución prima sobre la coma decimal.
- **CSV canónico** (`03_hallazgos/matriz_cumplimiento.csv`): números con punto y nombres
  de columna sin tilde (`accion`, `ley_articulo`), fijados por `docs/AUDIT_PROMPT.md`. Es
  formato de máquina.
- **Nombres de ley y artículos** (`Ley 21.719`, `art. 14 quinquies`): el punto de miles
  del número de ley es la forma oficial.
- **Comandos de reproducción** citados en las fichas: se transcriben tal como se
  ejecutan.

## Cómo se repite

Las correcciones de plantilla se reflejan en la siguiente corrida
(`python -m c4a run --config config/audit.example.json` desde `platform/`). Después,
`c4a coherencia comprobar` confirma que los ids y totales siguen cuadrando entre las
fichas, la matriz y los informes.

## Lo que no hace esta revisión

No reemplaza la lectura de una persona: la revisión por un segundo par (#33) se registra
aparte con `c4a coherencia revisar`, con un revisor distinto del autor.
