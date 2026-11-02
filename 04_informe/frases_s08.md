# Las dos frases (S08) — borrador

> Producto de la herramienta C4A. La herramienta propone; el auditor corrige y firma.
> Las dos frases dicen el mismo resultado: si difieren en un hecho, la verificación lo marca como inconsistencia.
> Un vacío es trabajo pendiente: no es un resultado favorable ni una ausencia de problemas.

- **Estado de aprobación**: borrador
- **Huella SHA-256 de `04_informe/frases_s08.json`**: `989cc41385b0a30ed321a5076e4d00746954e09dff4529200fcdc0ed39db7683`
- **Firma**: sin firma
- **Encargo de origen**: `01_plan/encargo_s07.json` · huella `21f6fb4dcdba9429459ffafc1c45d62a59e8a721eb0a63974042008feda3caaf` · sin firma por diseño (S07)
- **Conteos verificados**: 0 riesgos · 8 vacíos · 8 dominios con vacíos · 0 controles · 0 pendientes

## Estado de firma de las entregas del encargo

| Sprint | Estado | Firmado |
|---|---|---|
| S01 | borrador | no |
| S02 | borrador | no |
| S03 | borrador | no |
| S04 | borrador | no |
| S05 | borrador | no |
| S06 | borrador | no |

## Frase para la gerencia

En la revisión de Metasploitable2 no se enunciaron riesgos sobre lo verificado; eso no significa ausencia de problemas: solo describe lo que se pudo verificar. Quedan 8 vacíos por verificar en 8 áreas (5 pendientes de autorización, 1 pendiente de documentación, 2 sin evidencia aportada): es trabajo pendiente, no un resultado favorable. La lectura se organizó con las seis funciones del NIST CSF 2.0 y se proponen 0 medidas de protección aplicables (0 pendientes de confirmar). El detalle técnico y lo que falta para quien corrige van en la parte técnica del informe.

## Frase para quien corrige

Resultado técnico de la revisión de Metasploitable2. Encargo de origen: 01_plan/encargo_s07.json (huella 21f6fb4dcdba9429459ffafc1c45d62a59e8a721eb0a63974042008feda3caaf).

Riesgos enunciados: no se enunciaron riesgos sobre lo verificado (sin fichas de riesgo).
Citas con marco y versión: 0; funciones del perfil con material: 0 de 6.
Controles CIS propuestos: 0 controles (0 pendientes de confirmar o documentales), con fichas en 03_hallazgos/lista-*.md.

Vacíos declarados: 8 vacíos en 8 dominios (misma causa en ambos registros):
- 5 por compuerta cerrada
- 1 por requiere solicitud documental
- 2 por sin evidencia

Condiciones de la repetición (01_plan/encargo_s07.json):
- paso E-3601ef79e8 · Superficie de red y servicios expuestos (puertos, versiones, banners) · compuerta cerrada: Verificar este dominio cuando la autorización esté firmada y vigente en la corrida que repite; confirmar antes el dominio en el alcance (motivo heredado: compuerta cerrada).
- paso E-3adad4e8ef · Organizacionales (A.5): gestión de incidentes, políticas, proveedores · requiere solicitud documental: Solicitar la evidencia documental del dominio, con origen declarado; no se acredita con una prueba técnica; confirmar antes el dominio en el alcance (motivo heredado: requiere solicitud documental).
- paso E-5f0f370a56 · Cifrado en tránsito (TLS/SSH) y exposición de datos · compuerta cerrada: Verificar este dominio cuando la autorización esté firmada y vigente en la corrida que repite; confirmar antes el dominio en el alcance (motivo heredado: compuerta cerrada).
- paso E-72e88053a9 · (el activo como un todo) · sin evidencia: Verificar cuando conste evidencia admisible para este dominio (motivo heredado: sin evidencia).
- paso E-769783a840 · Autenticación, credenciales por defecto y débiles · compuerta cerrada: Verificar este dominio cuando la autorización esté firmada y vigente en la corrida que repite; confirmar antes el dominio en el alcance (motivo heredado: compuerta cerrada).
- paso E-a46e8ca5f5 · Vulnerabilidades conocidas (CVE) y configuraciones inseguras · compuerta cerrada: Verificar este dominio cuando la autorización esté firmada y vigente en la corrida que repite; confirmar antes el dominio en el alcance (motivo heredado: compuerta cerrada).
- paso E-abdd19494a · Tecnológicos (A.8): gestión de vulnerabilidades, hardening, criptografía, logging · sin evidencia: Verificar cuando conste evidencia admisible para este dominio; confirmar antes el dominio en el alcance (motivo heredado: sin evidencia).
- paso E-d1baeeb536 · Validación controlada de explotabilidad (solo prueba de concepto, no disrupción) · compuerta cerrada: Verificar este dominio cuando la autorización esté firmada y vigente en la corrida que repite; confirmar antes el dominio en el alcance (motivo heredado: compuerta cerrada).

Quien corrige: cada riesgo remite a su ficha y a sus evidencias con huella; lo que falta por verificar quedó escrito como condición en el encargo.

## Vacíos declarados por frase

| Frase | Vacíos | Por causa |
|---|---|---|
| gerencia | 8 | compuerta cerrada: 5; requiere solicitud documental: 1; sin evidencia: 2 |
| tecnica | 8 | compuerta cerrada: 5; requiere solicitud documental: 1; sin evidencia: 2 |
| registrado en el encargo | 8 | compuerta cerrada: 5; requiere solicitud documental: 1; sin evidencia: 2 |

## Inconsistencias (0)

Ninguna: ambas frases dicen lo mismo.

## Historial (1)

| Fecha | Tipo | Autor | Frase | Motivo |
|---|---|---|---|---|
| 2026-10-27T02:12:15Z | propuesta | C4A (propuesta de la herramienta) | — | Propuesta de las dos frases a partir de la entrega vigente de S07. |

Firmar las frases no abre la compuerta de autorización.
