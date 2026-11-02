# Data Model: S07 — El encargo

## Archivos

| Archivo | Rol | Entra a git |
|---|---|---|
| `01_plan/encargo_s07.json` | Contenido canónico y determinista | Sí |
| `01_plan/encargo_s07.integridad.json` | Huellas SHA-256 de los bytes guardados (JSON, vista y fichas), autor y fecha. **No es una firma** | Sí |
| `01_plan/encargo_s07.md` | Vista legible del encargo completo | Sí |
| `01_plan/encargo-<id>.md` | Una ficha legible por paso (FR-011) | Sí |

Nada se escribe fuera de `01_plan/`. Serialización con `alcance.serializar`. No existe
`encargo_s07.firma.json`: el encargo no se firma (spec, clarificaciones).

## JSON canónico

```json
{
  "producto": "S07 — El encargo",
  "version_esquema": "1",
  "cadena": {"S01": {"archivo": "scope/alcance_s01.json", "sha256": "…", "estado": "borrador", "firmado": false}, "…": {}},
  "pasos": [ ... ],
  "resumen": { ... },
  "contados": {"pasos": 0, "repetibles": 0, "condicionados": 0, "no_repetibles": 0,
               "condiciones": 0, "condiciones_heredadas": 0},
  "estado_aprobacion": "borrador",
  "historial": [ ... ],
  "avisos": [ ... ],
  "nota": "Este encargo no abre ni transporta la autorización: …"
}
```

### `cadena`

Una entrada por sprint S01–S06: `archivo` (JSON del sprint), `sha256` (huella de sus bytes), `estado`
(`estado_efectivo` del sprint: `borrador`, `revisado`, `firmado` o `desconocido`) y `firmado` (booleano).

### `pasos[]`

| Campo | Tipo | Regla |
|---|---|---|
| `id` | string | `E-` + 10 hex; `short_id("E", sprint, slug)`; estable ante correcciones |
| `sprint` | string | `S01`…`S06` o `MAN` (paso a mano del auditor) |
| `descripcion` | string | Trabajo a repetir; nombra el dominio y el tipo de evidencia, nunca un procedimiento |
| `entrada` | string | Insumo del paso (entrega o tipo de evidencia) |
| `salida_esperada` | string | Producto esperado del paso |
| `huella_origen` | string | SHA-256 de la entrega de la que deriva el paso |
| `dominio` | objeto \| null | `{fila, valor}` del alcance en los pasos S02; `null` en los demás |
| `tipo_evidencia` | string \| null | `documental` o `técnica, solo con la compuerta vigente` en los pasos S02 |
| `repetibilidad` | string | `inmediata`, `condicionada` (tiene condiciones) o `no repetible` (excluido por el auditor o con origen retirado) |
| `condicion` | string \| null | Textos de las condiciones unidos con « · » (compatibilidad con S08–S10) |
| `condiciones` | objeto[] | `{id, origen, vacio, motivo, texto}`; `origen` ∈ {`S03`, `S02`, `S01`, `auditor`}; `vacio` es el id del vacío heredado (o `null`) |
| `marcas` | string[] | `origen retirado` (persistida); `origen alterado` (solo en la entrega, calculada al verificar) |
| `estado_aprobacion` | string | `borrador` o `revisado` |
| `correcciones` | objeto[] | `{autor, fecha, campo, anterior, nuevo, motivo}` |

### `resumen`

`activo`, `dominios`, `hechos`, `vacios` (vacíos heredados de S03), `vacios_causas` (motivos ordenados),
`vacios_por_causa` (`{motivo: n}`), `riesgos`, `citas`, `funciones_con_material`,
`controles_seleccionados`, `controles_pendientes`, `condiciones`, `condiciones_heredadas`,
`dominios_condicionados`.

### `historial[]`

| Tipo | Campos propios |
|---|---|
| `propuesta` | — (autor: la herramienta) |
| `correccion` | `paso`, `campo` (`descripcion`, `entrada`, `salida_esperada`), `anterior`, `nuevo` |
| `alta` | `paso_nuevo` (paso completo) |
| `condicion` | `paso`, `condicion` (texto) |
| `exclusion`, `inclusion` | `paso`, `anterior`, `nuevo` (repetibilidad) |
| `revision` | — |
| `actualizacion_origen` | `anterior`, `nuevo` (`{sprint: sha256}`), `retirados` (pasos), `condiciones_resueltas` (`{paso, id, motivo, texto}`) |

Todos llevan `tipo`, `autor`, `fecha` y `motivo` (obligatorio y filtrado salvo en `propuesta`).

## Integridad (no es firma)

```json
{
  "archivo": "encargo_s07.json",
  "sha256": "<huella de los bytes del JSON>",
  "archivos": {"01_plan/encargo_s07.md": "<huella>", "01_plan/encargo-E-….md": "<huella>"},
  "autor": "<autor del último evento>",
  "fecha": "<fecha del último evento>",
  "nota": "El encargo describe trabajo para repetir, sin firmar: no es una evaluación hecha ni un dictamen."
}
```

## Estados

`borrador → revisado`. No existe `firmado`. Cualquier evento del auditor deja el encargo «revisado».

## Verificación

`verificar(raiz)` devuelve `sha256_actual`, `sha256_integridad`, `integridad_ok`, `archivos_alterados[]`,
`cadena_ok`, `sprints_alterados[]`, `pasos_alterados[]` (ids con «origen alterado»: el sprint de origen
cambió, o una entrada del registro con evidencia alterada cae en el dominio del paso), `estado`
(`integro`, `sin integridad`, `integridad rota`, `origen alterado`, `json ilegible`), `integro`, `codigo`
(0, 3 o 4), `autor` y `fecha`.

## Entrega a S08 (`entregar`)

`{producto, integro, estado, cadena, pasos, resumen, contados, nota}` (forma previa, sin cambios) más
`condiciones` (`{paso, sprint, dominio, id, origen, vacio, motivo, texto}`), `exclusiones`
(`{paso, motivo, autor, fecha}`), `pasos_alterados` y `codigo_verificacion`. En la entrega, cada paso lleva
`marcas` con «origen alterado» cuando corresponde y `contados` agrega `origen_alterado`; los pasos con
origen alterado no cuentan como repetibles.

## Códigos de error (`EncargoError`)

| Código | Uso |
|---|---|
| 1 | Regla: sin motivo o autor, texto con forma prohibida, campo no corregible, paso inexistente o duplicado, exclusión o inclusión sin efecto |
| 2 | Falta una entrega de la cadena S01–S06 o el encargo |
| 3 | La integridad no corresponde a los bytes guardados (`verificar`) |
| 4 | La cadena de origen cambió: `abrir` sin decisión del auditor o acción del auditor |
