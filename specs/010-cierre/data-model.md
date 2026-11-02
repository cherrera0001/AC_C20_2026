# Data Model: S10 — El cierre

## Archivos

| Archivo | Rol | Entra a git |
|---|---|---|
| `04_informe/cierre_s10.json` | Contenido canónico y determinista; su huella es la que se firma | Sí |
| `04_informe/cierre_s10.firma.json` | Firma: firmante, fecha, justificación, huella, conteos | Sí |
| `04_informe/cierre_s10.recorrido.json` | Registro del recorrido del tercero, fuera de la firma | Sí |
| `04_informe/informe-cierre.md` | Informe final legible con la tabla de recorrido como anexo (FR-012) | Sí |

## JSON canónico (`contracts/cierre_s10.schema.json`)

| Clave | Contenido |
|---|---|
| `producto`, `version_esquema`, `cliente` | `S10 — El cierre`, `1`, cliente del borrador |
| `origen` | `{archivo: 04_informe/borrador_s09.json, sha256, entrega_sha256, firmado: true, firma_sha256, estado}` |
| `cadena` | S01–S08 del borrador + `S09 {archivo, sha256, estado}` |
| `secciones[]` | Las del borrador firmado: `{nombre, titulo, origen, origenes, contenido, no_consta, aporte, estado_aprobacion, correcciones}` |
| `tabla[]` | Entradas de recorrido (abajo) |
| `conclusiones[]` | `{id: K-…, texto, autor, fecha, motivo, nota}` — texto del auditor |
| `conteos` | `entradas`, `verifican`, `no_verifican`, `ilegibles`, `pendientes`, `declarados`, `corregidos` |
| `registro_tercero` | En blanco: `{campos, archivo: 04_informe/cierre_s10.recorrido.json, nota}` |
| `estado_aprobacion`, `historial`, `avisos` | Como S03–S09 |

### `tabla[]`

| Campo | Regla |
|---|---|
| `id` | `T-` + 10 hex, `short_id("T", enlace)` |
| `enlace` | Id del enlace del borrador (`V-…`) |
| `afirmacion`, `seccion` | Corregibles por el auditor (`campo` `afirmacion` o `seccion`) |
| `tipo`, `ficha`, `origen` | Del enlace: `entrega`, `ficha` o `evidencia` |
| `huella_esperada`, `huella_origen` | Las que firmó el borrador |
| `sin_copia` | Referencia sin copia |
| `estado` | `verifica`, `no-verifica`, `ilegible`, `pendiente`, `declarado` |
| `causa` | Referencia exacta de lo que no verifica (se conserva al declarar) |
| `corregido` | `true` si el auditor lo dio por corregido tras restaurar los bytes |
| `motivo`, `correcciones[]` | Decisión del auditor e historial de la entrada |

## Registro del recorrido (`cierre_s10.recorrido.json`)

`{producto, archivo_cierre, nota, registros: [{tercero, fecha, cierre_sha256, recorridos,
verificados, no_verificados[], pendientes, entendido, observaciones, discrepancias[],
conteos_herramienta, nota}]}`. Se añade, nunca se reemplaza. `pendientes = recorridos −
verificados − no_verificados`; `discrepancias` = entradas que el tercero no verificó y la
herramienta da por `verifica`.

## Historial

`propuesta`, `correccion` (`entrada` + `campo`, o `seccion`), `resolucion` (`modo`
`declarar`/`corregir`), `conclusion`, `revision`, `firma_anulada`. Todos con autor, fecha, motivo.

## Firma

`{archivo, sha256, firmante, fecha, motivo, entradas_al_firmar, conteos_al_firmar,
conclusiones_al_firmar, nota}`; nota: no publica, no entrega y no abre la compuerta.

## Verificación

`verificar(raiz)` → `sha256_actual`, `sha256_firmado`, `huella_ok`, `entrega_ok`,
`borrador_firmado`, `enlaces_abiertos[]`, `enlaces_rotos[]` (estaban `verifica` y ya no),
`anexo_rotos[]`, `recorridos_registrados`, `recorridos_sobre_otra_version`, `estado`,
`estado_informado`, `integro`, `codigo` (0, 3 o 4).

## Códigos (`CierreError`)

| Código | Uso |
|---|---|
| 1 | Regla: sin motivo/autor, filtro, contradicción, entrada o sección inexistente, nada que resolver, firmar desde «borrador» o con enlaces abiertos, registrar sin firma o con conteos imposibles |
| 2 | Falta el borrador de S09, el producto o un argumento |
| 3 | Huella del producto o enlace sin resolver (`verificar`) |
| 4 | El borrador de origen cambió: `abrir` firmado, acciones del auditor, `verificar` |
| 5 | El borrador de S09 no está firmado |
