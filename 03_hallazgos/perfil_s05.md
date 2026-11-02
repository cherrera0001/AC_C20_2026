# El perfil (S05) — borrador

> Producto de la herramienta C4A. La herramienta propone; el auditor corrige y firma.
> «No consta» en una función quiere decir que no hay material registrado para ella: no es una evaluación del control ni una ausencia de hallazgos.

- **Estado de aprobación**: borrador
- **Huella SHA-256 de `03_hallazgos/perfil_s05.json`**: `3f9928bc412dfc687fdddd6ed0d3ec35f10c6361588775e2f62fda8c83b78260`
- **Firma**: sin firma
- **Cita de origen (S04)**: `03_hallazgos/citas_s04.json` · huella `09b325a0385585fc0641082eca0cffd626fab374a0e739b1d9c25a41f43417a0` · huella de la entrega `dfc753e33929346942b4685415140febaf0315af352eff496d4114b1582ee13d` · **cita no firmada**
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

Ficha: `03_hallazgos/perfil-gobernar.md` · estado borrador

Síntesis (borrador): Borrador: la función Gobernar recoge 0 riesgo(s) citado(s) y 1 vacío(s) con motivo. Lo completa el auditor con su lectura.

No consta: requiere solicitud documental; función que requiere políticas, personas o procesos: una prueba de red no la acredita

Vacíos:

- `N-e67d5a69f4` · Organizacionales (A.5): gestión de incidentes, políticas, proveedores · requiere solicitud documental

Lo que falta (3):

- síntesis del auditor
- no consta: requiere solicitud documental; función que requiere políticas, personas o procesos: una prueba de red no la acredita
- vacío N-e67d5a69f4: requiere solicitud documental

## Identificar — 0 riesgo(s) citado(s)

Ficha: `03_hallazgos/perfil-identificar.md` · estado borrador

Síntesis (borrador): Borrador: la función Identificar recoge 0 riesgo(s) citado(s) y 3 vacío(s) con motivo. Lo completa el auditor con su lectura.

No consta: compuerta cerrada; sin evidencia

Vacíos:

- `N-6fe7ab3a93` · Vulnerabilidades conocidas (CVE) y configuraciones inseguras · compuerta cerrada
- `N-a7de244d2f` · Tecnológicos (A.8): gestión de vulnerabilidades, hardening, criptografía, logging · sin evidencia
- `N-fa2c174a34` · Superficie de red y servicios expuestos (puertos, versiones, banners) · compuerta cerrada

Lo que falta (5):

- síntesis del auditor
- no consta: compuerta cerrada; sin evidencia
- vacío N-6fe7ab3a93: compuerta cerrada
- vacío N-a7de244d2f: sin evidencia
- vacío N-fa2c174a34: compuerta cerrada

## Proteger — 0 riesgo(s) citado(s)

Ficha: `03_hallazgos/perfil-proteger.md` · estado borrador

Síntesis (borrador): Borrador: la función Proteger recoge 0 riesgo(s) citado(s) y 2 vacío(s) con motivo. Lo completa el auditor con su lectura.

No consta: compuerta cerrada

Vacíos:

- `N-196c7c4a76` · Autenticación, credenciales por defecto y débiles · compuerta cerrada
- `N-7ed136fffd` · Cifrado en tránsito (TLS/SSH) y exposición de datos · compuerta cerrada

Lo que falta (4):

- síntesis del auditor
- no consta: compuerta cerrada
- vacío N-196c7c4a76: compuerta cerrada
- vacío N-7ed136fffd: compuerta cerrada

## Detectar — 0 riesgo(s) citado(s)

Ficha: `03_hallazgos/perfil-detectar.md` · estado borrador

Síntesis (borrador): —

No consta: sin riesgos citados ni vacíos con esta función en la entrega de S04

Lo que falta (2):

- síntesis del auditor
- no consta: sin riesgos citados ni vacíos con esta función en la entrega de S04

## Responder — 0 riesgo(s) citado(s)

Ficha: `03_hallazgos/perfil-responder.md` · estado borrador

Síntesis (borrador): —

No consta: sin riesgos citados ni vacíos con esta función en la entrega de S04; función que requiere políticas, personas o procesos: una prueba de red no la acredita

Lo que falta (2):

- síntesis del auditor
- no consta: sin riesgos citados ni vacíos con esta función en la entrega de S04; función que requiere políticas, personas o procesos: una prueba de red no la acredita

## Recuperar — 0 riesgo(s) citado(s)

Ficha: `03_hallazgos/perfil-recuperar.md` · estado borrador

Síntesis (borrador): —

No consta: sin riesgos citados ni vacíos con esta función en la entrega de S04; función que requiere políticas, personas o procesos: una prueba de red no la acredita

Lo que falta (2):

- síntesis del auditor
- no consta: sin riesgos citados ni vacíos con esta función en la entrega de S04; función que requiere políticas, personas o procesos: una prueba de red no la acredita

## Riesgos sin asignar (0)

Ninguno.

## Vacíos sin función derivable (2)

- `N-14dab2a5a2` · (el activo como un todo) · sin evidencia
- `N-aa4ab6a0b6` · Validación controlada de explotabilidad (solo prueba de concepto, no disrupción) · compuerta cerrada

## Citas de S04 que no entran al perfil (0)

Ninguna.

## Historial (1)

| Fecha | Tipo | Autor | Sección | Cita | Anterior | Nuevo | Motivo |
|---|---|---|---|---|---|---|---|
| 2026-10-27T02:12:10Z | propuesta | C4A (propuesta de la herramienta) | — | — | — | — | Propuesta de perfil a partir de la entrega vigente de S04. |

## Avisos

- El perfil se basa en una cita no firmada.

Firmar el perfil no abre la compuerta de autorización ni dictamina cumplimiento.
