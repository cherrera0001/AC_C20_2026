---

description: "Lista de tareas de S06 — La lista"
---

# Tasks: S06 — La lista

**Input**: documentos de diseño de `specs/006-lista-cis/`

**Prerequisites**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md),
[data-model.md](data-model.md), [contracts/](contracts/), [quickstart.md](quickstart.md),
[checklists/lista.md](checklists/lista.md)

**Tests**: se piden. Una prueba por historia y SC-001 a SC-013, con insumos **sintéticos, rotulados como
tales** (principio III).

**Organization**: por historia (US1 a US4), en orden de prioridad.

**Desviación declarada**: el código de `lista.py` existía antes de este plan. Cada tarea se comparó contra
ese código; `[X]` solo si quedó implementada **y** probada, con la prueba que la verifica.

## Format: `[ID] [P?] [Story] Description`

## Path Conventions

- Código: `platform/c4a/lista.py`, sección `lista` de `platform/c4a/cli.py`, `platform/c4a/knowledge/controls_cis.json`
  · Pruebas: `platform/tests/` · Producto: `03_hallazgos/lista_s06.*`, `03_hallazgos/lista-<id>.md`

---

## Phase 1: Setup

- [X] T001 Correr la suite y registrar la línea base en Notes
- [X] T002 Reconciliar `lista.py` existente contra FR-001 a FR-016 y `contracts/cli-lista.md` (research D2: adoptar la forma, reescribir la derivación)
- [X] T003 [P] Comprobar `.gitattributes` para `03_hallazgos/lista_s06.*` y `lista-*.md` con `eol=lf` — presentes
- [X] T004 [P] Verificar el catálogo CIS Controls v8.1 contra la fuente oficial del CIS: números y `titulo_en` de los 18 controles; registrar `_fuente` con URL, `_verificado`, `_validar`; control 9 `documental: false` (research D1) — `test_lista_us1.test_esc1_sc001…` (identificadores en el catálogo), `test_catalogos` y suites de S04 en verde

## Phase 2: Foundational

- [X] T005 `ListaError`, constantes (`ESTADOS_CONFIRMACION`, `MARCAS`, `EVENTOS`, `CLAVES_CANONICAS`), rutas y `ruta_ficha` — `test_lista_us1.TestEsquema`
- [X] T006 `cargar`, `_validar_forma`, `_escribir`, `_guardar` (anula firma) — `test_lista_us2.TestFirmar.test_esc3…`
- [X] T007 `_contexto`: exige `perfil_s05.json` (código 2); `sha256` y `entrega_sha256` — `test_esc2_fr001…`, `test_esc3_fr002_sc002…`
- [X] T008 [P] Reescribir `platform/tests/lista_fixtures.py` rotulado «FIXTURE SINTÉTICO — no es el ejercicio» con `incidente_tecnico`, `perfil_firmado`, `aportar_documental`, `cambiar_perfil`, `sacar_hecho`
- [X] T009 En S05: `riesgos[].hecho` y `riesgos[].dominio` (también en `sin_asignar`), para que las anclas sean hechos del inventario (dependencia de FR-003) — `test_perfil_us1.test_esc1_sc001…`
- [X] T010 `_derivar`: historial reaplicado en orden; altas desde el historial; conservación de filas decididas por el auditor — `test_lista_us4.test_esc3_ancla_no_vigente_y_conservacion`
- [X] T011 `vista` y `escribir_vista`: vista y fichas con huella del perfil de origen; retiro de fichas de propuestas que ya no existen — `test_fr012…`, `test_esc3…`

## Phase 3: User Story 1 — Abrir la lista sin perfil (P1) 🎯 MVP

- [X] T012 [P] [US1] `platform/tests/test_lista_us1.py`: escenarios 1–4, SC-001, SC-002, SC-003, SC-007, SC-010, FR-012, esquema, bordes (dos funciones, cero hechos)
- [X] T013 [US1] `_anclas`: hechos de los riesgos vigentes del perfil con su sección; `_proponer` por `terminos` sin palabras genéricas (research D3); una fila por control — `test_esc1_sc001…`, `test_borde_mismo_control…`
- [X] T014 [US1] Vacíos declarados (`vacios`) y `candidatos_alcance` fuera de la selección; aviso con cero hechos (US1 escenario 4, Edge Case) — `test_esc4…`, `test_borde_cero_hechos…`
- [X] T015 [US1] `abrir(raiz, fecha=None)` determinista; avisos de perfil no firmado y de versión del catálogo — `test_sc007_fr010_determinismo`
- [X] T016 [US1] `cli.py`: `lista abrir` — `test_lista_cli`

