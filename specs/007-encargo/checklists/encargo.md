# Encargo Checklist: S07 — El encargo

**Purpose**: compuerta de `/speckit-checklist`. Mide la calidad de los requisitos de S07 (completos,
claros, consistentes, medibles) antes de escribir tareas. No mide el código.
**Created**: 2026-11-02
**Feature**: [spec.md](../spec.md) · [plan.md](../plan.md) · [data-model.md](../data-model.md)

**Review Ownership**: artefacto de revisión del requisito. `[x]` significa que el criterio de calidad
del requisito se revisó y se cumple; no significa que el trabajo de implementación esté hecho.

**Registro de revisión**: el agente evaluó cada ítem contra la spec, el plan y el contrato
(orden del dueño: completar la construcción según SDD, 2026-11-02) y marcó solo con evidencia citada.
El dueño revisa este archivo.

## Requirement Completeness

- [x] CHK001 ¿Está definido qué pasos componen el encargo y qué campos lleva cada uno? [Completeness, Spec §FR-003]
  Evidencia: `spec.md` FR-003 (alcance, hechos por dominio con tipo de evidencia, riesgos, citas, perfil,
  lista; entradas, salida esperada y huella) y `data-model.md` → `pasos[]`.
- [x] CHK002 ¿Está definido qué pasa si falta cualquier entrega de la cadena, no solo S06? [Completeness, Spec §FR-001, Edge Cases]
  Evidencia: FR-001 («y de la cadena completa de entregas S01–S05») y el caso borde de entrega intermedia.
- [x] CHK003 ¿Está definido cómo se escribe un vacío heredado? [Completeness, Spec §FR-004, US3]
  Evidencia: FR-004 (condición con motivo heredado), US3 escenarios 1–2 (compuerta cerrada, solicitud
  documental) y `research.md` D3 (texto por causa).
- [x] CHK004 ¿Están definidas todas las acciones del auditor? [Completeness, Spec §FR-007, US2]
  Evidencia: FR-007 (corregir, añadir pasos a mano, marcar «no repetible») y US2 («añade una condición»);
  `contracts/cli-encargo.md` las enumera (`corregir`, `anadir`, `condicionar`, `excluir`, `incluir`, `revisar`).
- [x] CHK005 ¿Está definido el contenido de la entrega a S08? [Completeness, Spec §FR-012, §FR-015]
  Evidencia: FR-012 (pasos, condiciones, exclusiones con motivo, huellas, estado de firma) y FR-015
  (conteos de repetibles y condicionados); `data-model.md` → «Entrega a S08».
- [x] CHK006 ¿Está definido qué hace `abrir` cuando cambió el origen? [Completeness, Spec §FR-013, US4-2]
  Evidencia: FR-013 («no escribir hasta que el auditor decida»); el mecanismo de decisión
  (`--autor`, `--motivo`) está en `research.md` D4 y en el contrato.

## Requirement Clarity

- [x] CHK007 ¿Está clara la diferencia entre integridad y firma? [Clarity, Spec §Clarifications, §FR-007]
  Evidencia: clarificación «¿El encargo lleva firma?» y Key Entities («Huella de integridad»).
- [x] CHK008 ¿Está claro qué no puede contener el encargo? [Clarity, Spec §FR-005, §FR-006]
  Evidencia: FR-005 (comandos, red, puertos, credenciales, explotación) y FR-006 (estados de cumplimiento).
- [x] CHK009 ¿Está claro que el encargo no autoriza la corrida que repite? [Clarity, Spec §FR-014, §SC-011]
  Evidencia: FR-014 y la clarificación «¿El encargo autoriza una corrida?».
- [x] CHK010 ¿Está claro qué significa «origen alterado» y dónde se informa? [Clarity, Spec §FR-008, US4-1, Edge Cases]
  Evidencia: FR-008 («por paso»), US4 escenario 1 y el caso borde de evidencia alterada;
  `data-model.md` → «Verificación».

## Requirement Consistency

- [x] CHK011 ¿Son consistentes los códigos de salida con los de S01–S06? [Consistency, Contracts]
  Evidencia: `contracts/cli-encargo.md` reutiliza 0, 1, 2, 3 y 4 con el mismo significado; no hay código
  de firma porque no hay firma.
- [x] CHK012 ¿Es consistente «ningún paso se borra» con el cambio de origen? [Consistency, Spec §FR-007, §FR-013]
  Evidencia: `research.md` D4: el paso cuyo origen desaparece se conserva como «no repetible» con la marca
  `origen retirado`; la condición resuelta queda en el evento del historial (caso borde de la spec).
- [x] CHK013 ¿Es consistente el conteo de condiciones con el de vacíos de S03? [Consistency, Spec §SC-007]
  Evidencia: SC-007 y `data-model.md` (`condiciones_heredadas` separadas de las derivadas y del auditor).

## Measurability

- [x] CHK014 ¿Cada criterio de éxito tiene verificación automática o manual declarada? [Measurability, Spec §Success Criteria]
  Evidencia: SC-001 a SC-011; SC-006 y SC-011 declaran su verificación manual.
- [x] CHK015 ¿SC-003 («cualquier ficha») tiene un mecanismo verificable? [Measurability, Spec §SC-003]
  Evidencia: `data-model.md` → Integridad (`archivos` con la huella de la vista y de cada ficha).

## Notas

- La spec no exigía un mecanismo concreto de decisión para FR-013; se resolvió en el plan (D4) sin
  ampliar el alcance de la spec.

## Humanas (las marca el auditor)

- [ ] SC-006: una herramienta ajena repite el trabajo descrito sin ayuda humana.
- [ ] SC-011: la corrida que repite verifica la compuerta por sí misma.
