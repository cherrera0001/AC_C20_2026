# Spec S11 — Evaluación y benchmarks de los detectores

**Estado**: borrador para revisión del auditor · **Origen**: `docs/SSLAB_INTEGRACION.md` (concepto de CRSBench:
verdad conocida + arnés de evaluación; no se toma su código ni su dataset).
**Enmienda pendiente**: el principio VI fija «diez sprints (S01–S10)»; S11 exige una enmienda MINOR
propuesta en `docs/SSLAB_INTEGRACION.md §7`. No se aplicó (requiere autorización).

## Qué y por qué
El auditor no puede saber hoy si un detector acierta: solo hay pruebas de «no se rompió». S11 mide
precisión, recall y falsos positivos de los detectores actuales contra casos con resultado conocido, y
deja un resultado comparable y con hash. Es la base para evaluar después agentes de IA (S13) con el
mismo formato.

## Historias
- **US1 (P1)** Como auditor quiero ejecutar casos sintéticos y ver precisión, recall y FP por caso y global,
  para saber qué detectores confiar. *Escenario*: `c4a bench ejecutar` imprime métricas y guarda un
  resultado `BENCH-*.json` con `.sha256`.
- **US2 (P2)** Como auditor quiero comparar dos ejecuciones para ver FP/FN nuevos o resueltos tras un
  cambio. *Escenario*: `c4a bench comparar A B` lista deltas; error si un archivo fue alterado.
- **US3 (P3)** Como auditor quiero que un caso mal rotulado o un resultado alterado se rechace y que un
  falso negativo conocido quede visible (no oculto). *Escenario*: caso sin rótulo → código 2; hash
  alterado → no verifica.

## Requisitos
- FR-001 Un caso = `caso.json` (verdad esperada por par detector+archivo) + `objetivo/` sintético.
- FR-002 Todo caso lleva el rótulo «FIXTURE SINTÉTICO — no es el ejercicio» (principio III).
- FR-003 Se ejecuta `orchestrator.run_audit` real sobre una copia temporal: solo lectura, sin red,
  sin escribir en los casos (principio V).
- FR-004 Métricas: TP/FP/FN, precisión, recall; `n/d` si el denominador es 0.
- FR-005 Registro de costo y tiempo (`usd`, `tokens`, `segundos`); USD y tokens = 0 para detectores.
- FR-006 `huella_resultado` calculada solo sobre contenido determinista (sin fecha ni tiempos).
- FR-007 Resultado con SHA-256 de los bytes guardados; la carga verifica archivo y contenido.
- FR-008 Estado de aprobación siempre `borrador`; el resultado no es dictamen ni cumplimiento
  (principios I y II).
- FR-009 Sin dependencias nuevas; el CLI existente no cambia.
- Fuera de alcance: agentes de IA, fuzzing, ejecución sobre el activo autorizado.

## Criterios de éxito
- SC-001 Dos ejecuciones consecutivas producen la misma `huella_resultado`.
- SC-002 Alterar un byte del resultado hace fallar `verificar`.
- SC-003 Los 589 tests previos siguen pasando; los nuevos pasan.
- SC-004 Los falsos negativos conocidos aparecen en el resultado, no se ajustan los casos para ocultarlos.

## Aclaraciones resueltas (clarify)
- Unidad de medida: par (detector, archivo), no línea; razón: estable ante cambios de extracción.
- `permissions` queda fuera de los casos: su resultado depende de los modos de archivo del sistema de
  archivos (en `/mnt/c` todo aparece como 777). Se documenta como límite.