## Phase 4: User Story 2 — Propuesta y corrección (P2)

- [X] T017 [P] [US2] `platform/tests/test_lista_us2.py`: escenarios 1–5, FR-005, FR-007, FR-008, SC-006
- [X] T018 [US2] `corregir` (justificación), `descartar`, `recuperar` con valor anterior y nuevo; fila «revisado»; nada se borra — `TestDescartarRecuperar`, `test_fr007…`, `test_esc2…`
- [X] T019 [US2] `anadir`: exige justificación y fuente; sin duplicar identificador; confirmación según catálogo (fuera → «pendiente-confirmar»; documental → «pendiente-documental») — `test_alta_manual_*`
- [X] T020 [US2] `revisar`, `firmar` con `_cargar_vigente`, justificación completa y nota de compuerta — `TestFirmar`
- [X] T021 [US2] `cli.py`: `corregir`, `anadir`, `descartar`, `recuperar`, `revisar`, `firmar` — `test_lista_cli`

## Phase 5: User Story 3 — Pendiente documental (P3)

- [X] T022 [P] [US3] `platform/tests/test_lista_us3.py`: escenarios 1–4, SC-003, SC-008 (automática), SC-011
- [X] T023 [US3] `_confirmacion`: documental → «pendiente-documental» con nota, salvo hecho ancla en dominio documental del alcance con evidencia documental (research D4) — `test_esc1…`, `test_sc011…`
- [X] T024 [US3] Evento `actualizacion` de la herramienta cuando la confirmación cambia entre aperturas, una sola vez, sin pasar a «revisado» — `test_esc2_evidencia_documental_actualiza_con_historial`
- [X] T025 [US3] Vista con una sola sección «Pendientes (N)» y el resumen — `test_esc4_sc008…`

## Phase 6: User Story 4 — Verificar y entregar a S07 (P3)

- [X] T026 [P] [US4] `platform/tests/test_lista_us4.py`: escenarios 1–4, SC-004, SC-005, SC-009, SC-013, FR-014, FR-015
- [X] T027 [US4] `verificar`: huella, origen, evidencias de cada fila con `registro._evidencias_alteradas`, anclas no vigentes, marcas por fila, `codigo` 0/3/4 — `TestVerificar`
- [X] T028 [US4] `abrir` con origen cambiado: aviso; firmada → 4 sin escribir; acciones con `_cargar_vigente` — `TestOrigenCambiado`
- [X] T029 [US4] `entregar`: seleccionadas vigentes, con `contados` ampliados; claves previas conservadas — `TestEntregar`, `test_esc1_sc005…`
- [X] T030 [US4] `cli.py`: `verificar` (0/3/4) y `entregar [--json]` — `test_lista_cli`

## Phase 7: Polish

- [X] T031 [P] `platform/tests/test_lista_cli.py`: códigos 0, 1, 2, 3 y 4
- [X] T032 Retirar `platform/tests/test_lista.py` (sustituido)
- [X] T033 Correr la suite completa; registrar resultado y fallas ajenas
- [X] T034 [P] Documentar `lista` en `platform/README.md`
- [X] T035 [P] Registrar la validación en `quickstart.md`
- [X] T036 Regenerar el producto real sin firmar (`perfil abrir` y `lista abrir`), comprobar SC-003/SC-010 y registrar conteos
- [ ] T037 Acción humana: el auditor mide SC-008 en `03_hallazgos/lista_s06.md` y un tercero hace SC-012; registrar en `checklists/lista.md` → Notes
- [X] T038 Acción humana: el auditor revisa los candidatos desde el alcance, añade a mano los que considere aplicables (con justificación y fuente), revisa y firma con `lista firmar` (FR-008) — **Hecho 2026-11-02 por el auditor Cristóbal Herrera** (firmó con la justificación «Revisado sin evidencia aportada; todo queda no consta»; la cadena verifica).

## Phase 8: Convergencia (2026-11-02)

- [X] T039 Pasada de convergencia spec ↔ código: FR-001 a FR-016 y SC-001 a SC-013 (tabla de cobertura). Brechas construidas: anclas en hechos (T013–T014), confirmación documental y su anotación (T023–T024), conservación (T010), `firmar` con origen vigente (T020), evidencias alteradas fuera de la entrega aunque la cita haya salido del perfil (T027), alta de catálogo confirmable (T019), catálogo verificado (T004)

