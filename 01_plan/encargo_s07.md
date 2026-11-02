# El encargo (S07) — borrador

> Producto de la herramienta C4A. Trabajo escrito para que una herramienta lo repita.
> El encargo describe trabajo para repetir, sin firmar: no es una evaluación hecha ni un dictamen.
> Este encargo no abre ni transporta la autorización: la corrida que repite verifica scope/autorizacion.md firmada y con ventana vigente antes de cualquier paso técnico.

- **Estado**: borrador (sin firma de aprobación, por diseño de la guía S07)
- **Huella SHA-256 de `01_plan/encargo_s07.json`**: `21f6fb4dcdba9429459ffafc1c45d62a59e8a721eb0a63974042008feda3caaf`
- **Autoría de la última escritura**: C4A (propuesta de la herramienta), 2026-11-02T21:18:09Z
- **Integridad**: registrada en `01_plan/encargo_s07.integridad.json` (JSON, esta vista y cada ficha); se comprueba con «encargo verificar».

## Resumen

- 13 pasos: 5 repetibles de inmediato · 8 condicionados · 0 no repetibles.
- 8 condiciones de la repetición, 8 heredadas de los vacíos de S03 (8 vacíos en la entrega).

## Cadena de origen (S01–S06)

| Sprint | Archivo | SHA-256 | Estado | Firmado |
|---|---|---|---|---|
| S01 | `scope/alcance_s01.json` | `0cb39a0a26ef03cf63c3b4c058be32c73b8fde695b5e69a55f2558757b60757d` | borrador | no |
| S02 | `02_evidencia/registro_s02.json` | `e2152c749e92d6c80efb2743271cdb5f241403cee0bbf4e949c14dc92319ac15` | borrador | no |
| S03 | `03_hallazgos/enunciados_s03.json` | `d2b7aff468351a606d6f64082493b57e75d47592c3180093e758e16852e7ad5d` | borrador | no |
| S04 | `03_hallazgos/citas_s04.json` | `09b325a0385585fc0641082eca0cffd626fab374a0e739b1d9c25a41f43417a0` | borrador | no |
| S05 | `03_hallazgos/perfil_s05.json` | `3f9928bc412dfc687fdddd6ed0d3ec35f10c6361588775e2f62fda8c83b78260` | borrador | no |
| S06 | `03_hallazgos/lista_s06.json` | `77a77ff8b7fd0e66df4bdeef8b00390c3c6277338798b63085f62f5e33c8f274` | borrador | no |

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

## Historial (1)

| Fecha | Tipo | Autor | Paso | Nuevo | Motivo |
|---|---|---|---|---|---|
| 2026-11-02T21:18:09Z | propuesta | C4A (propuesta de la herramienta) | — | — | Propuesta del encargo a partir de la cadena vigente S01–S06. |

## Avisos

- La entrega S01 no está firmada (borrador): el encargo deriva de un producto que el auditor aún no aprueba.
- La entrega S02 no está firmada (borrador): el encargo deriva de un producto que el auditor aún no aprueba.
- La entrega S03 no está firmada (borrador): el encargo deriva de un producto que el auditor aún no aprueba.
- La entrega S04 no está firmada (borrador): el encargo deriva de un producto que el auditor aún no aprueba.
- La entrega S05 no está firmada (borrador): el encargo deriva de un producto que el auditor aún no aprueba.
- La entrega S06 no está firmada (borrador): el encargo deriva de un producto que el auditor aún no aprueba.

Este encargo no abre ni transporta la autorización: la corrida que repite verifica scope/autorizacion.md firmada y con ventana vigente antes de cualquier paso técnico.
