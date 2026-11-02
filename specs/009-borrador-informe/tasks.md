---

description: "Lista de tareas de S09 — El borrador"
---

# Tasks: S09 — El borrador

**Input**: documentos de diseño de `specs/009-borrador-informe/`

**Prerequisites**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md),
[data-model.md](data-model.md), [contracts/](contracts/), [quickstart.md](quickstart.md)

**Tests**: se piden. Insumos **sintéticos rotulados** («FIXTURE SINTÉTICO — no es el ejercicio»,
principio III); demuestran la herramienta, no auditan el objetivo.

**Organization**: por historia (US1 a US4), en orden de prioridad.

**Desviación declarada**: S09 se especificó antes de que S08 convergiera (spec) y se implementa
mientras otra sesión rehace S07/S08. Las tareas dependen solo de la API pública de
`frases.entregar` y `encargo.entregar`.

**Archivos ajenos**: no se modifican `frases.py`, `encargo.py`, `perfil.py`, `lista.py`, `cita.py`
ni sus pruebas. En `cli.py` y `platform/README.md` solo se tocan las secciones de borrador.

## Format: `[ID] [P?] [Story] Description`

## Path Conventions

Código: `platform/c4a/` · Pruebas: `platform/tests/` · Producto: `04_informe/borrador_s09.*`,
`04_informe/borrador-informe-cierre.md`.

---

## Phase 1: Setup

- [X] T001 Correr la suite completa desde `platform/` y registrar la línea base en Notes
- [X] T002 Reconciliar `platform/c4a/borrador.py` existente con FR-001 a FR-016 y decidir adoptar o reescribir; registrar la decisión en Notes (`research.md` D1: reescribir sobre la misma API)
- [X] T003 [P] Confirmar `.gitattributes` con `04_informe/borrador_s09.* text eol=lf` y `04_informe/borrador-informe-cierre.md text eol=lf` (ya presente)

---

## Phase 2: Foundational

- [X] T004 En `platform/c4a/borrador.py`, constantes y `BorradorError(mensaje, codigo)` con códigos 1–4; `SECCIONES`, `TITULOS`, `TIPOS_ENLACE`, `CADENA` (S01–S08) y rutas de `data-model.md` (verificado por `test_borrador_us1.test_contrato_json_canonico_contra_esquema`)
- [X] T005 `cargar`, `_escribir` y `_guardar` con `alcance.serializar`; `_guardar` único punto de escritura de las acciones y anula la firma (`test_borrador_us2.test_esc4_firma_con_huella_de_los_bytes_y_anulacion_posterior`)
- [X] T006 Filtros: `_texto_libre` (motivos, autores, títulos) y `texto_seccion` (conserva saltos y comillas, enmascara nombres de marco, remite direcciones de red) (`test_borrador_us2.test_fr016_…`)
- [X] T007 Contexto de origen: `_exigir_frases`, `_origen` (huella de contenido de la entrega de S08, research D3), `_cadena` (S01–S08 con estado de firma y entregas intermedias cambiadas) (`test_borrador_us1.test_sc002_…`, `test_esc3_fr002_…`)
- [X] T008 [P] `platform/tests/borrador_fixtures.py` rotulado: `construir` (3 riesgos, 2 vacíos, evidencias copiadas, archivos previos de `04_informe/`), `construir_sin_riesgos`, `alterar`, `huellas`, `cambiar_frases`
- [X] T009 `_ensamblar`: seis secciones con `origenes`, `no_consta` y enlaces por afirmación (`data-model.md`)
- [X] T010 `vista`/`escribir_vista`: `borrador-informe-cierre.md` con cadena, secciones, tabla de enlaces e historial, sin extractos de evidencia (`test_borrador_us1.test_fr012_…`)

---

## Phase 3: User Story 1 - Abrir el borrador sin las frases (P1) 🎯 MVP

**Independent Test**: con R riesgos y V vacíos, todas las secciones con su huella, cero estados de
cumplimiento y archivos previos de `04_informe/` intactos.

- [X] T011 [P] [US1] `platform/tests/test_borrador_us1.py`: escenarios 1–4; SC-001, SC-002, SC-007, SC-008; FR-001, FR-002, FR-003, FR-012; esquema del JSON; caso borde de entrega intermedia cambiada (11 pruebas)
- [X] T012 [US1] `abrir(raiz, fecha=None, autor=None, motivo=None)`: código 2 sin S08 o con S08 retenida; código 4 con una entrega intermedia cambiada; conserva el historial; aviso si cambiaron las frases (`test_borrador_us1`)
- [X] T013 [US1] Sección «borrador» de `platform/c4a/cli.py`: `abrir` con `--fecha`, `--autor`, `--motivo` (`test_borrador_cli`)

---

## Phase 4: User Story 2 - La herramienta propone y el auditor corrige (P2)

