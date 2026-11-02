---

description: "Lista de tareas de S10 — El cierre"
---

# Tasks: S10 — El cierre

**Input**: documentos de diseño de `specs/010-cierre/`

**Prerequisites**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md),
[data-model.md](data-model.md), [contracts/](contracts/), [quickstart.md](quickstart.md)

**Tests**: se piden. Insumos **sintéticos rotulados** («FIXTURE SINTÉTICO — no es el ejercicio»).

**Organization**: por historia (US1 a US4).

**Desviación declarada**: S10 se especificó antes de que S09 convergiera (spec). Depende solo de la
API pública de `borrador` (`entregar`, `verificar`, `comprobar_enlace`, `contradicciones`,
`texto_seccion`).

## Format: `[ID] [P?] [Story] Description`

## Path Conventions

Código: `platform/c4a/cierre.py` · Pruebas: `platform/tests/` · Producto: `04_informe/cierre_s10.*`,
`04_informe/informe-cierre.md`.

---

## Phase 1: Setup

- [X] T001 Línea base de la suite (compartida con S09: 405 pruebas, OK; final: 589, OK)
- [X] T002 Reconciliar `platform/c4a/cierre.py` existente con FR-001 a FR-016; decisión en Notes (`research.md` D1: reescribir sobre la misma API)
- [X] T003 [P] Confirmar `.gitattributes` con `04_informe/cierre_s10.* text eol=lf` (cubre `.recorrido.json`) y `04_informe/informe-cierre.md text eol=lf`

## Phase 2: Foundational

- [X] T004 Constantes, estados de enlace, `CierreError` con códigos 1–5, rutas (incluida `cierre_s10.recorrido.json`) (`test_cierre_us1.test_contrato_json_canonico_contra_esquema`)
- [X] T005 Filtros: `_texto_libre`, `_texto_largo` (reutilizan S09) y `enmascarar` (correos, teléfonos, RUT) (`test_cierre_us2.test_fr016_datos_personales_enmascarados`)
- [X] T006 Contexto: `_entrega` (2), `_origen` con huella de contenido del borrador y huella de su firma (research D3), `_origen_cambio`, `_cargar_vigente` (4)
- [X] T007 [P] `platform/tests/cierre_fixtures.py` rotulado: borrador firmado sintético, `entrada`, `firmar_cierre`, `alterar`, `huellas`
- [X] T008 `_tabla` y `recalcular`: una entrada por enlace del borrador con sus huellas firmadas; estados `verifica`/`no-verifica`/`ilegible`/`pendiente`
- [X] T009 `_derivar`: correcciones, resoluciones y conclusiones desde el historial; `_conteos` con `corregidos`
- [X] T010 `vista`: informe final con cadena S01–S09, secciones, conclusiones del auditor, tabla de recorrido como anexo, registro del tercero e historial (`test_cierre_us1.test_fr012_…`)

## Phase 3: User Story 1 - Abrir el cierre sin borrador (P1) 🎯 MVP

- [X] T011 [P] [US1] `platform/tests/test_cierre_us1.py`: escenarios 1–4; SC-001, SC-007, SC-008, SC-009; FR-002, FR-003, FR-011, FR-012; esquema (9 pruebas)
- [X] T012 [US1] `abrir(raiz, fecha=None, autor=None, motivo=None)`: 2 sin borrador, 5 sin firma, registro en blanco, avisos
- [X] T013 [US1] Sección «cierre» de `platform/c4a/cli.py`: `abrir` (`test_cierre_cli.test_codigo_2_y_5`)

## Phase 4: User Story 2 - La herramienta propone la tabla y el auditor corrige (P2)

