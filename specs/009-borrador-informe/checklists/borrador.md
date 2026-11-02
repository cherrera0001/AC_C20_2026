# Borrador Checklist: S09 — El borrador

**Purpose**: compuerta humana de `/speckit-checklist`. Mide la calidad de los requisitos de S09
(completos, claros, consistentes, medibles) antes de escribir tareas. No mide el código.
**Created**: 2026-11-02
**Feature**: [spec.md](../spec.md) · [plan.md](../plan.md) · [data-model.md](../data-model.md)

**Marker Semantics**: `[x]` significa que el criterio de calidad del requisito se revisó y se
cumple. No significa que la implementación esté terminada.

**Registro de revisión**: el agente evaluó cada ítem contra la spec y marcó solo con evidencia
citada; `[ ]` deja una brecha escrita con su resolución en el plan. El dueño revisa este archivo.

## Requirement Completeness

- [x] CHK001 ¿Están enumeradas las secciones del borrador y la entrega de la que deriva cada una? [Completeness, Spec §FR-003, §FR-004]
  Evidencia: FR-003 (seis secciones) y Clarifications («¿Qué secciones tiene el borrador?»);
  `data-model.md` → `secciones[].origenes`.
- [x] CHK002 ¿Está definido qué pasa sin la entrega de S08? [Completeness, Spec §FR-001]
  Evidencia: FR-001, US1 escenario 2, Edge Cases (código 2, nada escrito).
- [x] CHK003 ¿Está definido el tratamiento de las partes sin material? [Completeness, Spec §FR-005, US3]
  Evidencia: FR-005, US3 escenarios 1–4 (resumen único con conteo).
- [x] CHK004 ¿Está definido qué recalcula `verificar`? [Completeness, Spec §FR-009]
  Evidencia: FR-009 (producto, S08, intermedias, evidencias del anexo; «origen alterado» por sección y por enlace).
- [x] CHK005 ¿Está definido qué recibe S10? [Completeness, Spec §FR-013]
  Evidencia: FR-013 y US4 escenario 4.
- [ ] CHK006 ¿Está definido qué es una «afirmación» del anexo y su granularidad? [Gap, Spec §FR-003, §FR-009]
  Brecha: la spec dice «huellas de las entregas y de las evidencias citadas» sin fijar la unidad.
  Resuelta en el plan (Decisión 6) y `data-model.md` → `enlaces[]`: un enlace por afirmación
  (riesgo, cita, evidencia, función, control, frase, paso condicionado, vacíos, entrega).

## Requirement Clarity

- [x] CHK007 ¿Está claro que el borrador no dictamina ni inventa responsables o fechas? [Clarity, Spec §FR-006]
  Evidencia: FR-006 y US2 escenario 5.
- [ ] CHK008 ¿Está claro qué cuenta como «contradecir la entrega de origen»? [Ambiguity, Spec §FR-007, §SC-010]
  Brecha: la spec no lo define. Resuelta en el plan (Decisión 4) y `research.md` D4: omitir un
  ancla del texto propuesto o introducir un conteo que no consta.
- [x] CHK009 ¿Está claro que los archivos previos de `04_informe/` no se tocan? [Clarity, Spec §FR-011]
  Evidencia: FR-011 enumera los archivos, incluida `PLANTILLA_CIERRE_C4A.md`.

## Requirement Consistency

- [x] CHK010 ¿Son consistentes los códigos de salida con S04–S08? [Consistency, Contracts]
  Evidencia: `contracts/cli-borrador.md` usa 0, 1, 2, 3 y 4 con el significado de `cli-cita.md`.
- [x] CHK011 ¿Es consistente el mecanismo de firma con S01–S08? [Consistency, Spec §FR-008]
  Evidencia: FR-008 (firmante, fecha, justificación, huella; anulación por escritura posterior).
- [ ] CHK012 ¿Son consistentes FR-014 («abrir señala») y el caso borde de entrega intermedia («no escribe hasta la decisión del auditor»)? [Consistency, Edge Cases]
  Brecha: el caso borde es más estricto que FR-014. Resuelta en el plan (Decisión 3): entrega
  intermedia cambiada → código 4 sin escribir; S08 cambiada sin firma → aviso y se reescribe.

## Measurability

- [x] CHK013 ¿Cada criterio de éxito tiene verificación automática o manual declarada? [Measurability, Spec §Success Criteria]
  Evidencia: SC-001 a SC-012 automáticos; la revisión humana por muestreo está en `checklists/requirements.md` → Humanas.

## Humanas (las marca el auditor)

- [ ] Revisar el borrador real contra las entregas de origen (muestreo de secciones) y registrarlo en Notes.
