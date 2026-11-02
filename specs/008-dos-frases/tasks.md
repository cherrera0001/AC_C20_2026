---

description: "Lista de tareas de S08 — Las dos frases"
---

# Tasks: S08 — Las dos frases

**Input**: documentos de diseño de `specs/008-dos-frases/`

**Prerequisites**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md),
[data-model.md](data-model.md), [contracts/](contracts/), [quickstart.md](quickstart.md)

**Tests**: se piden. Insumos **sintéticos, rotulados como tales** (principio III).

**Organization**: por historia (US1 a US4).

**Código previo**: `platform/c4a/frases.py` y `tests/test_frases.py` existían sin plan ni tareas. Las
tareas marcadas «(previo)» ya estaban implementadas **y** probadas; el resto se construyó en esta pasada
(2026-11-02). `test_frases.py` se repartió en `test_frases_us1..us4.py` y `test_frases_cli.py`.

## Format: `[ID] [P?] [Story] Description`

## Path Conventions

- Código: `platform/c4a/frases.py`, `platform/c4a/cli.py` (sección `frases`) · Pruebas: `platform/tests/`
  · Producto: `04_informe/frases_s08.*`, `04_informe/frase-gerencia.md`, `frase-tecnica.md`

---

## Phase 1: Setup

- [X] T001 Registrar la línea base de pruebas en Notes
- [X] T002 Reconciliar `platform/c4a/frases.py` contra FR-001 a FR-016; decisión **adoptar y ajustar** (S09 consume su API); brechas en `plan.md`
- [X] T003 [P] (previo) `.gitattributes` con `04_informe/frases_s08.* text eol=lf` y `04_informe/frase-*.md text eol=lf`

---

## Phase 2: Foundational

- [X] T004 (previo) `FrasesError`, constantes, rutas, `cargar`, filtro de S02 en textos libres. Verificado por `test_frases_us2.py::test_esc2_sin_motivo_estado_o_favorable_se_rechaza`
- [X] T005 `_contexto`: `origen` con huella del encargo, `entrega_sha256`, `firmado: false` (el encargo no se firma), `integro`, `estado` y `cadena {firmado, estado}` por sprint (FR-002). Verificado por `test_frases_us1.py::test_esc3_fr002_sc002_huella_y_estado_de_firma`
- [X] T006 [P] `platform/tests/frases_fixtures.py` rotulado «FIXTURE SINTÉTICO — no es el ejercicio»; `construir(raiz, encargo_json=..., compuerta=...)` (vacío sintético por compuerta cerrada); conserva la API que usan S09–S10
- [X] T007 Fichas y vista escritas en binario UTF-8 (FR-010). Verificado por `test_sc007_fr010_determinismo`

---

## Phase 3: User Story 1 - Abrir las frases sin encargo (Priority: P1) 🎯 MVP

### Tests for User Story 1

- [X] T008 [P] [US1] `platform/tests/test_frases_us1.py`: escenarios 1 a 4; SC-001, SC-002, SC-003, SC-007, SC-010; FR-004, FR-011, FR-012; cero riesgos; JSON contra `contracts/frases_s08.schema.json`

### Implementation for User Story 1

- [X] T009 [US1] (previo) `abrir` exige el encargo (código 2, nada escrito). Verificado por `test_esc2_fr001_sin_encargo_codigo_2_y_nada_escrito`
- [X] T010 [US1] `_proponer`: gerencia en un párrafo (riesgos, vacíos por área y causa en lenguaje de negocio, marco NIST CSF 2.0, medidas y pendientes, sin identificadores ni rutas); técnica en apartados (huella completa del encargo, fichas, citas, perfil, controles, vacíos por causa y condiciones por dominio). Verificado por `test_esc1_sc001_mismos_conteos_y_sin_estados`, `test_fr004_sc003_gerencia_sin_identificadores_ni_rutas`
- [X] T011 [US1] Cero riesgos: «no se enunciaron riesgos sobre lo verificado» con la nota de que no es ausencia de problemas; cero vacíos: «no quedan vacíos declarados» (caso borde, FR-006). Verificado por `TestCeroRiesgosYVacios`
- [X] T012 [US1] Vista con «Estado de firma de las entregas del encargo» (US1-3). Verificado por `test_esc3_fr002_sc002_huella_y_estado_de_firma`
- [X] T013 [US1] (previo) Subcomando `frases abrir`. Verificado por `test_frases_cli.py`

