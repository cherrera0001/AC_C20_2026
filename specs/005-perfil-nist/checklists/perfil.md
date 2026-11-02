# Perfil Checklist: S05 — El perfil

**Purpose**: compuerta de `/speckit-checklist`. Mide la calidad de los requisitos de S05 (completos,
claros, consistentes, medibles) antes de las tareas. No mide el código.
**Created**: 2026-11-02
**Feature**: [spec.md](../spec.md) · [plan.md](../plan.md) · [data-model.md](../data-model.md)

**Review Ownership**: artefacto de revisión de requisitos. `[x]` = el criterio se revisó y se cumple con
la evidencia citada; no quiere decir que el código esté hecho.

**Registro de revisión**: por orden del dueño («completar la construcción según SDD», 2026-11-02) el agente
evaluó cada ítem con evidencia. Donde la spec calla, la decisión quedó en `plan.md`/`research.md` y se cita;
el dueño la aprueba al revisar este archivo. No se modificó `spec.md`.

## Requirement Completeness

- [x] CHK001 ¿Está definido qué recibe S05 y qué hace sin la entrega de S04? [Completeness, Spec §FR-001, Clarifications]
  Evidencia: FR-001 y la primera clarificación (código 2, sin escribir).
- [x] CHK002 ¿Están enumerados los campos de cada sección? [Completeness, Spec §FR-004]
  Evidencia: FR-004 (función, síntesis, riesgos, vacíos, falta, evidencias, aprobación, marcas, historial); detalle en `data-model.md` → `secciones[]`.
- [x] CHK003 ¿Está definido qué entrega S05 a S06 y qué riesgos quedan fuera? [Completeness, Spec §FR-013, §SC-009]
  Evidencia: FR-013 (no descartados, con riesgo vigente y sin evidencia alterada).
- [x] CHK004 ¿Está definido cómo se asigna un riesgo a una función y quién decide? [Completeness, Spec §FR-005]
  Evidencia: FR-005 y clarificación 2; regla operativa en `plan.md` Decisión 3 y `research.md` D2.
- [x] CHK005 ¿Está definido el contenido de «lo que falta»? [Gap, Spec §FR-004]
  Evidencia: la spec solo lo nombra; el contenido quedó en `data-model.md` → `falta` (síntesis pendiente, «no consta», identificador por confirmar, vacíos, evidencias sin copia, Edge Case de la referencia sin copia).
- [x] CHK006 ¿Están definidas las marcas que puede llevar una sección y de dónde salen? [Completeness, Spec §FR-009, Clarifications]
  Evidencia: FR-009 («evidencia alterada», «riesgo no vigente»); `data-model.md` → `marcas` (calculadas en `verificar`).
- [x] CHK007 ¿Incluye la firma los conteos al firmar? [Completeness, Spec §Key Entities «Firma»]
  Evidencia: Key Entities; `data-model.md` → Firma.

## Requirement Clarity

- [x] CHK008 ¿Está claro qué significa «síntesis completada por el auditor»? [Clarity, Spec §FR-008]
  Evidencia: FR-008; `research.md` D4 (el borrador de la herramienta no cuenta; `sintesis_por`).
- [x] CHK009 ¿Está claro cuándo una función queda «no consta» y con qué motivo? [Clarity, Spec §FR-006, §US3]
  Evidencia: FR-006, US3 escenarios 1–2; `plan.md` Decisión 4.
- [x] CHK010 ¿Está definido qué función «requiere políticas, personas o procesos» (US3 escenario 2)? [Gap, Spec §US3]
  Evidencia: la spec no la nombra; `research.md` D5 fija Gobernar, Responder y Recuperar con fundamento en NIST CSF 2.0.
- [x] CHK011 ¿Está claro el «valor anterior» de una reasignación cuando el riesgo informa varias funciones? [Clarity, Spec §FR-007]
  Evidencia: `data-model.md` → historial (`anterior`/`nuevo` como lista de funciones o «no asignado»).
- [x] CHK012 ¿Está claro qué es la «huella de la entrega» frente a la del archivo de S04? [Clarity, Spec §FR-002]
  Evidencia: `data-model.md` → `origen` (`sha256` del archivo y `entrega_sha256` de `cita.entregar` canónica).

