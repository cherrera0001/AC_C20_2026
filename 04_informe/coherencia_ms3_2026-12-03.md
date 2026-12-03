# Coherencia entre entregables (Fase 3 ↔ Fase 4)

Comprobación automática de ids y totales entre la matriz canónica, las fichas,
el informe técnico, el plan de remediación, el resumen ejecutivo y el registro
de evidencia. Es una ayuda para el segundo par: **no reemplaza su revisión** ni
dictamina cumplimiento.

**Resultado:** 5 coinciden · 0 discrepan · 0 no constan · 2 no aplican.

| Id | Comprobación | Resultado | Detalle |
|---|---|---|---|
| C1 | ids: matriz canónica ↔ fichas de hallazgo | coincide | — |
| C2 | ids: matriz canónica ↔ informe técnico | coincide | — |
| C3 | ids: matriz canónica ↔ plan de remediación | coincide | — |
| C4 | total: abiertos declarados en el resumen ↔ suma de su tabla por severidad | coincide | — |
| C5 | totales por severidad: resumen ejecutivo ↔ matriz canónica | coincide | — |
| C6 | total: registro de evidencia declarado ↔ filas de su tabla | no aplica | la corrida por red no usa registro_evidencia.md; la evidencia consta en evidence/ con SHA256SUMS y CUSTODIA.jsonl |
| C7 | evidencias de las fichas ↔ registro de evidencia | no aplica | la corrida por red no usa registro_evidencia.md; la evidencia consta en evidence/ con SHA256SUMS y CUSTODIA.jsonl |

## Revisión por un segundo par

No consta ninguna revisión registrada. Se registra con `c4a coherencia revisar --revisor … --autor … --resultado … --motivo …`.
