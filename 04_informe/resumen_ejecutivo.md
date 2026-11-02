# Resumen ejecutivo — Autoauditoría del laboratorio C4A

**Ejecución:** RUN-20261102T212800Z-77e3 · 2026-11-02T21:28:00Z · objetivo `C:\Users\herre\OneDrive\Documentos\AC_C20_2026`
**Alcance:** auditoría estática de repositorio (solo lectura). El pentest de red
permanece tras su compuerta de autorización y no forma parte de esta ejecución.

## Estado en una línea

Se analizaron 260 archivos y hay 1
hallazgos ABIERTOS. Controles con observaciones técnicas: 3 de 12
en la matriz; el dictamen de cumplimiento de todos queda «pendiente de validación»
(no-evaluado): la herramienta no lo deriva de la severidad. Triaje humano: 0 descartado(s) como falso positivo, 0 con riesgo aceptado
(trazados en registro_triaje.md, fuera de este recuento).

## Hallazgos por severidad

| Severidad | N.º |
|---|---|
| MEDIO | 1 |

## Los cinco de mayor prioridad

- **[MEDIO]** Archivo de entorno presente: .env — `.env` (prioridad 6,9, ISO-27001, LEY-21719)

**Ley 21.719:** brecha/preparación: no rige al 2026-11-02 (vigencia 2026-12-01). Su componente se entrega como análisis de brecha y hoja de ruta, no como incumplimiento sancionable.

## Qué significa y qué sigue

Cada hallazgo tiene evidencia con hash, CVSS (v4.0 como objetivo y la línea base
v3.1 rotulada) y su encuadre en controles, normativas y, cuando el catálogo lo
respalda, artículo legal (si no, VALIDAR). Son observaciones técnicas: el
dictamen de cumplimiento lo firma el auditor con criterio, aplicabilidad y
evidencia. Los de confianza indirecta están marcados como *requiere validación*.
El plan de remediación ordena el trabajo por prioridad combinada (técnica +
obligación legal).