---

## Dependencies & Execution Order

Setup → Foundational (T009 depende de S05) → US1 → US2 → US3 → US4 → Polish → Convergencia. T037–T038 humanas, al final.

## Cobertura

| Requisito | Tareas | Verificación |
|---|---|---|
| FR-001 | T007, T015 | T012, T031 |
| FR-002 | T007, T011 | T012 |
| FR-003 | T009, T013, T014 | T012 |
| FR-004 | T005, T013 | T012 (esquema) |
| FR-005 | T004, T013, T019 | T012, T017 |
| FR-006 | T011, T025 | T012, T022 |
| FR-007 | T010, T018, T019 | T017, T026 |
| FR-008 | T020 | T017, T031 |
| FR-009 | T027 | T026, T031 |
| FR-010 | T010, T015 | T012 |
| FR-011 | T011 | T012 (SC-010) |
| FR-012 | T011 | T012 |
| FR-013 | T029 | T026 |
| FR-014 | T028 | T026, T031 |
| FR-015 | T020, T028 | T026 |
| FR-016 | T018 | T012 (búsqueda limpia), T017 |
| SC-001 | T013 | T012 |
| SC-002 | T011 | T012 |
| SC-003 | T025 | T012, T022 |
| SC-004 | T027 | T026, T031 |
| SC-005 | T027, T029 | T026 |
| SC-006 | T020 | T017 |
| SC-007 | T015 | T012 |
| SC-008 | T025 | T022 (automática), T037 (manual) |
| SC-009 | T029 | T026 |
| SC-010 | T011 | T012 |
| SC-011 | T023 | T022 |
| SC-012 | T011 | T037 (manual) |
| SC-013 | T028 | T026, T031 |

## Notes

- Línea base (T001, 2026-11-02): `test_lista.py` (11 pruebas) en verde antes de tocar S06.
- T033 (2026-11-02): suite completa desde `platform/` → **587 pruebas, OK** (274 s).
- T002: brechas del código previo en `plan.md` → «Estado del repositorio».
- T004: verificación en línea del 2026-11-02 contra la página oficial de CIS Controls v8.1 (18 controles,
  números y títulos en inglés coinciden). Los títulos en castellano, `terminos` y `documental` quedan
  VALIDAR (no son oficiales). No se incluyen salvaguardas: no se pudieron verificar una a una y la spec
  trabaja a nivel control.
- API: forma pública de `lista.entregar()` y `lista.cargar()` conservada; solo se agregan campos
  (`contracts/cli-lista.md` → Ajustes). Cambio de **contenido**: los anclajes de tipo `vacio` ya no existen
  y las filas ancladas solo en vacíos pasan a `candidatos_alcance`.
- Pruebas nuevas: `test_lista_us1.py` (11), `test_lista_us2.py` (11), `test_lista_us3.py` (5),
  `test_lista_us4.py` (7), `test_lista_cli.py` (5) = 39, todas en verde.
- T036 (producto real, 2026-11-02, sin firmar): `perfil abrir` → 6 funciones, 0 con material, 6 «no consta»,
  8 vacíos (Gobernar 1, Identificar 3, Proteger 2, sin función derivable 2), 0 citas excluidas (la cita real no
  trae riesgos vigentes); `perfil verificar` 0. `lista abrir` → 0 filas (sin hechos ancla), 12 candidatos desde
  el alcance (CIS 1, 2, 3, 4, 5, 6, 7, 12, 13, 14, 15, 17; 3 documentales), 8 vacíos declarados, catálogo v8.1
  (18); `lista verificar` 0. Se retiraron las 13 fichas `lista-L-*.md` de la versión anterior (propuestas
  ancladas en vacíos, sin decisión del auditor). Búsqueda SC-003 sobre los 10 archivos de S05/S06: cero
  estados de cumplimiento, direcciones, comandos, credenciales y «sin hallazgos»; las únicas coincidencias del
  patrón amplio de puerto (`:NN`) son horas ISO del historial (mismo falso positivo anotado en S04). SC-010: solo
  cambiaron archivos `perfil*` y `lista*`; los demás cambios de `03_hallazgos/` son de otras sesiones.
- Las tareas humanas (T037, T038) no las marca el agente.
