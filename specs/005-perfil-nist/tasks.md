---

description: "Lista de tareas de S05 — El perfil"
---

# Tasks: S05 — El perfil

**Input**: documentos de diseño de `specs/005-perfil-nist/`

**Prerequisites**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md),
[data-model.md](data-model.md), [contracts/](contracts/), [quickstart.md](quickstart.md),
[checklists/perfil.md](checklists/perfil.md)

**Tests**: se piden. Una prueba por historia y los criterios SC-001 a SC-013, con insumos **sintéticos,
rotulados como tales** (principio III): demuestran la herramienta, no auditan el objetivo.

**Organization**: por historia (US1 a US4), en orden de prioridad.

**Desviación declarada**: el código de `perfil.py` existía antes de este plan (plan → «Estado del
repositorio»). Cada tarea se comparó contra ese código: se marca `[X]` solo si quedó implementada **y**
probada, con la prueba que la verifica.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: paralelizable (otro archivo, sin dependencias pendientes) · **[Story]**: US1 a US4

## Path Conventions

- Código: `platform/c4a/perfil.py`, sección `perfil` de `platform/c4a/cli.py` · Pruebas: `platform/tests/`
  · Producto: `03_hallazgos/perfil_s05.*`, `03_hallazgos/perfil-<funcion>.md`
- Pruebas desde `platform/`: `python -m unittest discover -s tests -p "test_*.py"`.

---

## Phase 1: Setup

- [X] T001 Correr la suite completa y registrar la línea base en Notes
- [X] T002 Reconciliar `platform/c4a/perfil.py` existente contra FR-001 a FR-016 y `contracts/cli-perfil.md`; decidir adoptar o reescribir (research D1: **adoptar y ajustar**)
- [X] T003 [P] Comprobar que `.gitattributes` cubre `03_hallazgos/perfil_s05.*` y `03_hallazgos/perfil-*.md` con `eol=lf` (principio III) — verificado en Notes

## Phase 2: Foundational

- [X] T004 En `perfil.py`: `PerfilError(mensaje, codigo)`, constantes (`FUNCIONES`, `FUNCIONES_DOCUMENTALES`, `EVENTOS`, `MARCAS`, `CLAVES_CANONICAS`), rutas y `ruta_ficha` — verificado por `test_perfil_us1.TestEsquema`
- [X] T005 `cargar`, `_validar_forma`, `_escribir` y `_guardar` como único punto de escritura; `_guardar` anula la firma previa — `test_perfil_us2.TestFirmar.test_esc3_firma_con_huella_y_anulacion`
- [X] T006 `_contexto(raiz)`: exige `citas_s04.json` (código 2) y calcula `sha256` y `entrega_sha256` — `test_perfil_us1.test_esc2_fr001…`, `test_esc3_fr002_sc002…`
- [X] T007 [P] Reescribir `platform/tests/perfil_fixtures.py` rotulado «FIXTURE SINTÉTICO — no es el ejercicio», con variantes `compuerta_cerrada`, `nist`, `cita_firmada`, `cita_json=False` y ayudas `completar_y_firmar`, `cambiar_cita`, `alterar`
- [X] T008 `_riesgos_s03(raiz)`: dominio y hecho de origen desde `enunciado.entregar`, sin romper si falta (research D7) — `test_perfil_us1.test_esc1_sc001…` (hecho `H-…`)
- [X] T009 `_derivar(entrega, historial, s03)`: seis secciones, historial reaplicado en orden, nada se borra — `test_perfil_us1`, `test_perfil_us2`
- [X] T010 `vista` y `escribir_vista` con vista y seis fichas en castellano, con la huella de la cita de origen en cada una — `test_perfil_us1.test_fr012…`, `test_esc3_fr002_sc002…`

## Phase 3: User Story 1 — Abrir el perfil sin cita (P1) 🎯 MVP

