# Data Model: S09 — El borrador

## Archivos

| Archivo | Rol | Entra a git |
|---|---|---|
| `04_informe/borrador_s09.json` | Contenido canónico y determinista; su huella SHA-256 es la que se firma | Sí |
| `04_informe/borrador_s09.firma.json` | Firma: firmante, fecha, justificación, huella y conteos | Sí |
| `04_informe/borrador-informe-cierre.md` | Informe legible con el mismo contenido del JSON (FR-012) | Sí |

Nada escribe fuera de `04_informe/` ni sobre sus archivos previos (FR-011). Serialización con
`alcance.serializar`; fin de línea LF fijado en `.gitattributes`.

## JSON canónico (`contracts/borrador_s09.schema.json`)

```json
{
  "producto": "S09 — El borrador", "version_esquema": "1", "cliente": "Comercial Andes Sur SpA",
  "origen": {"archivo": "04_informe/frases_s08.json", "sha256": "…", "entrega_sha256": "…",
             "firmado": false, "estado": "sin firma"},
  "cadena": {"S01": {"archivo": "scope/alcance_s01.json", "sha256": "…", "estado": "borrador"}, "…": {},
             "S08": {"archivo": "04_informe/frases_s08.json", "sha256": "…", "estado": "…"}},
  "secciones": [ … ], "enlaces": [ … ], "conteos": { … },
  "estado_aprobacion": "borrador", "historial": [ … ], "avisos": [ … ]
}
```

### `secciones[]`

| Campo | Regla |
|---|---|
| `id` | `B-` + 10 hex, `short_id("B", nombre)` |
| `nombre` | `encabezado`, `resumen`, `desarrollo`, `acciones`, `vacios`, `anexo` o `aporte-<slug>` |
| `titulo` | Título legible |
| `origen` | Texto: sprints de los que deriva (`aporte del auditor` en un aporte) |
| `origenes[]` | `{archivo, sha256}` de cada entrega que la sostiene (vacío en un aporte) |
| `contenido` | Texto; nunca vacío |
| `no_consta[]` | `{parte, motivo}`: partes sin material, con su motivo |
| `aporte` | `true` si la añadió el auditor |
| `estado_aprobacion` | `borrador` o `revisado` |
| `marcas[]` | `contradice el origen` si una corrección guardada ya no cuadra con su origen actual |
| `correcciones[]` | `{autor, fecha, anterior, nuevo, motivo}` |

Orden: las seis secciones de FR-003, con los aportes antes del anexo.

### `enlaces[]` (anexo de trazabilidad)

| Campo | Regla |
|---|---|
| `id` | `V-` + 10 hex, `short_id("V", seccion, tipo, ficha)` |
| `seccion`, `afirmacion` | Sección y afirmación del borrador que el enlace sostiene |
| `tipo` | `entrega` (JSON de S01–S08), `ficha` (vista o ficha `.md`) o `evidencia` (copia guardada) |
| `ficha` | Ruta relativa a la raíz |
| `huella_ficha` | SHA-256 de la ficha al abrir; en una evidencia, `sha256_guardado` (o `sha256_original` sin copia) |
| `origen`, `huella_origen` | Entrega JSON de la que deriva y su huella |
| `sin_copia` | `true` si la evidencia es referencia sin copia (se declara y remite al original) |
| `nota` | Nota fija (`referencia sin copia: remite al original`, ficha inexistente al abrir) |

### `conteos`

`riesgos`, `vacios`, `controles`, `pendientes` (de S08), `secciones`, `secciones_con_material`,
`secciones_no_consta`, `partes_no_consta`, `enlaces`, `evidencias`, `referencias_sin_copia`.

### `historial[]`

`propuesta` (abrir), `correccion` (`seccion`, `anterior`, `nuevo`), `aporte` (`seccion`, `titulo`,
`nuevo`), `revision`, `firma_anulada`. Todos con `autor`, `fecha` y `motivo`. Nada se borra.

## Firma

`{archivo, sha256, firmante, fecha, motivo, secciones_al_firmar, enlaces_al_firmar,
partes_no_consta_al_firmar, nota}`; nota fija: «Firmar el borrador no abre la compuerta de
autorización.» Cualquier escritura posterior la anula (`firma_anulada`).

## Estados

`borrador → revisado → firmado`. «revisado» tras cualquier corrección, aporte o revisión;
«firmado» solo con una firma cuya huella corresponde a los bytes guardados.

## Verificación

`verificar(raiz)` → `sha256_actual`, `sha256_firmado`, `huella_ok`, `entrega_ok`,
`cadena_alteradas[]` (sprints), `secciones_alteradas[]` («origen alterado»), `enlaces_rotos[]`
(`{id, seccion, ficha, huella_esperada, causa}`), `anexo_rotos[]` (rutas), `estado`,
`estado_informado`, `integro`, `codigo` (0, 3 o 4).

## Entrega a S10 (`entregar`)

`{producto, firmado, estado, huella, cliente, origen, cadena, secciones, enlaces, conteos,
inconsistencias[], anexo_rotos[]}`. Un JSON de un esquema anterior se rechaza con código 4.

## Códigos (`BorradorError`)

| Código | Uso |
|---|---|
| 1 | Regla: sin motivo/autor, texto filtrado, contradicción, responsable o fecha inventados, sección inexistente, firmar desde «borrador» o con secciones incompletas/inconsistentes |
| 2 | Falta la entrega de S08 (o S08 no la entrega), el producto o un argumento |
| 3 | Huella del producto o de un enlace que no corresponde (`verificar`) |
| 4 | Cambió S08 o una entrega intermedia: `abrir` firmado, acciones del auditor, `verificar`, `entregar` de esquema anterior |
