# Data Model: S05 — El perfil

## Archivos

| Archivo | Rol | Entra a git |
|---|---|---|
| `03_hallazgos/perfil_s05.json` | Contenido canónico y determinista; su huella SHA-256 es la que se firma | Sí |
| `03_hallazgos/perfil_s05.firma.json` | Firma: firmante, fecha, justificación, huella y conteos | Sí |
| `03_hallazgos/perfil_s05.md` | Vista legible del producto completo | Sí |
| `03_hallazgos/perfil-<funcion>.md` | Una ficha legible por función (FR-012): `gobernar`, `identificar`, `proteger`, `detectar`, `responder`, `recuperar` | Sí |

Serialización con `alcance.serializar` (claves ordenadas, sangría 2, UTF-8, salto final).

## JSON canónico (`contracts/perfil_s05.schema.json`)

```json
{
  "producto": "S05 — El perfil",
  "version_esquema": "1",
  "origen": {"archivo": "03_hallazgos/citas_s04.json", "sha256": "…", "entrega_sha256": "…",
             "firmado": false, "estado": "sin firma"},
  "secciones": [ … seis … ],
  "sin_asignar": [ … ],
  "vacios_comunes": [ … ],
  "citas_excluidas": [ … ],
  "estado_aprobacion": "borrador",
  "historial": [ … ],
  "avisos": [ … ]
}
```

### `secciones[]` (exactamente seis, en el orden de la constitución)

| Campo | Tipo | Regla |
|---|---|---|
| `id` | string | `short_id("P", funcion)` |
| `funcion` | string | Gobernar · Identificar · Proteger · Detectar · Responder · Recuperar |
| `sintesis` | string | Borrador de la herramienta (vacío si no hay material) o texto del auditor |
| `sintesis_por` | string | `herramienta` o `auditor` |
| `riesgos` | objeto[] | `{cita, riesgo {id, condicion}, marco, control, identificador {estado, fuente}, dominio, hecho {id, resultado}, evidencias [ids], asignacion {por, fundamento}}` |
| `vacios` | objeto[] | Vacíos heredados de S04 con función derivable: `{id, activo, dominio, motivo, resultado, marcas}` |
| `no_consta` | string \| null | Motivo cuando la función no tiene riesgos citados; `null` si tiene |
| `falta` | string[] | Síntesis del auditor pendiente, «no consta: …», marco o identificador por confirmar, cada vacío con su motivo, evidencias sin copia por verificar |
| `evidencias` | objeto[] | `{id, tipo, ubicacion_original, copia, sha256_original, sha256_guardado}` de los riesgos de la sección |
| `estado_aprobacion` | string | `borrador`; `revisado` si tiene correcciones o reasignaciones |
| `marcas` | string[] | Persistido vacío; `evidencia alterada` y `riesgo no vigente` se calculan en `verificar` y se muestran en vista, fichas y entrega |
| `correcciones` | objeto[] | `{autor, fecha, campo (sintesis \| asignacion), cita, anterior, nuevo, motivo}` en el orden del historial |

### Otros bloques

- `sin_asignar[]`: citas vigentes sin función, con `asignacion {por, fundamento}` (herramienta sin
  coincidencia o decisión del auditor).
- `vacios_comunes[]`: vacíos sin función derivable, con su motivo original.
- `citas_excluidas[]`: `{cita, riesgo, marcas}` de las citas de S04 que no entran (descartado, evidencia
  alterada, riesgo no vigente).
- `historial[]`: `propuesta`, `correccion` (`seccion`, `campo`, `anterior`, `nuevo`), `reasignacion` y
  `funcion_adicional` (`cita`, `funcion`, `anterior`, `nuevo`), `revision`, `firma_anulada`; todos con
  `autor`, `fecha` y `motivo`.

## Firma (`perfil_s05.firma.json`)

`{archivo, sha256, firmante, fecha, motivo, secciones_al_firmar, con_material_al_firmar,
no_consta_al_firmar, sin_asignar_al_firmar, nota}`; `nota`: «Firmar el perfil no abre la compuerta de
autorización ni dictamina cumplimiento.»

## Verificación (`verificar`)

`{sha256_actual, sha256_firmado, huella_ok, entrega_ok, riesgos_alterados, evidencias_alteradas,
secciones_alteradas, riesgos_no_vigentes, secciones_no_vigentes, marcas_por_seccion, estado,
estado_informado, integro, codigo}`. `estado_informado` = «firmado con evidencia alterada / riesgo no
vigente / cita de origen cambiada» cuando hay firma válida y algo cayó. `codigo`: 0, 3 o 4.

## Entrega a S06 (`entregar`)

`{producto, firmado, estado, origen, secciones, sin_asignar, vacios_comunes, contados}`; cada sección
`{id, funcion, sintesis, sintesis_por, riesgos, vacios, no_consta, falta, evidencias, estado_aprobacion,
marcas}` con solo los riesgos vigentes (no en `riesgos_no_vigentes` ni en `riesgos_alterados`);
`contados {con_material, no_consta, sin_asignar, vacios}`. Campos previos conservados; los nuevos se
agregaron sin renombrar.

## Transiciones

`abrir` → borrador · `corregir`/`asignar`/`revisar` → revisado (anulan firma) · `firmar` (desde revisado,
seis síntesis del auditor, origen sin cambios) → firmado (derivado de firma válida).