- [X] T011 [P] [US1] `platform/tests/test_perfil_us1.py`: escenarios 1–4, SC-001, SC-002, SC-003, SC-007, SC-010, FR-012, esquema del contrato
- [X] T012 [US1] `abrir(raiz, fecha=None)`: deriva, conserva historial, escribe; `fecha` solo en eventos — `test_sc007_fr010_determinismo`
- [X] T013 [US1] `_citas_excluidas`: citas de S04 descartadas, con evidencia alterada o riesgo no vigente quedan fuera con su marca y aviso (US1 escenario 4) — `test_esc4_cita_descartada_o_alterada_no_se_asigna`
- [X] T014 [US1] Aviso «cita no firmada» y declaración de firma en vista y fichas (FR-002) — `test_esc3_cita_no_firmada_se_declara`
- [X] T015 [US1] `cli.py`: `perfil abrir [--fecha] [--raiz]` — `test_perfil_cli.test_flujo_completo_codigos_0_y_1`

## Phase 4: User Story 2 — La herramienta propone la función y el auditor corrige (P2)

- [X] T016 [P] [US2] `platform/tests/test_perfil_us2.py`: escenarios 1–5, FR-005, FR-007, FR-008, SC-006
- [X] T017 [US2] `_proponer_funciones`: NIST CSF 2.0 por prefijo (varias funciones), si no términos de dominio + condición + segmentos «» del fundamento; fundamento con resultado técnico (research D2) — `test_perfil_us1.test_fr005_propuesta…`, `test_fr005_nist_informa_mas_de_una_funcion`
- [X] T018 [US2] `corregir(raiz, funcion, campo, valor, motivo, autor, fecha)`: solo `sintesis`; filtro de textos de S02; sección «revisado»; `sintesis_por: auditor` — `test_fr007_corregir_sintesis_registra_y_revisa`, `test_esc2_sin_motivo_o_con_estado_se_rechaza`
- [X] T019 [US2] `reasignar` (mover o «no asignado») y `agregar_funcion` (función adicional) con valor anterior y nuevo; ambas secciones afectadas pasan a «revisado» con la corrección — `test_esc1_mover_con_historial_completo`, `test_fr005_funcion_adicional`, `test_esc5_no_asignado_declarado`
- [X] T020 [US2] `revisar` y `firmar`: firmar exige «revisado», firmante, justificación, origen sin cambios y las seis síntesis del auditor; firma con huella y conteos y nota de compuerta — `test_esc3…`, `test_esc4_sintesis_faltante_o_borrador_de_herramienta`, `test_fr008_sc006_reglas_de_firma`
- [X] T021 [US2] `cli.py`: `perfil corregir`, `asignar [--funcion] [--adicional]`, `revisar`, `firmar` — `test_perfil_cli`

## Phase 5: User Story 3 — Una función sin material no es un cumplimiento (P3)

- [X] T022 [P] [US3] `platform/tests/test_perfil_us3.py`: escenarios 1–4, SC-003, SC-008 (automática), SC-011, cero citas
- [X] T023 [US3] `no_consta` por sección con los motivos heredados, o «sin riesgos citados…»; nota documental en Gobernar, Responder y Recuperar (research D5) — `test_esc1_compuerta_cerrada_heredada`, `test_esc2_funcion_documental_lleva_la_nota`, `test_sc011…`
- [X] T024 [US3] `falta` por sección: síntesis pendiente, «no consta», marco o identificador por confirmar, vacíos, evidencias sin copia — `test_falta_referencia_sin_copia`, `test_identificador_pendiente_en_lo_que_falta`
- [X] T025 [US3] Vista: una sola sección «Funciones «no consta» (N)» con su tabla y el resumen «X con material · N «no consta»»; nota fija de que «no consta» no es evaluación — `test_esc4_sc008…`, `test_borde_cero_citas_seis_no_consta`

## Phase 6: User Story 4 — Verificar y entregar a S06 (P3)

