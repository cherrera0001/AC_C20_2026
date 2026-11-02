# Las dos frases (S08) — firmado

> Producto de la herramienta C4A. La herramienta propone; el auditor corrige y firma.
> Las dos frases dicen el mismo resultado: si difieren en un hecho, la verificación lo marca como inconsistencia.
> Un vacío es trabajo pendiente: no es un resultado favorable ni una ausencia de problemas.

- **Estado de aprobación**: firmado
- **Huella SHA-256 de `04_informe/frases_s08.json`**: `bf98f3a164f0c9f7b218b720a30e7e36c1cc709dc8775ec35f14b12f118f4bed`
- **Firma**: Cristóbal Herrera, 2026-11-02T22:09:25Z (verificada contra los bytes guardados). Justificación: Revisado sin evidencia aportada; todo queda no consta
- **Encargo de origen**: `01_plan/encargo_s07.json` · huella `66f07cdf0ed12810432cf9eef1b67b57d72199f07fc7d3f83d7e66d2feab7240` · sin firma por diseño (S07)
- **Conteos verificados**: 0 riesgos · 8 vacíos · 8 dominios con vacíos · 0 controles · 0 pendientes

## Estado de firma de las entregas del encargo

| Sprint | Estado | Firmado |
|---|---|---|
| S01 | firmado | sí |
| S02 | firmado | sí |
| S03 | firmado | sí |
| S04 | firmado | sí |
| S05 | firmado | sí |
| S06 | firmado | sí |

## Frase para la gerencia

En la revisión de Metasploitable2 no se enunciaron riesgos sobre lo verificado; eso no significa ausencia de problemas: solo describe lo que se pudo verificar. Quedan 8 vacíos por verificar en 8 áreas (5 pendientes de autorización, 1 pendiente de documentación, 2 sin evidencia aportada): es trabajo pendiente, no un resultado favorable. La lectura se organizó con las seis funciones del NIST CSF 2.0 y se proponen 0 medidas de protección aplicables (0 pendientes de confirmar). El detalle técnico y lo que falta para quien corrige van en la parte técnica del informe.

## Frase para quien corrige

Resultado técnico de la revisión de Metasploitable2. Encargo de origen: 01_plan/encargo_s07.json (huella 66f07cdf0ed12810432cf9eef1b67b57d72199f07fc7d3f83d7e66d2feab7240).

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

## Historial (2)

| Fecha | Tipo | Autor | Frase | Motivo |
|---|---|---|---|---|
| 2026-10-27T02:12:15Z | propuesta | C4A (propuesta de la herramienta) | — | Propuesta de las dos frases a partir de la entrega vigente de S07. |
| 2026-11-02T22:09:25Z | revision | Cristóbal Herrera | — | Revisado sin evidencia aportada; todo queda no consta |

## Avisos

- Cambió el encargo de origen (S07) desde la versión anterior de las frases.

Firmar las frases no abre la compuerta de autorización.
