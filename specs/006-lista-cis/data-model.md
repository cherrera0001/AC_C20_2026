# Data Model: S06 — La lista

## Archivos

| Archivo | Rol | Entra a git |
|---|---|---|
| `03_hallazgos/lista_s06.json` | Contenido canónico y determinista; su huella es la que se firma | Sí |
| `03_hallazgos/lista_s06.firma.json` | Firma: firmante, fecha, justificación, huella y conteos | Sí |
| `03_hallazgos/lista_s06.md` | Vista legible | Sí |
| `03_hallazgos/lista-<id>.md` | Una ficha por fila (FR-012) | Sí |

## JSON canónico (`contracts/lista_s06.schema.json`)

`{producto, version_esquema, origen, catalogo, filas, vacios, candidatos_alcance, estado_aprobacion,
historial, avisos}`.

- `origen`: `{archivo: 03_hallazgos/perfil_s05.json, sha256, entrega_sha256, firmado, estado}`.
- `catalogo`: `{archivo, marco: "CIS Controls", version: v8.1 | v8, fuente, controles}`.

### `filas[]`

| Campo | Tipo | Regla |
|---|---|---|
| `id` | string | `L-` + 10 hex; catálogo: `id_fila(numero, titulo)`; alta: `id_fila(control, identificador)` |
| `control` | string | «Control N: título» (catálogo) o el texto del auditor |
| `identificador` | string | Número del catálogo o el del auditor |
| `marco`, `version` | string | `CIS Controls`, `v8.1` (o `v8` declarada) |
| `fuente` | string | Catálogo y su fuente oficial, o la fuente declarada por el auditor |
| `por` | string | `herramienta` o `auditor` (alta manual) |
| `justificacion` | string | Propuesta explicada o texto del auditor |
| `anclajes` | objeto[] | `{tipo: hecho \| riesgo, id, funcion, cita, riesgo, dominio, texto}`; vacío solo en altas manuales |
| `estado_aplicabilidad` | string | `propuesto` · `seleccionado` · `descartado` |
| `estado_confirmacion` | string | `confirmado` · `pendiente-confirmar` · `pendiente-documental` |
| `nota_documental` | string \| null | Nota de solicitud documental cuando corresponde |
| `evidencias` | objeto[] | Evidencias de los hechos ancla `{id, tipo, ubicacion_original, copia, sha256_original, sha256_guardado}` |
| `estado_aprobacion` | string | `borrador` o `revisado` |
| `marcas` | string[] | `ancla no vigente` persistida en filas conservadas; `evidencia alterada` se calcula en `verificar` |
| `correcciones` | objeto[] | `{autor, fecha, campo (justificacion \| aplicabilidad \| alta), anterior, nuevo, motivo}` |

### Otros bloques

- `vacios[]`: `{id, funcion (o null), dominio, motivo}` del perfil; no anclan.
- `candidatos_alcance[]`: `{identificador, control, vacios [ids], documental}`; fuera de la selección.
- `historial[]`: `propuesta`, `actualizacion` (herramienta: `fila`, `campo`, `anterior`, `nuevo`),
  `correccion`, `alta` (`fila_nueva`), `descarte`, `recuperacion`, `revision`, `firma_anulada`.

## Firma

`{archivo, sha256, firmante, fecha, motivo, filas_al_firmar, seleccionados_al_firmar, pendientes_al_firmar,
nota}`.

## Verificación

`{sha256_actual, sha256_firmado, huella_ok, entrega_ok, filas_alteradas, evidencias_alteradas,
anclas_no_vigentes, marcas_por_fila, estado, estado_informado, integro, codigo}`.

## Entrega a S07

`{producto, firmado, estado, origen, catalogo, controles, contados}`; `controles` = filas no descartadas,
sin evidencia alterada y con anclas vigentes, con `id, control, identificador, marco, version, justificacion,
anclajes, estado_confirmacion, estado_aplicabilidad, evidencias, fuente, nota_documental, por`;
`contados {seleccionados, pendientes, pendiente_documental, pendiente_confirmar, fuera_de_la_entrega}`.
Claves previas conservadas (`controles`, `contados.seleccionados`, `contados.pendientes`).
