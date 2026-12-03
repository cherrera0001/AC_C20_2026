# Decisión S13 — Integración mediante MCP: no se construye adaptador (por ahora)

**Fecha**: 2026-12-03 · **Estado**: propuesta para el auditor · **Criterio de la regla**: un adaptador MCP
solo se crea si aporta una capacidad que los módulos Python existentes no resuelven bien.

## Evaluación

| Candidato | ¿Lo resuelve Python/CLI hoy? | ¿Aporta un MCP? | Decisión |
|---|---|---|---|
| Exponer `bench` y `verifspec` a un agente | Sí: un agente con Bash ya invoca la CLI y lee el JSON | Solo comodidad de descubrimiento; añade un proceso, una dependencia del SDK MCP y una superficie de permisos | No construir |
| Ejecutar CRSBench / MSG | No es posible: Docker + dataset restringido (CRSBench); Move Prover + Aptos (MSG) | Un MCP no elimina esas dependencias | Descartado |
| Fuzzing (MALintent, RoboFuzz, QSYM) | No existe en C4A | Exigiría ejecutor aislado, autorización verificable del lado del servidor (principio V) y laboratorio dedicado | Backlog bloqueado por autorización |
| Lectura de evidencia | MCP `evidencia` ya existe | — | Mantener (ver hallazgo) |

## Cuándo reabrir (criterios)
1. Un caso de uso que requiera **estado de larga duración** o un **proceso aislado** que la CLI no pueda dar.
2. Un tercero (otro agente/IDE) que no pueda ejecutar Bash pero deba medir detectores.
3. Para cualquier MCP nuevo: permisos mínimos, validación de `scope/autorizacion.md` **en el servidor**,
   solo lectura por defecto, y registro en `.mcp.json` con directorios explícitos.

## Hallazgo sobre el MCP existente
`.mcp.json` y `.codex/config.toml` declaran `evidencia` con `./evidence ./docs ./scope`, pero el servidor
activo en esta sesión leyó `platform/c4a/detectors/` (fuera de esos directorios): su sandbox efectivo es la
raíz del repo. Probablemente las rutas relativas se resuelven contra otro directorio de trabajo. No se
modificó la configuración (`.mcp.json` ya tenía cambios sin versionar). Acción sugerida al dueño: usar rutas
absolutas o verificar el directorio de arranque, y comprobar con `list_allowed_directories`.
