# Data Model: S08 — Las dos frases

## Archivos

| Archivo | Rol | Entra a git |
|---|---|---|
| `04_informe/frases_s08.json` | Contenido canónico; su huella es la que se firma | Sí |
| `04_informe/frases_s08.firma.json` | Firma: firmante, fecha, justificación, huella y conteos al firmar | Sí |
| `04_informe/frases_s08.md` | Vista legible | Sí |
| `04_informe/frase-gerencia.md`, `frase-tecnica.md` | Una ficha por frase (FR-012) | Sí |

Nada se escribe fuera de `04_informe/`; los productos previos de esa carpeta no se tocan.

## JSON canónico

```json
{
  "producto": "S08 — Las dos frases",
  "version_esquema": "1",
  "origen": {"archivo": "01_plan/encargo_s07.json", "sha256": "…", "entrega_sha256": "…",
             "firmado": false, "integro": true, "estado": "borrador",
             "cadena": {"S01": {"firmado": false, "estado": "borrador"}, "…": {}}},
  "frases": {"gerencia": {"texto": "…", "estado_aprobacion": "borrador", "correcciones": []},
             "tecnica":  {"texto": "…", "estado_aprobacion": "borrador", "correcciones": []}},
  "conteos": {"riesgos": 0, "vacios": 0, "controles": 0, "pendientes": 0,
              "causas": {"<motivo>": 0}, "dominios": 0},
  "estado_aprobacion": "borrador",
  "historial": [],
  "avisos": []
}
```

- `origen.firmado` es siempre `false`: el encargo no se firma (S07). `integro` es el resultado de
  `encargo.verificar`. `cadena` declara el estado de firma de cada entrega del encargo (FR-002).
- `conteos.dominios`: dominios distintos con vacíos heredados (condiciones de origen S03).
- `correcciones[]`: `{autor, fecha, anterior, nuevo, motivo}`.
- `historial[]`: `propuesta`, `correccion` (con `frase`, `anterior`, `nuevo`), `revision`,
  `firma_anulada`; todos con `tipo`, `autor`, `fecha`, `motivo`.

## Firma

`{archivo, sha256, firmante, fecha, motivo, conteos_al_firmar, nota}` con la nota «Firmar las frases no
abre la compuerta de autorización.»

## Estados

`borrador → revisado → firmado`. `firmado` se deriva de una firma cuya huella coincide con los bytes
guardados. Cualquier corrección o revisión posterior la anula (`firma_anulada`).

## Verificación

`verificar(raiz)` devuelve `sha256_actual`, `sha256_firmado`, `huella_ok`, `entrega_ok`,
`inconsistencias[]` (texto con la frase y la dimensión: `riesgos`, `vacios`, `causas`, `dominios`,
`controles`, `pendientes`, identificadores o resultado favorable), `pasos_origen_alterado[]`, `marcas`
(`{gerencia: [...], tecnica: [...]}` con «origen alterado»), `estado`, `estado_informado`, `integro` y
`codigo` (0; 3 huella o inconsistencia; 4 origen cambiado o alterado).

## Entrega a S09

`{producto, firmado, estado, origen, gerencia, tecnica, conteos, inconsistencias, integro, marcas,
pasos_origen_alterado}`. Con inconsistencias abiertas: `FrasesError` código 3.

## Códigos de error (`FrasesError`)

| Código | Uso |
|---|---|
| 1 | Regla: sin motivo/autor/firmante, texto prohibido o favorable, frase no válida, corrección que rompe la consistencia, firmar desde «borrador» o con inconsistencias |
| 2 | Falta el encargo de S07 o el producto |
| 3 | `entregar` con inconsistencias abiertas; `verificar` con huella o consistencia rotas |
| 4 | El encargo cambió: `abrir` firmado o acción del auditor |
