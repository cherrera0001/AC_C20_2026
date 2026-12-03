# Plan S11

**Constitución**: I (borrador), II (métricas técnicas, sin cumplimiento), III (rótulo + hash de bytes
guardados), V (solo lectura local), VI (reutiliza `orchestrator`, `util`, `config`; el árbol no se
duplica): sin conflicto, salvo la enmienda de «diez sprints» pendiente.

- Código: `platform/c4a/bench.py` (lógica) y `platform/c4a/cli_bench.py` (subcomando, mismo patrón que
  `cli_red`/`cli_coherencia`; una línea de registro en `cli.py`).
- Datos: `platform/benchmarks/sinteticos/<caso>/{caso.json,objetivo/}`.
- Resultados: `reports/bench/BENCH-*.json` + `.sha256` (fuera de `evidence/`: no es evidencia del activo).
- Pruebas: `platform/tests/test_bench.py`.
- Activar: `python3 -m c4a bench ejecutar`. Desactivar: no usar el subcomando o borrar
  `bench.py`, `cli_bench.py` y 2 líneas de `cli.py`; ningún otro módulo depende de ellos.

```mermaid
flowchart LR
  C[caso.json + objetivo/ sintético] --> B[bench.ejecutar]
  B -->|copia temporal, solo lectura| O[orchestrator.run_audit]
  O --> F[hallazgos: detector, archivo]
  F --> M[TP/FP/FN, precisión, recall, costo]
  M --> R[BENCH-*.json + .sha256]
  R --> X[bench comparar / verificar]
  R -. borrador .-> A([auditor revisa])
```
