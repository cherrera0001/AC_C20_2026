# El encargo (S07) — revisado

> Producto de la herramienta C4A. Trabajo escrito para que una herramienta lo repita.
> El encargo describe trabajo para repetir, sin firmar: no es una evaluación hecha ni un dictamen.
> Este encargo no abre ni transporta la autorización: la corrida que repite verifica scope/autorizacion.md firmada y con ventana vigente antes de cualquier paso técnico.

- **Estado**: revisado (sin firma de aprobación, por diseño de la guía S07)
- **Huella SHA-256 de `01_plan/encargo_s07.json`**: `66f07cdf0ed12810432cf9eef1b67b57d72199f07fc7d3f83d7e66d2feab7240`
- **Autoría de la última escritura**: Cristóbal Herrera, 2026-11-02T22:09:14Z
- **Integridad**: registrada en `01_plan/encargo_s07.integridad.json` (JSON, esta vista y cada ficha); se comprueba con «encargo verificar».

## Resumen

- 13 pasos: 5 repetibles de inmediato · 8 condicionados · 0 no repetibles.
- 8 condiciones de la repetición, 8 heredadas de los vacíos de S03 (8 vacíos en la entrega).

## Cadena de origen (S01–S06)

| Sprint | Archivo | SHA-256 | Estado | Firmado |
|---|---|---|---|---|
| S01 | `scope/alcance_s01.json` | `485e6eb75b551ab286315b2b1f73588a0421f43d29d546baf5cf7c484ee26574` | firmado | sí |
| S02 | `02_evidencia/registro_s02.json` | `1fd0ab36a0b7b22b57fbdf03d85dcde82b60fd038b08c9090d9a4e320b5e9b6d` | firmado | sí |
| S03 | `03_hallazgos/enunciados_s03.json` | `6c7c15c15911749306a9bb7b0bf07bea8ab989ce66acda9f083808053fd6c7c4` | firmado | sí |
| S04 | `03_hallazgos/citas_s04.json` | `3ed60f8888885aa52c530696d9cad68d7f8fd4092327399b76907fd071c2504e` | firmado | sí |
| S05 | `03_hallazgos/perfil_s05.json` | `5a7a909ce283136b97ccc6240a53f1c8095c479ec7776fe82b7e6941481a97ff` | firmado | sí |
| S06 | `03_hallazgos/lista_s06.json` | `131e2d4c5bed27bd5a597908dc497f71a52fb95fa4320fe9107e9e8f17eb9457` | firmado | sí |

## Pasos (13)