- [X] T014 [P] [US2] `platform/tests/test_cierre_us2.py`: escenarios 1–5; SC-006; FR-006, FR-007, FR-008, FR-016 (14 pruebas)
- [X] T015 [US2] `corregir`: afirmación o sección (agrupación) de una entrada, o redacción de una sección; rechazo por contradicción con la huella que la decide
- [X] T016 [US2] `concluir`: conclusión del auditor identificada como su texto (FR-006)
- [X] T017 [US2] `revisar` y `firmar`: «revisado», enlaces recalculados sin abrir; firma que no publica
- [X] T018 [US2] CLI `corregir` (`--entrada`/`--campo` o `--seccion`), `concluir`, `revisar`, `firmar` (`test_cierre_cli.test_flujo_completo_0_y_reglas_1`)

## Phase 5: User Story 3 - Un enlace que no verifica se conserva como pendiente (P3)

- [X] T019 [P] [US3] `platform/tests/test_cierre_us3.py`: escenarios 1–4; SC-003, SC-005; ilegible; referencia sin copia; declarar; corregir (8 pruebas)
- [X] T020 [US3] `resolver(raiz, entrada, motivo, autor, fecha=None, modo="declarar")`: declarar con motivo un enlace abierto; `corregir` solo si vuelve a verificar
- [X] T021 [US3] Resumen único del recorrido preparado con conteos por estado, corregidos y declarados
- [X] T022 [US3] CLI `resolver --modo` (`test_cierre_cli.test_codigo_3_enlace_sin_resolver_y_declaracion`)

## Phase 6: User Story 4 - El tercero recorre el informe hasta la evidencia (P3)

- [X] T023 [P] [US4] `platform/tests/test_cierre_us4.py`: registro del tercero, discrepancias, conteos imposibles, varios terceros, otra versión; SC-004, SC-010 (parte automática), SC-011; FR-009, FR-013, FR-014, FR-015 (11 pruebas)
- [X] T024 [US4] `registrar(raiz, tercero, observaciones, recorridos, verificados, no_verificados, entendido, fecha)`: solo sobre el informe firmado; archivo aparte; discrepancias anotadas; sin anular la firma
- [X] T025 [US4] `verificar`: producto, borrador (contenido y firma), cada enlace, recorridos sobre otra versión; códigos 0/3/4
- [X] T026 [US4] `abrir` firmado con origen cambiado o recorrido recalculado distinto → 4 sin escribir; rehacer con `--autor`/`--motivo`
- [X] T027 [US4] CLI `registrar` y `verificar` (`test_cierre_cli`)

## Phase 7: Polish & Cross-Cutting

- [X] T028 [P] `platform/tests/test_cierre_cli.py`: códigos 0–5 de `contracts/cli-cierre.md` (5 pruebas)
- [X] T029 [P] `contracts/cierre_s10.schema.json` y prueba contra el esquema
- [X] T030 Retirar `platform/tests/test_cierre.py` (API previa; casos cubiertos por `test_cierre_us1`–`us4`, `test_cierre_cli`)
- [X] T031 [P] Documentar el subcomando en `platform/README.md` (solo la viñeta de cierre)
- [X] T032 Demostración de punta a punta por la CLI con la cadena sintética; registrada en `quickstart.md`
- [X] T033 Correr la suite completa (ver Notes)
- [X] T034 Intentar el producto real con `cierre abrir --raiz ..` (ver Notes: no ejecutable)
- [X] T035 Acción humana: el auditor firma el borrador real (S09 T036), abre el cierre real, resuelve los enlaces, escribe sus conclusiones si las tiene, revisa y firma (`cierre firmar --motivo`) — **Hecho 2026-11-02 por el auditor Cristóbal Herrera** (firmó con la justificación «Revisado sin evidencia aportada; todo queda no consta»; la cadena verifica).
- [ ] T036 Acción humana: un tercero que no estuvo en la sala recorre el informe firmado hasta la evidencia y se registra con `cierre registrar` (SC-002, SC-010, SC-012); el resultado se anota en `checklists/requirements.md` → Humanas
- [ ] T037 Acción humana del dueño: decidir si se publica o entrega el informe (fuera de la herramienta)

## Phase 8: Convergencia (2026-11-02)

