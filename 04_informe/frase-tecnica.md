# Frase para quien corrige (S08)

> Producto de la herramienta C4A (S08 — Las dos frases). Las dos frases dicen el mismo resultado: si difieren en un hecho, la verificación lo marca como inconsistencia.

- **Estado de la frase**: borrador
- **Encargo de origen**: `01_plan/encargo_s07.json` · huella `66f07cdf0ed12810432cf9eef1b67b57d72199f07fc7d3f83d7e66d2feab7240`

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

## Correcciones (0)

Sin correcciones.