- [X] T026 [P] [US4] `platform/tests/test_perfil_us4.py`: escenarios 1–4, SC-004, SC-005, SC-009, SC-013, FR-014, FR-015
- [X] T027 [US4] `verificar(raiz)`: huella vs firma, origen (archivo y entrega), evidencias con `registro._evidencias_alteradas`; `riesgos_alterados`, `riesgos_no_vigentes`, marcas por sección, `estado_informado`, `codigo` 0/3/4 — `TestVerificar`
- [X] T028 [US4] `abrir` con origen cambiado: aviso; firmado → código 4 sin escribir — `test_esc2_sc013…`, `test_fr014_sin_firma_abrir_avisa_y_actualiza`
- [X] T029 [US4] `_cargar_vigente` en todas las acciones del auditor, incluida `firmar` (FR-015) — `test_esc2_sc013…`
- [X] T030 [US4] `entregar(raiz)`: seis secciones con riesgos vigentes (excluye no vigentes y alterados), vacíos, evidencias usadas, marcas, `contados`, `firmado`; solo se agregan campos — `TestEntregar`, `test_esc1_sc005_evidencia_alterada`
- [X] T031 [US4] `cli.py`: `perfil verificar` (0/3/4) y `perfil entregar [--json]` — `test_perfil_cli.test_codigo_3_huella`, `test_codigo_4_cita_cambiada`

## Phase 7: Polish & Cross-Cutting Concerns

- [X] T032 [P] `platform/tests/test_perfil_cli.py`: códigos 0, 1, 2, 3 y 4 del contrato
- [X] T033 Retirar `platform/tests/test_perfil.py` (sustituido por las pruebas por historia)
- [X] T034 Correr la suite completa; registrar el resultado y las fallas ajenas en Notes
- [X] T035 [P] Documentar `perfil` en `platform/README.md` (uso, archivos, `asignar --adicional`, firma no abre la compuerta, «no consta» no es cumplimiento)
- [X] T036 [P] Registrar la validación en `quickstart.md`
- [X] T037 Regenerar el producto real sin firmar (`python -m c4a perfil abrir --raiz ..`), comprobar SC-003 y SC-010 y registrar conteos en Notes
- [ ] T038 Acción humana: el auditor mide SC-008 (minutos para identificar todo lo que falta en `03_hallazgos/perfil_s05.md`) y un tercero hace el recorrido de SC-012; ambos en `checklists/perfil.md` → Notes
- [X] T039 Acción humana: el auditor completa las seis síntesis reales, revisa las asignaciones, revisa y firma con `perfil firmar` (FR-008). La herramienta no lo hace por él — **Hecho 2026-11-02 por el auditor Cristóbal Herrera** (firmó con la justificación «Revisado sin evidencia aportada; todo queda no consta»; la cadena verifica).

## Phase 8: Convergencia (2026-11-02)

- [X] T040 Pasada de convergencia spec ↔ código: FR-001 a FR-016 y SC-001 a SC-013 (tabla de cobertura). Brechas encontradas y construidas: T013, T017, T019 (valor anterior y función adicional), T020 (síntesis del auditor y `_cargar_vigente` en firmar), T023–T024, T027, T030; se cubrió además el borde «cero citas»

---

## Dependencies & Execution Order

Setup (T001–T003) → Foundational (T004–T010) → US1 → US2 → US3 → US4 → Polish (T032–T039) → Convergencia (T040).
T002 bloquea T004. US3 y US4 dependen de US2 (`_cargar_vigente`, `estado_efectivo`). T038 y T039 son humanas
y van al final (T039 depende de T037).

### Parallel Opportunities

T003 con T001–T002; T007 con T004–T006; T011, T016, T022, T026 entre sí; T032, T035, T036 entre sí.

## Implementation Strategy

MVP = fases 1–3 (US1). Luego US2 → US3 → US4, con la suite completa al cerrar cada historia.

## Cobertura