**Independent Test**: corregir con motivo queda en el historial; una contradicción se rechaza con
la huella que la decide; firmar solo desde «revisado».

- [X] T014 [P] [US2] `platform/tests/test_borrador_us2.py`: escenarios 1–5; SC-006, SC-007, SC-010; FR-006, FR-007, FR-008, FR-016; aportes; reordenar el desarrollo (14 pruebas)
- [X] T015 [US2] `anclas` y `contradicciones` (research D4) y `_inventados` (responsables y fechas, FR-006)
- [X] T016 [US2] `corregir(raiz, seccion, valor, motivo, autor, fecha=None)` sobre secciones y aportes; rechazo con la huella del origen de la sección
- [X] T017 [US2] `agregar(raiz, titulo, valor, motivo, autor, fecha=None)`: sección `aporte-<slug>` del auditor, sin conteos ni responsables o fechas inventados
- [X] T018 [US2] `revisar` y `firmar`: «revisado», seis secciones completas, ninguna marcada ni con origen alterado, ningún enlace roto, frases inmutables (FR-015); firma con huella y conteos
- [X] T019 [US2] CLI `corregir`, `agregar`, `revisar`, `firmar` (`test_borrador_cli.test_codigos_0_y_1_flujo_completo`)

---

## Phase 5: User Story 3 - Una sección sin material se conserva con su «no consta» (P3)

- [X] T020 [P] [US3] `platform/tests/test_borrador_us3.py`: escenarios 1–4; SC-003, SC-005; cero riesgos (5 pruebas)
- [X] T021 [US3] «No consta» con motivo en cada parte sin material (riesgos, funciones del perfil, controles, frases, condiciones) y nunca «sin hallazgos»
- [X] T022 [US3] Resumen único en la sección de vacíos: partes «no consta» con motivo, conteo, secciones con material (`_resumen_no_consta`)

---

## Phase 6: User Story 4 - Verificar el borrador y entregarlo a S10 (P3)

- [X] T023 [P] [US4] `platform/tests/test_borrador_us4.py`: escenarios 1–4; SC-004, SC-009, SC-011, SC-012; FR-009, FR-013, FR-014, FR-015 (10 pruebas)
- [X] T024 [US4] `comprobar_enlace` y `verificar`: producto, S08, cadena, origen por sección, cada enlace con su referencia exacta; códigos 0/3/4
- [X] T025 [US4] `abrir` firmado con origen cambiado → 4 sin escribir; rehacer con `--autor`/`--motivo` (anulación explícita)
- [X] T026 [US4] `entregar`: secciones, enlaces, cadena, conteos, inconsistencias; esquema anterior → 4
- [X] T027 [US4] CLI `verificar` (devuelve el código) y `entregar [--json]`

---

## Phase 7: Polish & Cross-Cutting

- [X] T028 [P] `platform/tests/test_borrador_cli.py`: códigos 0, 1, 2, 3 y 4 de `contracts/cli-borrador.md` (5 pruebas)
- [X] T029 [P] `contracts/borrador_s09.schema.json` y prueba del JSON contra el esquema, sin dependencias externas
- [X] T030 Retirar `platform/tests/test_borrador.py` (API previa; sus casos quedan cubiertos por `test_borrador_us1`–`us4` y `test_borrador_cli`)
- [X] T031 [P] Documentar el subcomando en `platform/README.md` (solo la viñeta de borrador)
- [X] T032 Correr la suite completa; si una prueba ajena falla, reportarla sin arreglarla (ver Notes)
- [X] T033 Intentar el producto real con `borrador abrir --raiz ..`; comprobar SC-003 y SC-008 si escribe (ver Notes)
- [X] T034 [P] Registrar en `quickstart.md` el resultado de la validación
- [X] T035 Acción humana: el auditor revisa el borrador real contra las entregas de origen (muestreo de secciones) y lo registra en Notes — **Hecho 2026-11-02**: el auditor Cristóbal Herrera declaró «revisado sin evidencia aportada; todo queda no consta» y firmó el borrador.
- [X] T036 Acción humana: el auditor corrige, revisa y firma el borrador real con `borrador firmar --motivo` (FR-008). La herramienta no lo hace por él — **Hecho 2026-11-02 por el auditor Cristóbal Herrera** (firmó con la justificación «Revisado sin evidencia aportada; todo queda no consta»; la cadena verifica).

---

## Phase 8: Convergencia (2026-11-02)

