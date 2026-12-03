# Tasks S11
- [X] T001 Línea base: 589 pruebas, OK (skipped=4), 243 s.
- [X] T002 `bench.py`: casos, ejecución, métricas, huella, guardar/verificar/cargar/comparar.
- [X] T003 `cli_bench.py` + registro en `cli.py`.
- [X] T004 Tres casos sintéticos rotulados (secretos, inyección, infraestructura).
- [X] T005 `tests/test_bench.py` (8 pruebas: SC-001…SC-004, rótulo, solo lectura, CLI).
- [X] T006 Suite completa tras el cambio (ver `docs/SSLAB_INTEGRACION.md §5`).
- [ ] T007 Revisión del auditor; enmienda constitucional; ampliar casos (iac, cicd, cloud-iam, dependencies).
Nota de proceso: checklist y analyze se resolvieron en línea (tamaño del MVP); el auditor puede pedir
sus corridas formales con `/speckit-checklist` y `/speckit-analyze`. `.specify/feature.json` sigue
apuntando a 006 y no se tocó.
- [X] T007 (S11b) Casos añadidos: `cicd`, `iac`, `dependencies`, `cloud-iam` → 7 casos, 11 pares esperados.
- [X] T008 Enmienda constitucional 1.2.0 aplicada (autorizada por el usuario); `feature.json` → 011.
- Issue de la épica: #92.