| Id | Sprint | Dominio | Tipo de evidencia | Repetibilidad | Descripción |
|---|---|---|---|---|---|
| `E-156d138e1e` | S01 | — | — | inmediata | Fijar el alcance del ejercicio: activo «Metasploitable2», 0 dominios dentro y 7 pendientes |
| `E-3601ef79e8` | S02 | Superficie de red y servicios expuestos (puertos, versiones, banners) | técnica, solo con la compuerta vigente | condicionada | Verificar el dominio «Superficie de red y servicios expuestos (puertos, versiones, banners |
| `E-3adad4e8ef` | S02 | Organizacionales (A.5): gestión de incidentes, políticas, proveedores | documental | condicionada | Verificar el dominio «Organizacionales (A.5): gestión de incidentes, políticas, proveedore |
| `E-5f0f370a56` | S02 | Cifrado en tránsito (TLS/SSH) y exposición de datos | técnica, solo con la compuerta vigente | condicionada | Verificar el dominio «Cifrado en tránsito (TLS/SSH) y exposición de datos» con evidencia t |
| `E-72e88053a9` | S02 | (el activo como un todo) | técnica, solo con la compuerta vigente | condicionada | Verificar el dominio «(el activo como un todo)» con evidencia técnica, solo con la compuer |
| `E-769783a840` | S02 | Autenticación, credenciales por defecto y débiles | técnica, solo con la compuerta vigente | condicionada | Verificar el dominio «Autenticación, credenciales por defecto y débiles» con evidencia téc |
| `E-a46e8ca5f5` | S02 | Vulnerabilidades conocidas (CVE) y configuraciones inseguras | técnica, solo con la compuerta vigente | condicionada | Verificar el dominio «Vulnerabilidades conocidas (CVE) y configuraciones inseguras» con ev |
| `E-abdd19494a` | S02 | Tecnológicos (A.8): gestión de vulnerabilidades, hardening, criptografía, logging | técnica, solo con la compuerta vigente | condicionada | Verificar el dominio «Tecnológicos (A.8): gestión de vulnerabilidades, hardening, criptogr |
| `E-d1baeeb536` | S02 | Validación controlada de explotabilidad (solo prueba de concepto, no disrupción) | técnica, solo con la compuerta vigente | condicionada | Verificar el dominio «Validación controlada de explotabilidad (solo prueba de concepto, no |
| `E-dc14dfddbc` | S03 | — | — | inmediata | Enunciar el riesgo de cada hecho vigente (0 hechos hoy); los 8 vacíos quedan como condició |
| `E-7b286b492d` | S04 | — | — | inmediata | Citar cada riesgo en un marco con nombre y versión (0 riesgos hoy); los identificadores qu |
| `E-ad94c6997c` | S05 | — | — | inmediata | Perfilar el activo con las seis funciones del NIST CSF 2.0 (Gobernar, Identificar, Protege |
| `E-8b50345b66` | S06 | — | — | inmediata | Listar los CIS Controls que aplican partiendo por el inventario (0 seleccionados hoy, 0 pe |

## Condiciones de la repetición (8)

> Una condición es trabajo pendiente para la corrida que repite: no es una verificación hecha.

| Paso | Origen | Motivo | Condición |
|---|---|---|---|
| `E-3601ef79e8` | S03 | compuerta cerrada | Verificar este dominio cuando la autorización esté firmada y vigente en la corrida que repite; confirmar antes el dominio en el alcance (motivo heredado: compuerta cerrada). |
| `E-3adad4e8ef` | S03 | requiere solicitud documental | Solicitar la evidencia documental del dominio, con origen declarado; no se acredita con una prueba técnica; confirmar antes el dominio en el alcance (motivo heredado: requiere solicitud documental). |
| `E-5f0f370a56` | S03 | compuerta cerrada | Verificar este dominio cuando la autorización esté firmada y vigente en la corrida que repite; confirmar antes el dominio en el alcance (motivo heredado: compuerta cerrada). |
| `E-72e88053a9` | S03 | sin evidencia | Verificar cuando conste evidencia admisible para este dominio (motivo heredado: sin evidencia). |
| `E-769783a840` | S03 | compuerta cerrada | Verificar este dominio cuando la autorización esté firmada y vigente en la corrida que repite; confirmar antes el dominio en el alcance (motivo heredado: compuerta cerrada). |
| `E-a46e8ca5f5` | S03 | compuerta cerrada | Verificar este dominio cuando la autorización esté firmada y vigente en la corrida que repite; confirmar antes el dominio en el alcance (motivo heredado: compuerta cerrada). |
| `E-abdd19494a` | S03 | sin evidencia | Verificar cuando conste evidencia admisible para este dominio; confirmar antes el dominio en el alcance (motivo heredado: sin evidencia). |
| `E-d1baeeb536` | S03 | compuerta cerrada | Verificar este dominio cuando la autorización esté firmada y vigente en la corrida que repite; confirmar antes el dominio en el alcance (motivo heredado: compuerta cerrada). |

## Pasos no repetibles (0)

Ninguno.

## Historial (2)

| Fecha | Tipo | Autor | Paso | Nuevo | Motivo |
|---|---|---|---|---|---|
| 2026-11-02T21:18:09Z | propuesta | C4A (propuesta de la herramienta) | — | — | Propuesta del encargo a partir de la cadena vigente S01–S06. |
| 2026-11-02T22:09:14Z | actualizacion_origen | Cristóbal Herrera | — | cadena: S01, S02, S03, S04, S05, S06; 0 retirados; 0 condiciones resueltas | Revisado sin evidencia aportada; todo queda no consta |

Este encargo no abre ni transporta la autorización: la corrida que repite verifica scope/autorizacion.md firmada y con ventana vigente antes de cualquier paso técnico.