---

## Phase 4: User Story 2 - Proponer y corregir (Priority: P2)

### Tests for User Story 2

- [X] T014 [P] [US2] `platform/tests/test_frases_us2.py`: escenarios 1 a 5; FR-007, FR-008, FR-016; SC-006

### Implementation for User Story 2

- [X] T015 [US2] (previo) `corregir` con motivo y autor; rechazo de la corrección que rompe la consistencia. Ampliado: estado por frase, rechazo de valor igual, filtro por línea que conserva los saltos, rechazo de «sin hallazgos» y «todo en orden». Verificado por `test_esc1_correccion_con_historial`, `test_esc3_conteo_que_rompe_la_consistencia_con_dimension`, `test_fr016_red_remitida`
- [X] T016 [US2] (previo) `revisar` y `firmar` desde «revisado» con firmante y justificación; anulación por escritura posterior. Ampliado: `firmar` exige el encargo vigente y sin «origen alterado». Verificado por `test_esc4_firma_y_anulacion`, `test_esc5_frase_vacia_no_se_firma`
- [X] T017 [US2] (previo) Subcomandos `frases corregir|revisar|firmar`. Verificado por `test_frases_cli.py`

---

## Phase 5: User Story 3 - Un dato no consta y ambas frases lo dicen igual (Priority: P3)

### Tests for User Story 3

- [X] T018 [P] [US3] `platform/tests/test_frases_us3.py`: escenarios 1 a 4; SC-008; omitir una causa en la gerencia se rechaza

### Implementation for User Story 3

- [X] T019 [US3] Vocabulario fijo de causas por registro (research D2) y conteo por causa en ambas frases; la técnica nombra el dominio y la condición de cada vacío. Verificado por `test_esc1_compuerta_cerrada_en_ambos_registros`, `test_esc2_solicitud_documental_en_ambos_registros`
- [X] T020 [US3] Vista con una sola sección «Vacíos declarados por frase» (por frase y lo registrado). Verificado por `test_esc4_sc008_resumen_de_vacios_por_frase`

---

## Phase 6: User Story 4 - Verificar y entregar a S09 (Priority: P3)

### Tests for User Story 4

- [X] T021 [P] [US4] `platform/tests/test_frases_us4.py`: escenarios 1 a 4; SC-004, SC-005, SC-009, SC-012; FR-014, FR-015

### Implementation for User Story 4

- [X] T022 [US4] `contar(texto, frase)` y `_inconsistencias` por dimensión (`riesgos`, `vacios`, `causas`, `dominios`, `controles`, `pendientes`), identificadores en la gerencia y resultado favorable (FR-009). Verificado por `test_esc1_sc005_inconsistencia_por_dimension_y_no_se_entrega`
- [X] T023 [US4] `verificar`: `pasos_origen_alterado` y `marcas` por frase; `codigo` 0, 3 o 4. Verificado por `test_esc3_paso_con_origen_alterado_marca_las_frases`, `test_sc004_byte_alterado_detectado`
- [X] T024 [US4] (previo) `abrir` firmado con encargo cambiado → 4 sin escribir; acciones → 4. Verificado por `test_esc2_sc012_firmado_y_encargo_cambiado_codigo_4`
- [X] T025 [US4] `entregar`: forma previa más `integro`, `marcas`, `pasos_origen_alterado`; con inconsistencias, código 3. Verificado por `test_esc4_fr013_sc009_entrega_completa`
- [X] T026 [US4] Subcomando `frases verificar` devuelve el código de `verificar`; `entregar` 3 con inconsistencias. Verificado por `test_frases_cli.py`

---

## Phase 7: Polish

