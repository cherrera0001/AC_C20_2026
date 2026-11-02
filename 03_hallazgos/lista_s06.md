# La lista (S06) — firmado

> Producto de la herramienta C4A. La herramienta propone; el auditor corrige y firma.
> La aplicabilidad de un control se propone como sugerencia explicada anclada en el inventario: no es prueba de incumplimiento ni de cobertura.

- **Estado de aprobación**: firmado
- **Huella SHA-256 de `03_hallazgos/lista_s06.json`**: `131e2d4c5bed27bd5a597908dc497f71a52fb95fa4320fe9107e9e8f17eb9457`
- **Firma**: Cristóbal Herrera, 2026-11-02T22:09:14Z (verificada contra los bytes guardados). Justificación: Revisado sin evidencia aportada; todo queda no consta
- **Perfil de origen (S05)**: `03_hallazgos/perfil_s05.json` · huella `5a7a909ce283136b97ccc6240a53f1c8095c479ec7776fe82b7e6941481a97ff` · huella de la entrega `79565e660729a3ddec439953bddc2c4abad6f1931f6495b5ffc844ebd709ae22` · perfil firmado
- **Catálogo**: CIS Controls v8.1 · 18 controles · fuente: CIS Controls v8.1 (Center for Internet Security), fuente oficial del CIS: https://www.cisecurity.org/controls/cis-controls-list (`platform/c4a/knowledge/controls_cis.json`)
- **Resumen**: 0 seleccionados · 0 «pendiente» (confirmar o documental) · 0 descartados · 12 candidatos desde el alcance · 8 vacíos del perfil.

## Pendientes (0)

Ninguno.

## Controles seleccionados (0)

Ninguno.

## Descartados (0)

Ninguno.

## Vacíos del perfil (8)

Los vacíos del perfil no anclan aplicabilidad: se declaran como trabajo pendiente, no como resultado favorable.

- `N-14dab2a5a2` · sin función derivable · (el activo como un todo) · sin evidencia
- `N-196c7c4a76` · Proteger · Autenticación, credenciales por defecto y débiles · compuerta cerrada
- `N-6fe7ab3a93` · Identificar · Vulnerabilidades conocidas (CVE) y configuraciones inseguras · compuerta cerrada
- `N-7ed136fffd` · Proteger · Cifrado en tránsito (TLS/SSH) y exposición de datos · compuerta cerrada
- `N-a7de244d2f` · Identificar · Tecnológicos (A.8): gestión de vulnerabilidades, hardening, criptografía, logging · sin evidencia
- `N-aa4ab6a0b6` · sin función derivable · Validación controlada de explotabilidad (solo prueba de concepto, no disrupción) · compuerta cerrada
- `N-e67d5a69f4` · Gobernar · Organizacionales (A.5): gestión de incidentes, políticas, proveedores · requiere solicitud documental
- `N-fa2c174a34` · Identificar · Superficie de red y servicios expuestos (puertos, versiones, banners) · compuerta cerrada

## Candidatos desde el alcance (12)

Controles que solo sugiere el alcance (vacíos sin hecho): no entran a la selección; el auditor puede añadirlos a mano con justificación y fuente.

- Control 1: Inventario y control de activos · vacíos: N-14dab2a5a2, N-7ed136fffd, N-fa2c174a34
- Control 2: Inventario y control de software · vacíos: N-fa2c174a34
- Control 3: Protección de datos · vacíos: N-7ed136fffd, N-a7de244d2f
- Control 4: Configuración segura de activos y software · vacíos: N-7ed136fffd, N-fa2c174a34
- Control 5: Gestión de cuentas · vacíos: N-196c7c4a76
- Control 6: Gestión de accesos · vacíos: N-196c7c4a76
- Control 7: Gestión continua de vulnerabilidades · vacíos: N-6fe7ab3a93, N-a7de244d2f
- Control 12: Gestión de infraestructura de red · vacíos: N-fa2c174a34
- Control 13: Monitoreo y defensa de red · vacíos: N-fa2c174a34
- Control 14: Concienciación y capacitación · vacíos: N-e67d5a69f4 · requiere solicitud documental
- Control 15: Gestión de proveedores de servicios · vacíos: N-e67d5a69f4 · requiere solicitud documental
- Control 17: Gestión de respuesta a incidentes · vacíos: N-e67d5a69f4 · requiere solicitud documental

## Historial (2)

| Fecha | Tipo | Autor | Fila | Anterior | Nuevo | Motivo |
|---|---|---|---|---|---|---|
| 2026-10-27T02:12:11Z | propuesta | C4A (propuesta de la herramienta) | — | — | — | Propuesta de controles CIS aplicables a partir del inventario y el perfil. |
| 2026-11-02T22:09:13Z | revision | Cristóbal Herrera | — | — | — | Revisado sin evidencia aportada; todo queda no consta |

## Avisos

- Sin hechos ancla en el perfil: la herramienta no propone controles. Los candidatos desde el alcance quedan declarados y el auditor puede añadirlos a mano con fuente.

Firmar la lista no abre la compuerta de autorización ni dictamina cumplimiento.
