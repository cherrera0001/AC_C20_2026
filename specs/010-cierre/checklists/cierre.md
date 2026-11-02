# Cierre Checklist: S10 — El cierre

**Purpose**: compuerta humana de `/speckit-checklist`. Mide la calidad de los requisitos de S10
antes de escribir tareas. No mide el código.
**Created**: 2026-11-02
**Feature**: [spec.md](../spec.md) · [plan.md](../plan.md) · [data-model.md](../data-model.md)

**Marker Semantics**: `[x]` = criterio de calidad del requisito revisado y cumplido; `[ ]` = brecha
escrita, con su resolución en el plan. No mide la implementación.

**Registro de revisión**: el agente evaluó cada ítem contra la spec con evidencia citada. El dueño
revisa este archivo.

## Requirement Completeness

- [x] CHK001 ¿Están definidos los dos rechazos de apertura y su diferencia? [Completeness, Spec §FR-001, Clarifications]
  Evidencia: FR-001 y clarificación (2 = falta; 5 = sin firmar), SC-009.
- [x] CHK002 ¿Están definidos los campos de una entrada de la tabla de recorrido y sus estados? [Completeness, Spec §FR-004]
  Evidencia: FR-004 (afirmación, sección, ficha, huella esperada, estado con cinco valores).
- [x] CHK003 ¿Está definido qué impide firmar? [Completeness, Spec §FR-005, §FR-008, US2 esc. 5]
  Evidencia: enlaces `no-verifica`/`ilegible` sin resolver; firmar desde «borrador»; sin firmante.
- [ ] CHK004 ¿Está definido de dónde sale la «huella esperada» de cada entrada? [Gap, Spec §FR-004, §FR-005]
  Brecha: la spec no lo dice; si se calcula al abrir, nada deja de verificar. Resuelta en el plan
  (Decisión 3, research D2): la huella firmada en el anexo del borrador de S09.
- [ ] CHK005 ¿Está definido dónde se registra el recorrido del tercero sin anular la firma? [Gap, Spec §FR-013, US4]
  Brecha: US4 recorre el informe firmado y FR-008 anula la firma ante cualquier escritura. Resuelta
  en el plan (Decisión 7, research D4): archivo aparte con la huella del informe recorrido.
- [x] CHK006 ¿Está definido el tratamiento de las conclusiones del auditor? [Completeness, Spec §FR-006]
  Evidencia: FR-006 («su texto firmado, identificado como tal»).

## Requirement Clarity

- [ ] CHK007 ¿Está claro cómo un enlace pasa a «corregido» (US3 esc. 4)? [Ambiguity, Spec §US3, §FR-005]
  Brecha: «corregir o declarar» sin mecanismo. Resuelta en el plan (Decisión 4): `resolver
  --modo corregir` solo si el enlace vuelve a verificar tras restaurar los bytes.
- [x] CHK008 ¿Está claro que la herramienta no simula el recorrido ni publica? [Clarity, Spec §FR-013, Clarifications]
  Evidencia: FR-013, FR-008, clarificación sobre publicar.
- [x] CHK009 ¿Está claro si se usa la plantilla `04_informe/PLANTILLA_CIERRE_C4A.md`? [Clarity]
  Evidencia: la spec no la cita; FR-003 fija el contenido. Decisión registrada en `research.md` D5
  (no se usa: pide cumplimiento propuesto, responsables y plazos, prohibidos por FR-006).

## Requirement Consistency

- [x] CHK010 ¿Son consistentes los códigos con S04–S09? [Consistency, Contracts]
  Evidencia: `contracts/cli-cierre.md` (0–4 como S04/S09; 5 propio, definido en la spec).
- [x] CHK011 ¿Es consistente la regla de contradicción con la de S09? [Consistency, Spec §FR-007]
  Evidencia: reutiliza `borrador.contradicciones` contra el borrador firmado (plan, Decisión 5).

## Measurability

- [x] CHK012 ¿Cada SC tiene verificación automática o manual declarada? [Measurability]
  Evidencia: SC-002, SC-010 y SC-012 declaran su parte humana; el resto es automático.

## Humanas (las marca el auditor)

- [ ] Recorrido SC-002/SC-010/SC-012 por un tercero ajeno, registrado con conteos, identidad y fecha.
- [ ] Confirmar que publicar o entregar al cliente quedó en decisión del dueño.