## Requirement Consistency

- [x] CHK013 ¿Es coherente «un riesgo puede informar más de una función» con «mover un riesgo a otra función»? [Consistency, Spec §FR-005, §US2]
  Evidencia: `research.md` D3 (mover reemplaza; `--adicional` agrega).
- [x] CHK014 ¿Es coherente FR-006 («sin estados de cumplimiento») con los textos fijos de la herramienta? [Consistency, Spec §FR-006]
  Evidencia: notas fijas en `data-model.md` y `plan.md` usan «no consta», «no dictamina»; SC-003 las prueba.
- [x] CHK015 ¿Son coherentes los códigos de salida entre spec, plan y contrato? [Consistency, Spec §FR-014, §FR-015, §SC-013]
  Evidencia: `contracts/cli-perfil.md` (2 sin entrega, 3 huella, 4 origen cambiado), igual que S03/S04.
- [x] CHK016 ¿Es coherente la lista de archivos protegidos de FR-011 con los nombres que produce S05? [Consistency, Spec §FR-011, §FR-012]
  Evidencia: S05 solo escribe `perfil*`; ninguno coincide con `README.md`, `matriz_cumplimiento.csv`, `enunciado-*`, `cita-*`.

## Acceptance Criteria Quality

- [x] CHK017 ¿Es medible SC-001 con conteos C y V explícitos? [Measurability, Spec §SC-001]
  Evidencia: SC-001; el fixture fija C=3 y V=2.
- [x] CHK018 ¿Tienen SC-008 y SC-012 una parte automática y otra humana separadas? [Measurability, Spec §SC-008, §SC-012]
  Evidencia: SC-008 lo dice; SC-012 es humano por definición (checklist humano).
- [x] CHK019 ¿Es verificable SC-005 («firmado con evidencia alterada»)? [Measurability, Spec §SC-005]
  Evidencia: `data-model.md` → Verificación (`estado_informado`).

## Scenario & Edge Case Coverage

- [x] CHK020 ¿Cubre la spec cero citas? [Edge Case, Spec §Edge Cases]
  Evidencia: Edge Cases, primer y segundo punto.
- [x] CHK021 ¿Cubre la spec un riesgo sin correspondencia NIST clara? [Edge Case, Spec §Edge Cases, Clarifications]
  Evidencia: Edge Cases y clarificación 2.
- [x] CHK022 ¿Cubre la spec la cita que cambia entre `abrir` y una acción del auditor? [Edge Case, Spec §FR-015]
  Evidencia: FR-015 y Edge Cases.
- [x] CHK023 ¿Cubre la spec la evidencia referencia sin copia? [Edge Case, Spec §Edge Cases]
  Evidencia: Edge Cases; `data-model.md` → `falta`.
- [x] CHK024 ¿Cubre la spec qué pasa con las citas descartadas o alteradas de S04? [Coverage, Spec §US1 escenario 4]
  Evidencia: US1 escenario 4; `data-model.md` → `citas_excluidas`.

## Non-Functional, Dependencies & Assumptions

- [x] CHK025 ¿Están declaradas las dependencias de API (S04, S03, utilidades)? [Dependency, Spec §Assumptions]
  Evidencia: Assumptions → Dependencias; `research.md` D7 agrega `enunciado.entregar` (dominio y hecho).
- [x] CHK026 ¿Está acotado que S05 no toca red, no lee `.env` ni recolecta material nuevo? [Assumption, Spec §Assumptions]
  Evidencia: Assumptions, quinto y sexto punto.
- [x] CHK027 ¿Está declarada la desviación de compuerta? [Traceability, Spec encabezado]
  Evidencia: spec («Desviación de compuerta declarada») y `plan.md`.

## Notes

- 27/27 ítems con evidencia. Tres se resolvieron fuera de la spec (CHK005, CHK010, CHK011) con decisiones del
  agente en `research.md`/`data-model.md`; el dueño las aprueba al revisar.
- Mediciones humanas (no las marca el agente; se registran aquí):
  - SC-008 (minutos para identificar todo lo que falta en `03_hallazgos/perfil_s05.md`): pendiente.
  - SC-012 (un tercero recorre una sección hasta sus riesgos, hechos y evidencias y comprueba una huella): pendiente.