| Requisito | Tareas | Verificación |
|---|---|---|
| FR-001 | T006, T012 | T011, T032 |
| FR-002 | T006, T010, T014 | T011 |
| FR-003 | T009 | T011 |
| FR-004 | T004, T009, T024 | T011 (esquema) |
| FR-005 | T017, T019 | T011, T016 |
| FR-006 | T023, T025 | T011, T022 |
| FR-007 | T018, T019 | T016 |
| FR-008 | T020 | T016, T032 |
| FR-009 | T027 | T026, T032 |
| FR-010 | T009, T012 | T011 |
| FR-011 | T010 | T011 (SC-010) |
| FR-012 | T010 | T011 |
| FR-013 | T030 | T026 |
| FR-014 | T028 | T026, T032 |
| FR-015 | T029 | T026 |
| FR-016 | T018 | T011 (búsqueda limpia), T016 |
| SC-001 | T012 | T011 |
| SC-002 | T010, T014 | T011 |
| SC-003 | T025 | T011, T022 |
| SC-004 | T027 | T026, T032 |
| SC-005 | T027, T030 | T026 |
| SC-006 | T020 | T016 |
| SC-007 | T009, T012 | T011 |
| SC-008 | T025 | T022 (automática), T038 (manual) |
| SC-009 | T030 | T026 |
| SC-010 | T010 | T011 |
| SC-011 | T023 | T022 |
| SC-012 | T010 | T038 (manual) |
| SC-013 | T028, T029 | T026, T032 |

## Notes

- Línea base (T001, 2026-11-02): antes de tocar S05 la suite tenía `test_perfil.py` (11 pruebas) en verde.
  Suite completa tras S05 (T034): primera corrida 447 pruebas con 8 errores ajenos en `test_borrador` y
  `test_cierre` (`KeyError 'huella_origen'`/`'cadena'`, trabajo en curso de otra sesión en S09/S10); corrida final
  tras S05 y S06: **587 pruebas, OK**.
- T002 (2026-11-02): **adoptar y ajustar** (research D1). Brechas del código previo: síntesis de la
  herramienta aceptada como completa al firmar; `firmar` sin `_cargar_vigente`; reasignación con `anterior:
  None`; sin función adicional; `entregar` no excluía riesgos con evidencia alterada; `verificar` sin marcas
  por sección ni código 4; fichas sin huella de origen, «falta», evidencias ni marcas; propuesta sesgada por
  palabras de plantilla del fundamento de S04 («riesgo», «cumplimiento»).
- T003: `.gitattributes` ya tiene `03_hallazgos/perfil_s05.* text eol=lf` y `03_hallazgos/perfil-*.md text eol=lf`.
- API: la forma pública de `perfil.entregar()` y `perfil.cargar()` se conserva; solo se **agregaron** campos
  (`contracts/cli-perfil.md` → Ajustes). `perfil.reasignar` mantiene su firma; `perfil.agregar_funcion` es
  nueva. Consumidores (`lista`, `encargo`, `borrador`, `cierre`) no necesitan cambios.
- Pruebas nuevas: `test_perfil_us1.py` (12), `test_perfil_us2.py` (9), `test_perfil_us3.py` (8),
  `test_perfil_us4.py` (8), `test_perfil_cli.py` (5) = 42, todas en verde. `test_perfil.py`
  retirado.
- T037 (producto real, 2026-11-02, sin firmar): `python -m c4a perfil abrir --raiz ..` → 6 funciones, 0 con
  material, 6 «no consta» (la cita real trae 0 citas vigentes), 8 vacíos: Gobernar 1, Identificar 3, Proteger 2 y
  2 sin función derivable; 0 sin asignar; 0 citas excluidas; aviso «cita no firmada»; `perfil verificar` 0.
  Búsqueda SC-003: cero estados de cumplimiento, direcciones, comandos, credenciales y «sin hallazgos» (las horas
  ISO del historial son el único falso positivo del patrón amplio de puerto, como en S04). SC-010: solo cambian
  archivos `perfil*`.
- Las tareas humanas (T038, T039) no las marca el agente.
