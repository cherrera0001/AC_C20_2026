# El perfil (S05) — firmado

> Producto de la herramienta C4A. La herramienta propone; el auditor corrige y firma.
> «No consta» en una función quiere decir que no hay material registrado para ella: no es una evaluación del control ni una ausencia de hallazgos.

- **Estado de aprobación**: firmado
- **Huella SHA-256 de `03_hallazgos/perfil_s05.json`**: `5a7a909ce283136b97ccc6240a53f1c8095c479ec7776fe82b7e6941481a97ff`
- **Firma**: Cristóbal Herrera, 2026-11-02T22:09:07Z (verificada contra los bytes guardados). Justificación: Revisado sin evidencia aportada; todo queda no consta
- **Cita de origen (S04)**: `03_hallazgos/citas_s04.json` · huella `3ed60f8888885aa52c530696d9cad68d7f8fd4092327399b76907fd071c2504e` · huella de la entrega `7571bb78f8f784330c326fa152b13b2f6071aa54644be16063998807124e46e1` · cita firmada
- **Resumen**: 6 funciones · 0 con material · 6 «no consta» · 0 riesgos sin asignar · 2 vacíos sin función derivable · 0 citas que no entran.

## Funciones «no consta» (6)

| Función | Motivo |
|---|---|
| Gobernar | requiere solicitud documental; función que requiere políticas, personas o procesos: una prueba de red no la acredita |
| Identificar | compuerta cerrada; sin evidencia |
| Proteger | compuerta cerrada |
| Detectar | sin riesgos citados ni vacíos con esta función en la entrega de S04 |
| Responder | sin riesgos citados ni vacíos con esta función en la entrega de S04; función que requiere políticas, personas o procesos: una prueba de red no la acredita |
| Recuperar | sin riesgos citados ni vacíos con esta función en la entrega de S04; función que requiere políticas, personas o procesos: una prueba de red no la acredita |

## Gobernar — 0 riesgo(s) citado(s)

Ficha: `03_hallazgos/perfil-gobernar.md` · estado revisado

Síntesis (auditor): Revisado sin evidencia aportada; todo queda no consta

No consta: requiere solicitud documental; función que requiere políticas, personas o procesos: una prueba de red no la acredita

Vacíos:

- `N-e67d5a69f4` · Organizacionales (A.5): gestión de incidentes, políticas, proveedores · requiere solicitud documental

Lo que falta (2):

- no consta: requiere solicitud documental; función que requiere políticas, personas o procesos: una prueba de red no la acredita
- vacío N-e67d5a69f4: requiere solicitud documental

## Identificar — 0 riesgo(s) citado(s)

Ficha: `03_hallazgos/perfil-identificar.md` · estado revisado

Síntesis (auditor): Revisado sin evidencia aportada; todo queda no consta

No consta: compuerta cerrada; sin evidencia

Vacíos:

- `N-6fe7ab3a93` · Vulnerabilidades conocidas (CVE) y configuraciones inseguras · compuerta cerrada
- `N-a7de244d2f` · Tecnológicos (A.8): gestión de vulnerabilidades, hardening, criptografía, logging · sin evidencia
- `N-fa2c174a34` · Superficie de red y servicios expuestos (puertos, versiones, banners) · compuerta cerrada

Lo que falta (4):

- no consta: compuerta cerrada; sin evidencia
- vacío N-6fe7ab3a93: compuerta cerrada
- vacío N-a7de244d2f: sin evidencia
- vacío N-fa2c174a34: compuerta cerrada

## Proteger — 0 riesgo(s) citado(s)

Ficha: `03_hallazgos/perfil-proteger.md` · estado revisado

Síntesis (auditor): Revisado sin evidencia aportada; todo queda no consta

No consta: compuerta cerrada

Vacíos:

- `N-196c7c4a76` · Autenticación, credenciales por defecto y débiles · compuerta cerrada
- `N-7ed136fffd` · Cifrado en tránsito (TLS/SSH) y exposición de datos · compuerta cerrada

Lo que falta (3):

