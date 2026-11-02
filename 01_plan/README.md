# Fase 1 — Planificar

Salida: `plan.md` con objetivos, rango confirmado, criterios de severidad
(CVSS v4 + impacto de cumplimiento), controles ISO 27001 a verificar y
obligaciones de Ley 21.663 / 21.719 en juego. No se pasa a Fase 2 sin `plan.md`.

Plan vigente (borrador, sin firma): [`plan.md`](plan.md).

Compuerta: `c4a run` y `c4a reproduce` se detienen (código 4) si falta `plan.md`. La
única excepción es la del ciclo estático, `--sin-plan "<motivo>"`, que queda en el
ledger y en `evidence/CUSTODIA.jsonl`. La fase de red no admite excepción
(`docs/ESPEC_COMPUERTA_RED.md`).
