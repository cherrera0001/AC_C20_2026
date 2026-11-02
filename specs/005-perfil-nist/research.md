# Research: S05 — El perfil

Resuelve las incógnitas del plan. Sin NEEDS CLARIFICATION abiertos.

## D1: adoptar o reescribir `perfil.py`

- **Decision**: adoptar y ajustar.
- **Rationale**: el módulo existente ya sigue la forma de S03/S04 (historial como fuente, serialización
  canónica, firma por huella) y ya se adaptó a la API nueva de `cita.entregar`. Las brechas contra la spec
  son puntuales (ver plan, tabla de reconciliación) y se cierran sin cambiar la forma pública que consumen
  S06–S10.
- **Alternatives**: reescribir desde cero (descartado: rompería consumidores sin beneficio).

## D2: cómo proponer la función

- **Decision**: NIST CSF 2.0 por prefijo cuando la cita lo trae; si no, términos (dominio + condición +
  segmentos «» del fundamento) contra un vocabulario por función en castellano normalizado.
- **Rationale**: determinista (FR-010), sin red ni modelo. El prefijo NIST es la correspondencia
  oficial función ↔ categoría del núcleo (catálogo `knowledge/nist_csf_2_0.json`). Se excluyen las
  palabras de plantilla del fundamento de S04 («términos del riesgo», «dictamen de cumplimiento»), que
  aparecen en toda cita y empujarían todo a Identificar o Gobernar.
- **Alternatives**: mapear ISO 27001 o CIS a funciones (descartado: no hay correspondencia oficial
  única a nivel de control; inventarla violaría IV).

## D3: un riesgo en varias funciones

- **Decision**: la asignación es una lista de funciones. `asignar --adicional` agrega; `asignar` sin
  `--adicional` reemplaza (o deja «no asignado»). Ambos con motivo, valor anterior y nuevo.
- **Rationale**: FR-005 («un riesgo puede informar más de una función»).

## D4: síntesis y firma

- **Decision**: la herramienta escribe un borrador de síntesis en las funciones con material y marca
  `sintesis_por: herramienta`; una corrección del auditor la deja `auditor`. `firmar` exige `auditor`
  en las seis.
- **Rationale**: FR-008 dice «completada por el auditor»; un borrador no vacío no lo es.

## D5: funciones que requieren solicitud documental

- **Decision**: Gobernar, Responder y Recuperar llevan, cuando quedan «no consta», la nota «función que
  requiere políticas, personas o procesos: una prueba de red no la acredita».
- **Rationale**: en NIST CSF 2.0 Gobernar (GV) es política, roles y supervisión; Responder (RS) y
  Recuperar (RC) son en su mayoría planes y procesos de gestión de incidentes y recuperación. La
  constitución («Marcos, estados y evidencia») pide declararlo. Identificar, Proteger y Detectar tienen
  resultados técnicos observables.
- **Alternatives**: marcar solo Gobernar (descartado: dejaría Responder y Recuperar como si una
  prueba técnica bastara).

## D6: huellas y verificación

- **Decision**: firma sobre los bytes de `perfil_s05.json`; `verificar` recalcula producto, cita de
  origen (archivo y entrega canónica) y evidencias con `registro._evidencias_alteradas` (misma regla de
  S02–S04: una referencia sin copia cuyo original no está no se cuenta como alterada). Código 3 si una
  huella no corresponde; 4 si el origen cambió o un riesgo dejó de estar vigente.

## D7: dominio y hecho de origen

- **Decision**: el perfil lee `enunciado.entregar` para copiar en cada riesgo su `dominio` y su `hecho`
  (`id`, `resultado`). Sin entrega de S03 legible, sigue solo con la cita y lo avisa.
- **Rationale**: FR-005 pide el dominio y el resultado técnico; S06 necesita el hecho para anclar en el
  inventario (S06 FR-003). La entrega de S04 no los trae y `cita.py` no se modifica.
