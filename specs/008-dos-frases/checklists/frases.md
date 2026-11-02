# Frases Checklist: S08 — Las dos frases

**Purpose**: compuerta de `/speckit-checklist`. Mide la calidad de los requisitos de S08 (completos,
claros, consistentes, medibles) antes de escribir tareas. No mide el código.
**Created**: 2026-11-02
**Feature**: [spec.md](../spec.md) · [plan.md](../plan.md) · [data-model.md](../data-model.md)

**Review Ownership**: `[x]` significa que el criterio de calidad del requisito se revisó y se cumple; no
que la implementación esté hecha.

**Registro de revisión**: el agente evaluó cada ítem contra la spec, el plan y el contrato (orden del
dueño: completar la construcción según SDD, 2026-11-02) y marcó solo con evidencia citada.

## Requirement Completeness

- [x] CHK001 ¿Está definido qué contiene cada frase? [Completeness, Spec §FR-003, §FR-004, Key Entities]
  Evidencia: FR-003 (exactamente dos, mismos datos), FR-004 (gerencia sin jerga ni identificadores;
  técnica con fichas y huellas) y Key Entities (qué se revisó, riesgos, pendientes y por qué).
- [x] CHK002 ¿Está definido el tratamiento de los vacíos y de cero riesgos? [Completeness, Spec §FR-005, §FR-006, Edge Cases]
  Evidencia: FR-005 (misma causa, nunca favorable), FR-006 y el caso borde de cero riesgos.
- [x] CHK003 ¿Están definidas las dimensiones de la consistencia? [Completeness, Spec §FR-009, US4-1]
  Evidencia: FR-009 («conteos, causas de vacío, riesgos tratados») y US4 escenario 1 («riesgos, vacíos,
  dominios»); el plan añade controles y pendientes (`research.md` D3).
- [x] CHK004 ¿Está definido el contenido de la entrega a S09? [Completeness, Spec §FR-013]
  Evidencia: FR-013 y `data-model.md` → «Entrega a S09».
- [x] CHK005 ¿Está definido qué ocurre si el encargo cambia, antes y después de firmar? [Completeness, Spec §FR-014, §FR-015, §SC-012]
  Evidencia: FR-014 (aviso; firmado → 4), FR-015 (acciones → 4) y SC-012.

## Requirement Clarity

- [x] CHK006 ¿Está claro qué puede y qué no puede nombrar la gerencia? [Clarity, Spec §Clarifications]
  Evidencia: clarificación «puede nombrar el marco… pero no identificadores de controles ni estados».
- [x] CHK007 ¿Está claro que la jerga técnica en la gerencia es estilo y no se rechaza? [Clarity, Spec §Edge Cases]
  Evidencia: caso borde «la verificación de consistencia no la prohíbe (es estilo)».
- [x] CHK008 ¿Está claro qué significa «no se entrega a S09 hasta que el auditor corrija»? [Clarity, Spec §US4-1]
  Evidencia: US4 escenario 1; el contrato lo concreta (`entregar` → 3 con inconsistencias).

## Requirement Consistency

- [x] CHK009 ¿Son consistentes los códigos con S01–S07? [Consistency, Contracts]
  Evidencia: `contracts/cli-frases.md` (0, 1, 2, 3, 4 con el mismo significado).
- [x] CHK010 ¿Es consistente el estado de firma del encargo con S07? [Consistency, Spec §FR-002; S07 clarificaciones]
  Evidencia: el encargo no se firma; `origen.firmado` es siempre falso y la cadena declara la firma de
  S01–S06 (`data-model.md`).

## Measurability

- [x] CHK011 ¿Cada criterio de éxito tiene verificación automática o manual declarada? [Measurability, Spec §Success Criteria]
  Evidencia: SC-001 a SC-012; SC-011 es manual.
- [x] CHK012 ¿SC-005 («con la dimensión informada») es medible? [Measurability, Spec §SC-005]
  Evidencia: `data-model.md` → Verificación (cada inconsistencia nombra frase y dimensión).

## Humanas (las marca el auditor)

- [ ] SC-011: un lector de gerencia y uno técnico entienden su frase sin ayuda.
- [ ] Corregir, revisar y firmar las frases reales.