- [X] T038 Contra el producto real, `cierre abrir` fallaba con un error interno ante un `borrador_s09.json` del esquema anterior; ahora termina en 4 con el mensaje de S09 (S09 T038)
- [X] T039 Reconciliar `checklists/cierre.md` CHK004, CHK005 y CHK007 con el plan (decisiones 3, 4 y 7)
- [X] T040 Plantilla `04_informe/PLANTILLA_CIERRE_C4A.md`: la spec no la pide; decisión y correspondencia de secciones en `research.md` D5

## Dependencies & Execution Order

Setup → Foundational → US1 → US2 → US3 → US4 → Polish → Convergencia. US3 y US4 dependen de
`_cargar_vigente` y `firmar` (US2). T035–T037 son humanas y dependen del borrador real firmado.

## Cobertura

| Requisito | Tareas | Verificación |
|---|---|---|
| FR-001 | T006, T012 | T011, T028 |
| FR-002 | T006, T012 | T011 |
| FR-003 | T008, T012 | T011 |
| FR-004 | T008 | T011, T019 |
| FR-005 | T008, T017, T020 | T014, T019 |
| FR-006 | T016 | T014, T019 |
| FR-007 | T015 | T014 |
| FR-008 | T017 | T014 |
| FR-009 | T025 | T023 |
| FR-010 | T009 | T011 |
| FR-011 | T004, T024 | T011, T014 |
| FR-012 | T010 | T011 |
| FR-013 | T024 | T023 |
| FR-014 | T026 | T023, T028 |
| FR-015 | T006 | T023 |
| FR-016 | T005 | T014, T019 |
| SC-001 | T008, T012 | T011 |
| SC-002 | T008 | T011 (automática), T036 (humana) |
| SC-003 | T005 | T019 |
| SC-004 | T025 | T023 |
| SC-005 | T017, T020 | T014, T019 |
| SC-006 | T017 | T014 |
| SC-007 | T009 | T011 |
| SC-008 | T004 | T011 |
| SC-009 | T012 | T011, T028 |
| SC-010 | T024 | T023 (automática), T036 (humana) |
| SC-011 | T026 | T023, T028 |
| SC-012 | T024 | T036 (humana) |

## Notes

- T002 (2026-11-02): **reescribir sobre la misma API**. El código previo calculaba la huella
  esperada al abrir (nada dejaba de verificar), registraba el recorrido dentro del JSON firmado
  (anulaba la firma), no rechazaba con 4 un cierre firmado y no tenía conclusiones, «corregido»,
  corrección de la redacción ni conteos del tercero. Ver `research.md` D1.
- API ampliada: `concluir`, `recalcular`, `cargar_recorrido`, `enmascarar`; `corregir(…, campo,
  seccion)`; `resolver(…, modo)`; `registrar(raiz, tercero, observaciones, recorridos, verificados,
  no_verificados, entendido, fecha)`; `abrir(…, autor, motivo)`; `verificar` con `codigo`.
- Pruebas nuevas: 47 (`test_cierre_us1` 9, `us2` 14, `us3` 8, `us4` 11, `cli` 5). `test_cierre.py`
  retirado.
- T034 (2026-11-02): primer intento `cierre abrir --raiz ..` → 4 (borrador del esquema anterior).
  Tras regenerar el borrador real (S09 T040) → **5**: el borrador real no está firmado. No se escribe
  nada. El cierre real queda como **dependencia humana** (T035: firmar el borrador) y se demostró de
  punta a punta con la cadena sintética (`quickstart.md`).
- Suite completa final (T033): 589 pruebas, OK. Ninguna prueba ajena falla.
- Propuesta para una épica posterior (fuera de la spec de S10, research D6): enlazar issue,
  remediación y reevaluación, y la custodia (`evidence/CUSTODIA.jsonl`, `SHA256SUMS.txt`) cuando
  alguna entrega S01–S09 los cite.
- Ninguna firma la hizo el agente.
