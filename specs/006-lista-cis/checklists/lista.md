# Lista Checklist: S06 — La lista

**Purpose**: compuerta de `/speckit-checklist`. Mide la calidad de los requisitos de S06 antes de las
tareas. No mide el código.
**Created**: 2026-11-02
**Feature**: [spec.md](../spec.md) · [plan.md](../plan.md) · [data-model.md](../data-model.md)

**Review Ownership**: `[x]` = el criterio se revisó y se cumple con la evidencia citada; no quiere decir que
el código esté hecho.

**Registro de revisión**: por orden del dueño (2026-11-02) el agente evaluó cada ítem con evidencia. Donde
la spec calla, la decisión quedó en `plan.md`/`research.md` y se cita; el dueño la aprueba al revisar. No se
modificó `spec.md`.

## Requirement Completeness

- [x] CHK001 ¿Está definido qué recibe S06 y qué hace sin la entrega de S05? [Spec §FR-001, Clarifications]
  Evidencia: FR-001 y la primera clarificación (código 2).
- [x] CHK002 ¿Está definido qué es «el inventario»? [Spec §Clarifications, §Assumptions]
  Evidencia: segunda clarificación (hechos vigentes del registro de S02, no `02_evidencia/inventario.json`).
- [x] CHK003 ¿Están enumerados los campos de cada fila? [Spec §FR-004]
  Evidencia: FR-004; detalle en `data-model.md` → `filas[]`.
- [x] CHK004 ¿Está definido qué cuenta como ancla y qué no? [Gap, Spec §FR-003, §US1 escenario 4]
  Evidencia: FR-003 (hecho ancla) y US1 escenario 4 (una función «no consta» no basta); la regla operativa
  (vacíos no anclan; candidatos desde el alcance) quedó en `research.md` D5.
- [x] CHK005 ¿Está definido qué entrega S06 a S07? [Spec §FR-013, §SC-009]
  Evidencia: FR-013.
- [x] CHK006 ¿Incluye la firma los conteos? [Spec §Key Entities «Firma»]
  Evidencia: Key Entities; `data-model.md` → Firma.

## Requirement Clarity

- [x] CHK007 ¿Está claro qué controles son «documentales»? [Gap, Spec §US3, §SC-011]
  Evidencia: la spec remite a la constitución; la marca está en el catálogo (14, 15, 17), declarada VALIDAR
  (`research.md` D1).
- [x] CHK008 ¿Está claro cuándo un pendiente documental deja de serlo? [Clarity, Spec §US3 escenario 2]
  Evidencia: US3 escenario 2; regla observable en `plan.md` Decisión 4 y `research.md` D4.
- [x] CHK009 ¿Está clara la diferencia entre «propuesto» y «seleccionado» en la entrega? [Clarity, Spec §FR-004, §FR-013]
  Evidencia: FR-013 entrega «los no descartados»; `data-model.md` → Entrega.
- [x] CHK010 ¿Está claro el marco, la versión y la fuente de los identificadores? [Spec §FR-005, Assumptions]
  Evidencia: FR-005 y Assumptions (v8.1; v8 solo declarada); catálogo verificado (`research.md` D1).

## Requirement Consistency

- [x] CHK011 ¿Es coherente «ninguna fila se borra» (FR-007) con que las propuestas se recalculen desde los hechos vigentes? [Conflict, Spec §FR-007, §Clarifications 3]
  Evidencia: resuelto en `research.md` D6 (se conservan las filas con decisión del auditor, con «ancla no vigente»).
- [x] CHK012 ¿Es coherente el motivo de descarte «no aplica a este activo» con FR-006 (sin `no-aplica`)? [Consistency, Spec §US2 escenario 1, §FR-006]
  Evidencia: el filtro rechaza la forma con guion (`no-aplica`), no la frase; probado en `test_lista_us2`.
- [x] CHK013 ¿Son coherentes los códigos de salida con S03–S05? [Spec §FR-014, §FR-015, §SC-013]
  Evidencia: `contracts/cli-lista.md` (2, 3, 4 con el mismo sentido).
- [x] CHK014 ¿Es coherente la lista de archivos protegidos de FR-011 con los nombres que produce S06? [Spec §FR-011, §FR-012]
  Evidencia: S06 solo escribe `lista*`; incluye `perfil-*.md` entre los protegidos.

## Acceptance Criteria Quality

- [x] CHK015 ¿Es medible SC-001 («al menos un hecho ancla o alta a mano»)? [Spec §SC-001]
  Evidencia: SC-001; `anclajes` y `por` en `data-model.md`.
- [x] CHK016 ¿Es medible SC-011 sobre un conjunto conocido de controles documentales? [Spec §SC-011]
  Evidencia: el catálogo marca `documental`; SC-011 se prueba fila por fila.
- [x] CHK017 ¿Separan SC-008 y SC-012 la parte automática de la humana? [Spec §SC-008, §SC-012]
  Evidencia: SC-008 lo dice; SC-012 es humano.

## Scenario & Edge Case Coverage

- [x] CHK018 ¿Cubre la spec cero hechos? [Spec §Edge Cases]
  Evidencia: Edge Cases, segundo punto; `research.md` D5.
- [x] CHK019 ¿Cubre el mismo control desde dos funciones? [Spec §Edge Cases]
  Evidencia: Edge Cases, tercer punto.
- [x] CHK020 ¿Cubre el identificador no verificable y el alta sin fuente? [Spec §Edge Cases, §FR-005]
  Evidencia: Edge Cases, cuarto y último punto.
- [x] CHK021 ¿Cubre el descarte que reaparece propuesto? [Spec §Edge Cases]
  Evidencia: Edge Cases, séptimo punto.

## Dependencies & Assumptions

- [x] CHK022 ¿Están declaradas las dependencias (S05, S02, utilidades)? [Spec §Assumptions]
  Evidencia: Assumptions → Dependencias; además `alcance.cargar` para la clasificación documental
  (`research.md` D4) y `riesgos[].hecho` agregado en S05.
- [x] CHK023 ¿Está acotado que S06 no toca red ni mide cobertura? [Spec §Assumptions]
  Evidencia: Assumptions, «fuera de esta funcionalidad».
- [x] CHK024 ¿Está declarada la desviación de compuerta? [Spec encabezado]
  Evidencia: spec y `plan.md`.

## Notes

- 24/24 ítems con evidencia; CHK004, CHK007, CHK008 y CHK011 se resolvieron con decisiones del agente en
  `research.md`; el dueño las aprueba al revisar.
- Mediciones humanas (no las marca el agente):
  - SC-008 (minutos para identificar todo lo pendiente en `03_hallazgos/lista_s06.md`): pendiente.
  - SC-012 (un tercero recorre una fila hasta sus anclas, hechos y evidencias y comprueba una huella): pendiente.