- no consta: compuerta cerrada
- vacío N-196c7c4a76: compuerta cerrada
- vacío N-7ed136fffd: compuerta cerrada

## Detectar — 0 riesgo(s) citado(s)

Ficha: `03_hallazgos/perfil-detectar.md` · estado revisado

Síntesis (auditor): Revisado sin evidencia aportada; todo queda no consta

No consta: sin riesgos citados ni vacíos con esta función en la entrega de S04

Lo que falta (1):

- no consta: sin riesgos citados ni vacíos con esta función en la entrega de S04

## Responder — 0 riesgo(s) citado(s)

Ficha: `03_hallazgos/perfil-responder.md` · estado revisado

Síntesis (auditor): Revisado sin evidencia aportada; todo queda no consta

No consta: sin riesgos citados ni vacíos con esta función en la entrega de S04; función que requiere políticas, personas o procesos: una prueba de red no la acredita

Lo que falta (1):

- no consta: sin riesgos citados ni vacíos con esta función en la entrega de S04; función que requiere políticas, personas o procesos: una prueba de red no la acredita

## Recuperar — 0 riesgo(s) citado(s)

Ficha: `03_hallazgos/perfil-recuperar.md` · estado revisado

Síntesis (auditor): Revisado sin evidencia aportada; todo queda no consta

No consta: sin riesgos citados ni vacíos con esta función en la entrega de S04; función que requiere políticas, personas o procesos: una prueba de red no la acredita

Lo que falta (1):

- no consta: sin riesgos citados ni vacíos con esta función en la entrega de S04; función que requiere políticas, personas o procesos: una prueba de red no la acredita

## Riesgos sin asignar (0)

Ninguno.

## Vacíos sin función derivable (2)

- `N-14dab2a5a2` · (el activo como un todo) · sin evidencia
- `N-aa4ab6a0b6` · Validación controlada de explotabilidad (solo prueba de concepto, no disrupción) · compuerta cerrada

## Citas de S04 que no entran al perfil (0)

Ninguna.

## Historial (8)

| Fecha | Tipo | Autor | Sección | Cita | Anterior | Nuevo | Motivo |
|---|---|---|---|---|---|---|---|
| 2026-10-27T02:12:10Z | propuesta | C4A (propuesta de la herramienta) | — | — | — | — | Propuesta de perfil a partir de la entrega vigente de S04. |
| 2026-11-02T22:09:03Z | correccion | Cristóbal Herrera | Gobernar | — | Borrador: la función Gobernar recoge 0 riesgo(s) citado(s) y 1 vacío(s) con motivo. Lo completa el auditor con su lectura. | Revisado sin evidencia aportada; todo queda no consta | Síntesis del auditor |
| 2026-11-02T22:09:03Z | correccion | Cristóbal Herrera | Identificar | — | Borrador: la función Identificar recoge 0 riesgo(s) citado(s) y 3 vacío(s) con motivo. Lo completa el auditor con su lectura. | Revisado sin evidencia aportada; todo queda no consta | Síntesis del auditor |
| 2026-11-02T22:09:04Z | correccion | Cristóbal Herrera | Proteger | — | Borrador: la función Proteger recoge 0 riesgo(s) citado(s) y 2 vacío(s) con motivo. Lo completa el auditor con su lectura. | Revisado sin evidencia aportada; todo queda no consta | Síntesis del auditor |
| 2026-11-02T22:09:04Z | correccion | Cristóbal Herrera | Detectar | — | — | Revisado sin evidencia aportada; todo queda no consta | Síntesis del auditor |
| 2026-11-02T22:09:05Z | correccion | Cristóbal Herrera | Responder | — | — | Revisado sin evidencia aportada; todo queda no consta | Síntesis del auditor |
| 2026-11-02T22:09:06Z | correccion | Cristóbal Herrera | Recuperar | — | — | Revisado sin evidencia aportada; todo queda no consta | Síntesis del auditor |
| 2026-11-02T22:09:06Z | revision | Cristóbal Herrera | — | — | — | — | Revisado sin evidencia aportada; todo queda no consta |

Firmar el perfil no abre la compuerta de autorización ni dictamina cumplimiento.