- [X] T027 [P] `platform/tests/test_frases_cli.py`: códigos 0, 1, 2, 3 y 4
- [X] T028 Correr la suite completa; reportar sin arreglar las fallas ajenas
- [X] T029 [P] Documentar `frases` en `platform/README.md` (solo su sección)
- [X] T030 Regenerar el producto real sin firmar (`python -m c4a frases abrir --raiz ..`); comprobar SC-003 y SC-010; conteos en Notes
- [ ] T031 Acción humana: SC-011, un lector de gerencia y uno técnico leen su frase sin ayuda; registrar en `checklists/requirements.md` → Humanas
- [X] T032 Acción humana: el auditor corrige, revisa y firma las frases reales con `frases firmar` (FR-008). La herramienta no lo hace por él — **Hecho 2026-11-02 por el auditor Cristóbal Herrera** (firmó con la justificación «Revisado sin evidencia aportada; todo queda no consta»; la cadena verifica).

---

## Dependencies & Execution Order

Setup → Foundational → US1 → US2 → US3 → US4 → Polish. S08 depende de la entrega de S07 (campos
`resumen.vacios_por_causa` y `condiciones`). T031 y T032 son humanas y van al final.

## Cobertura

| Requisito | Tareas | Verificación |
|---|---|---|
| FR-001 | T009 | T008 |
| FR-002 | T005, T012 | T008 |
| FR-003 | T010 | T008 |
| FR-004 | T010, T022 | T008, T014 |
| FR-005 | T019 | T008, T018 |
| FR-006 | T011, T015 | T008, T014 |
| FR-007 | T015 | T014 |
| FR-008 | T016 | T014 |
| FR-009 | T022, T023 | T021 |
| FR-010 | T007 | T008 |
| FR-011 | T007 | T008 |
| FR-012 | T007 | T008 |
| FR-013 | T025 | T021 |
| FR-014 | T024 | T021 |
| FR-015 | T016, T024 | T021 |
| FR-016 | T004, T015 | T014 |
| SC-001 | T010 | T008 |
| SC-002 | T005 | T008 |
| SC-003 | T010 | T008, T030 |
| SC-004 | T023 | T021 |
| SC-005 | T022 | T021 |
| SC-006 | T016 | T014 |
| SC-007 | T007 | T008 |
| SC-008 | T019, T020 | T018 |
| SC-009 | T025 | T021 |
| SC-010 | T007 | T008, T030 |
| SC-011 | — | T031 (manual) |
| SC-012 | T024 | T021, T027 |

## Notes

- Desviación de orden: S08 se especificó antes de que S07 convergiera (spec).
- Las tareas humanas (T031, T032) no las marca el agente.
- Línea base (T001, 2026-11-02): `test_frases.py` (11 pruebas) en verde antes de tocar S08; suite completa al cerrar (T028).
- Reconciliación (T002): `frases.py` se adoptó y se ajustó. `entregar` conserva su forma y agrega `integro`, `marcas` y `pasos_origen_alterado`; con inconsistencias abiertas termina en código 3. `origen.firmado` pasa a ser siempre `false` (el encargo no se firma; antes llevaba la integridad, que ahora va en `origen.integro`) y `origen.cadena[sprint]` pasa de `{firmado: <estado>}` a `{firmado: bool, estado}`. `conteos` agrega `causas` y `dominios`. Nueva función pública `contar(texto, frase, motivos)`.
- Pruebas nuevas: `test_frases_us1.py` (12), `test_frases_us2.py` (7), `test_frases_us3.py` (5), `test_frases_us4.py` (7), `test_frases_cli.py` (1) = 32; `test_frases.py` (11) se retiró.
- T028 (2026-11-02): suite completa → 588 pruebas, OK; tras el último ajuste de `contar`, `test_frases*`, `test_borrador*` y `test_cierre*` en verde.
- T030 (2026-11-02): `python -m c4a frases abrir --raiz ..` sobre el encargo regenerado → 0 riesgos («no se enunciaron riesgos sobre lo verificado»), 8 vacíos en 8 áreas/dominios (5 compuerta cerrada / pendientes de autorización, 1 solicitud documental / pendiente de documentación, 2 sin evidencia), 0 controles, 0 pendientes; `frases verificar` → sin firma, 0 inconsistencias (código 0). SC-003: búsqueda limpia sobre `04_informe/frases_s08*` y `frase-*.md`; la gerencia sin identificadores de controles. Sin firma: la firma es T032 (humana).
- Convergencia (2026-11-02): FR-001 a FR-016 y SC-001 a SC-012 cubiertos, salvo SC-011 (manual, T031). Sin tareas nuevas abiertas.