- [X] T037 FR-001: si S08 retiene su entrega (`FrasesError`), `abrir` termina en 2 con el mensaje de S08 (encontrado al correr el producto real)
- [X] T038 FR-013: `entregar` rechaza con 4 un `borrador_s09.json` del esquema anterior (sin `cadena`/`enlaces`), en vez de fallar con un error interno (encontrado al probar `cierre abrir` real)
- [X] T039 Reconciliar `checklists/borrador.md` CHK006, CHK008 y CHK012 con el plan (decisiones 3, 4 y 6)
- [X] T041 [US4] Caso borde «referencia sin copia»: se declara con `NOTA_SIN_COPIA`, no cuenta como rota si el original no está a la vista y sí si está y no corresponde (`test_borrador_us4.test_edge_referencia_sin_copia_…`)
- [X] T040 Dependencia externa: regenerar el producto real cuando la sesión de S07/S08 deje una entrega de S08 consistente (`frases verificar` en 0); luego `borrador abrir --raiz ..` y SC-003/SC-008 sobre el producto real

---

## Dependencies & Execution Order

Setup → Foundational → US1 → US2 → US3 → US4 → Polish → Convergencia. T002 bloquea T004. US2
depende de US1 (`_cargar_vigente`); US4 de US2 (`firmar`). T035–T036 y T040 quedan al final.

## Cobertura

| Requisito | Tareas | Verificación |
|---|---|---|
| FR-001 | T007, T012, T037 | T011, T028 |
| FR-002 | T007 | T011 |
| FR-003 | T009 | T011 |
| FR-004 | T009 | T011 |
| FR-005 | T021, T022 | T020 |
| FR-006 | T015, T017 | T014, T020 |
| FR-007 | T015–T017 | T014 |
| FR-008 | T018 | T014 |
| FR-009 | T024 | T023 |
| FR-010 | T005 | T011, T014 |
| FR-011 | T005, T010 | T011 |
| FR-012 | T010 | T011 |
| FR-013 | T026, T038 | T023 |
| FR-014 | T012, T025 | T023, T028 |
| FR-015 | T018 | T023 |
| FR-016 | T006 | T014, T020 |
| SC-001 | T009, T012 | T011 |
| SC-002 | T007, T009 | T011 |
| SC-003 | T006, T021 | T020 |
| SC-004 | T024 | T023 |
| SC-005 | T021, T022 | T020 |
| SC-006 | T018 | T014 |
| SC-007 | T005 | T011, T014 |
| SC-008 | T005 | T011 |
| SC-009 | T026 | T023 |
| SC-010 | T015, T016 | T014 |
| SC-011 | T024 | T023 |
| SC-012 | T025, T018 | T023, T028 |

## Notes

- Línea base (T001, 2026-11-02): suite completa → 405 pruebas, OK.
- T002 (2026-11-02): **reescribir sobre la misma API**. El código previo no cubría FR-002 (S07/S08),
  FR-006 (responsables y plazos), FR-007 (aportes, contradicción general), FR-009 (evidencias,
  origen por sección), FR-015 en `firmar` ni FR-016 (su filtro aplanaba el texto y quitaba las
  comillas del anexo). Ver `research.md` D1.
- API pública ampliada: `abrir(raiz, fecha, autor=None, motivo=None)`, `agregar`, `texto_seccion`,
  `anclas`, `contradicciones`, `comprobar_enlace`; JSON con `cadena`, `enlaces`, `conteos`;
  `verificar` con `codigo`, `cadena_alteradas`, `secciones_alteradas`, `enlaces_rotos`;
  `entregar` con `huella`, `cadena`, `enlaces`, `conteos`, `inconsistencias`.
- Pruebas nuevas (`test_borrador_us1` 11, `us2` 14, `us3` 5, `us4` 11, `cli` 5; 46 en total).
  `test_borrador.py` retirado.
- T033 / T040 (2026-11-02): `python -m c4a borrador abrir --raiz ..` termina en **2** sin escribir:
  `frases.entregar` real rechaza la entrega («las dos frases no dicen lo mismo»; `frases verificar`
  → «sin firma con inconsistencia entre frases y con origen cambiado», código 3). Es producto de
  S08 en reconstrucción por otra sesión; no se regeneró por respeto a ese trabajo. El
  `04_informe/borrador_s09.json` real sigue siendo el del esquema anterior, sin firmar.
- T040 (2026-11-02, tras la suite): la sesión de S07/S08 dejó su cadena consistente. `borrador abrir --raiz ..`
  → 0: 6 secciones, 5 partes «no consta», 27 enlaces, estado «borrador» (sin firmar); `borrador verificar`
  → 0. SC-003: cero estados de cumplimiento, direcciones de red, puertos, comandos o credenciales en
  `borrador_s09.json` y `borrador-informe-cierre.md` (la única coincidencia `:12` es una marca de hora).
  SC-008: `informe_tecnico.md`, `PLANTILLA_CIERRE_C4A.md` y `plan_remediacion.md` con huella idéntica.
- Suite completa final (T032): 589 pruebas, OK (384 s). Ninguna prueba ajena falla.
- Ninguna firma la hizo el agente. T035 y T036 (humanas) quedan abiertas.
