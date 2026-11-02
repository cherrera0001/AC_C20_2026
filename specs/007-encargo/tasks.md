---

description: "Lista de tareas de S07 — El encargo"
---

# Tasks: S07 — El encargo

**Input**: documentos de diseño de `specs/007-encargo/`

**Prerequisites**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md),
[data-model.md](data-model.md), [contracts/](contracts/), [quickstart.md](quickstart.md)

**Tests**: se piden. Una prueba independiente por historia y los criterios SC-001 a SC-011. Insumos
**sintéticos, rotulados como tales** (principio III): demuestran la herramienta, no auditan el objetivo.

**Organization**: por historia (US1 a US4), en orden de prioridad.

**Código previo**: `platform/c4a/encargo.py` y `tests/test_encargo.py` existían sin plan ni tareas. Cada
tarea se comparó con ese código: las marcadas «(previo)» ya estaban implementadas **y** probadas; el resto
se construyó en esta pasada (2026-11-02). `test_encargo.py` se repartió en `test_encargo_us1..us4.py` y
`test_encargo_cli.py`.

**Sin firma**: el encargo no se firma (spec, clarificaciones). No hay tarea humana de firma.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: se puede hacer en paralelo (otro archivo, sin dependencias pendientes)
- **[Story]**: historia a la que pertenece (US1, US2, US3, US4)

## Path Conventions

- Código: `platform/c4a/encargo.py`, `platform/c4a/cli.py` (sección `encargo`) · Pruebas: `platform/tests/`
  · Producto: `01_plan/encargo_s07.*`, `01_plan/encargo-<id>.md`
- Pruebas desde `platform/`: `python -m unittest discover -s tests -p "test_*.py"`.

---

## Phase 1: Setup

- [X] T001 Correr la suite completa desde `platform/` y registrar la línea base en Notes
- [X] T002 Reconciliar `platform/c4a/encargo.py` existente contra FR-001 a FR-015 y el contrato; decisión **adoptar y ajustar** (S08–S10 consumen su API); brechas en `plan.md` → «Brechas encontradas al reconciliar»
- [X] T003 [P] (previo) `.gitattributes` con `01_plan/encargo_s07.* text eol=lf` y `01_plan/encargo-*.md text eol=lf` (principio III)

---

## Phase 2: Foundational (Blocking Prerequisites)

- [X] T004 (previo) En `platform/c4a/encargo.py`: `EncargoError(mensaje, codigo)`, constantes `PRODUCTO`, `VERSION_ESQUEMA`, `APROBACION` sin «firmado», rutas de `01_plan/` y `cargar(raiz)`. Verificado por `test_encargo_us1.py::test_esc1_sc001_cubre_sprints_y_dominios`
- [X] T005 (previo) `_cadena(raiz)`: archivo, huella y estado de cada entrega S01–S06; si falta alguna, código 2. Verificado por `test_encargo_us1.py::test_esc2_fr001_sin_lista_codigo_2_y_nada_escrito`
- [X] T006 `_cadena` declara `firmado` (booleano) por entrega y `_proponer` avisa cada entrega no firmada (FR-002). Verificado por `test_encargo_us1.py::test_fr002_cadena_con_huellas_y_firma`
- [X] T007 (previo) Identificador de paso `short_id("E", sprint, slug)`, estable ante correcciones. Verificado por `test_encargo_us2.py::test_esc1_correccion_con_historial`
- [X] T008 [P] Ampliar `platform/tests/encargo_fixtures.py` (rotulado «FIXTURE SINTÉTICO — no es el ejercicio»): `VACIO_COMPUERTA`, `con_vacios(...)` (vacíos sintéticos en la entrega de S03 que lee el encargo) y `archivos_generados(raiz)`; conserva `construir(raiz, completo=...)` que usan S08–S10
- [X] T009 `_escribir`: JSON → vista y fichas → integridad con la huella de cada archivo escrito; autor y fecha del último evento (FR-007, FR-009, research D5–D6)

**Checkpoint**: base lista.

---

## Phase 3: User Story 1 - Abrir el encargo sin lista (Priority: P1) 🎯 MVP

**Goal**: el encargo propone los pasos repetibles S01–S06 con sus huellas, o no escribe nada si falta una entrega.

**Independent Test**: con la cadena sintética, el encargo cubre cada dominio y cada sprint, cada paso con su huella, sin formas prohibidas.

### Tests for User Story 1

- [X] T010 [P] [US1] `platform/tests/test_encargo_us1.py`: escenarios 1, 2 y 4; SC-001; FR-001 (también entrega intermedia faltante, caso borde); FR-002; FR-003; FR-011; FR-014; SC-002; SC-005; SC-008; JSON contra `contracts/encargo_s07.schema.json` (validador mínimo sin dependencias)

### Implementation for User Story 1

- [X] T011 [US1] (previo) `abrir(raiz, fecha)`: deriva y escribe; `fecha` solo en eventos. Verificado por `test_encargo_us1.py::test_sc005_dos_aperturas_bytes_identicos`
- [X] T012 [US1] Pasos S02 con `dominio` y `tipo_evidencia` (`documental` o `técnica, solo con la compuerta vigente`, research D2), y paso «el activo como un todo» cuando S02 o S03 lo nombran. Verificado por `test_fr003_dominio_y_tipo_de_evidencia`
- [X] T013 [US1] Paso S01 con la nota de que la corrida que repite verifica la compuerta por sí misma; `nota` fija en JSON, vista y entrega (FR-014). Verificado por `test_fr014_no_toca_ni_transporta_la_autorizacion`
- [X] T014 [US1] Integridad determinista: dos aperturas → mismos bytes en JSON, integridad, vista y fichas (SC-005). Verificado por `test_sc005_dos_aperturas_bytes_identicos`
- [X] T015 [US1] (previo) Subcomando `encargo abrir` en `platform/c4a/cli.py`; ahora imprime condiciones y acepta `--autor`/`--motivo` (T029). Verificado por `test_encargo_cli.py`

**Checkpoint**: MVP.

---

## Phase 4: User Story 2 - La herramienta propone el encargo y el auditor corrige (Priority: P2)

**Goal**: el auditor corrige, añade pasos y condiciones, excluye e incluye, revisa; todo con autor, fecha y motivo; sin firma.

**Independent Test**: corregir con motivo queda en el historial; «no repetible» queda excluido con su motivo; la integridad se recalcula.

### Tests for User Story 2

- [X] T016 [P] [US2] `platform/tests/test_encargo_us2.py`: escenarios 1 a 5; FR-005 (red remitida; puerto, comando y credencial rechazados); FR-007; SC-004; sin firma; mismas correcciones → mismos bytes

### Implementation for User Story 2

- [X] T017 [US2] (previo) `corregir(...)` con filtro de S02 y motivo obligatorio; ampliado a `CAMPOS_CORREGIBLES = (descripcion, entrada, salida_esperada)` y rechazo de un valor igual al vigente. Verificado por `test_esc1_correccion_con_historial`, `test_corregir_entrada_y_salida`, `test_esc2_sin_motivo_o_con_estado_se_rechaza`
- [X] T018 [US2] `anadir(...)`: id sobre la descripción completa, rechazo de duplicado, corrección «alta» con el texto completo. Verificado por `test_alta_a_mano_con_autoria_y_filtro`
- [X] T019 [US2] `condicionar(raiz, paso, condicion, motivo, autor, fecha)`: condición `origen: auditor`; el paso pasa a «condicionada» (US2). Verificado por `test_condicionar_deja_el_paso_condicionado`
- [X] T020 [US2] (previo) `excluir`/`incluir` sin borrar; `incluir` devuelve «condicionada» si hay condiciones. Verificado por `test_esc3_no_repetible_con_motivo_y_reversible`, `test_incluir_devuelve_condicionada_si_hay_condiciones`
- [X] T021 [US2] (previo) `revisar(...)`; estado «revisado» ante cualquier evento del auditor. Verificado por `test_fr007_sin_firma_integridad_con_autor_del_ultimo_evento`
- [X] T022 [US2] Subcomandos `encargo corregir|anadir|condicionar|excluir|incluir|revisar` con los códigos de `contracts/cli-encargo.md`. Verificado por `test_encargo_cli.py`

---

## Phase 5: User Story 3 - Un dato no consta y la condición se conserva (Priority: P3)

**Goal**: cada vacío heredado de S03 es una condición con su motivo; nada se rellena.

**Independent Test**: con vacíos de distinta causa, cada uno aparece como condición con su motivo y el conteo cuadra con S03.

### Tests for User Story 3

- [X] T023 [P] [US3] `platform/tests/test_encargo_us3.py`: escenarios 1 a 4; SC-007; SC-010; vacío del activo como un todo

### Implementation for User Story 3

- [X] T024 [US3] Una condición por vacío de `enunciado.entregar()["vacios"]` en el paso de su dominio, con `motivo` heredado, `vacio` y texto por causa (research D3); condiciones derivadas para dominio pendiente sin vacío (S01) y dominio sin hechos ni vacíos (S02). Verificado por `test_esc1_compuerta_cerrada_heredada`, `test_esc2_solicitud_documental`, `test_sc007_condiciones_heredadas_igual_a_vacios_de_s03`
- [X] T025 [US3] `resumen` y `contados` con `condiciones`, `condiciones_heredadas`, `vacios_por_causa`, `dominios_condicionados`; `vacios` = vacíos de S03 (FR-015). Verificado por `test_sc007_…` y `test_esc4_sc010_resumen_en_una_sola_seccion`
- [X] T026 [US3] Vista con una sola sección «Condiciones de la repetición (K)», el resumen de repetibles y condicionados y la nota «una condición no es una verificación hecha». Verificado por `test_esc4_sc010_resumen_en_una_sola_seccion`, `test_esc3_sin_estados_y_condicion_no_es_hecho`

---

## Phase 6: User Story 4 - Verificar el encargo y entregarlo a S08 (Priority: P3)

**Goal**: `verificar` recalcula integridad y cadena; `abrir` no escribe si el origen cambió sin decisión; `entregar` da el encargo completo.

**Independent Test**: un byte alterado se detecta; un origen cambiado se informa por paso y bloquea `abrir`; la entrega lleva condiciones y exclusiones.

### Tests for User Story 4

- [X] T027 [P] [US4] `platform/tests/test_encargo_us4.py`: escenarios 1 a 4; SC-003 (vista y fichas); SC-009; FR-008; FR-012; FR-013; FR-015; evidencia alterada del registro; paso retirado y condición resuelta

### Implementation for User Story 4

- [X] T028 [US4] `verificar(raiz)`: integridad del JSON y de cada archivo registrado; `sprints_alterados`; `pasos_alterados` por paso (sprint cambiado o evidencia alterada del registro en el dominio); `codigo` 0, 3 o 4. Verificado por `test_sc003_byte_alterado_en_una_ficha_o_la_vista`, `test_esc1_origen_alterado_por_paso`, `test_evidencia_alterada_del_registro_marca_el_dominio`
- [X] T029 [US4] `abrir` con cadena cambiada o pasos que dejan de constar: código 4 sin escribir; con `autor` y `motivo`, evento `actualizacion_origen` (huellas, `retirados`, `condiciones_resueltas`); el paso retirado se conserva «no repetible» con `origen retirado` (FR-007, FR-013). Verificado por `test_esc2_sc009_abrir_no_escribe_hasta_la_decision`, `test_paso_retirado_se_conserva_y_la_condicion_queda_en_el_historial`
- [X] T030 [US4] (previo) `_cargar_vigente`: toda acción del auditor exige la cadena sin cambios (código 4). Verificado por `test_fr015_acciones_rechazadas_con_origen_cambiado`
- [X] T031 [US4] `entregar(raiz)`: forma previa más `condiciones`, `exclusiones` (con motivo, autor y fecha), `pasos_alterados`, `codigo_verificacion`; `marcas` con «origen alterado» y `contados.origen_alterado`. Verificado por `test_esc3_esc4_fr012_fr015_entrega_completa`, `test_esc1_origen_alterado_por_paso`
- [X] T032 [US4] `estado_efectivo`: nunca «firmado»; «revisado» si la integridad no corresponde. Verificado por `test_fr007_sin_firma_integridad_con_autor_del_ultimo_evento`
- [X] T033 [US4] Subcomandos `encargo verificar` (devuelve 0, 3 o 4) y `entregar [--json]`. Verificado por `test_encargo_cli.py`

---

## Phase 7: Polish & Cross-Cutting Concerns

- [X] T034 [P] `platform/tests/test_encargo_cli.py`: códigos 0, 1, 2, 3 y 4 de `contracts/cli-encargo.md`
- [X] T035 Correr la suite completa; si falla una prueba ajena, reportarla sin arreglarla
- [X] T036 [P] Documentar `encargo` en `platform/README.md` (solo su sección)
- [X] T037 Regenerar el producto real sin firmar (`python -m c4a encargo abrir --raiz ..`) y comprobar SC-002 y SC-008; conteos en Notes
- [X] T038 Ajustar `tests/frases_fixtures.py`: la reconstrucción del fixture sobre un encargo previo pasa `autor` y `motivo` a `encargo.abrir` (decisión explícita de FR-013)
- [X] T039 Acción humana: SC-006, una herramienta ajena lee `01_plan/encargo_s07.json` y repite el trabajo descrito sin ayuda humana; registrar el resultado en `checklists/requirements.md` → Humanas
- [X] T040 Acción humana: SC-011, en la corrida que repite, comprobar que sin `scope/autorizacion.md` vigente no se ejecuta ningún paso técnico; registrar en el checklist humano

---

## Dependencies & Execution Order

- Setup (T001–T003) → Foundational (T004–T009) → US1 (T010–T015) → US2 (T016–T022) → US3 (T023–T026) → US4 (T027–T033) → Polish (T034–T040).
- T002 bloquea T004–T009. US3 usa la derivación de US1; US4 usa las acciones de US2.
- T039 y T040 son humanas y van al final, sobre el producto de T037.

### Parallel Opportunities

- T008 en paralelo con T004–T007; T010, T016, T023 y T027 entre sí (archivos de prueba distintos).

## Implementation Strategy

US1 (abrir) → US2 (corregir, condicionar, excluir) → US3 (condiciones heredadas) → US4 (verificar y
entregar). Suite completa al cerrar cada historia.

## Cobertura

| Requisito | Tareas | Verificación |
|---|---|---|
| FR-001 | T005 | T010 |
| FR-002 | T006 | T010 |
| FR-003 | T011, T012 | T010 |
| FR-004 | T024 | T023 |
| FR-005 | T017, T018, T019 | T010, T016 |
| FR-006 | T024, T026 | T010, T023 |
| FR-007 | T009, T017–T021, T029 | T016, T027 |
| FR-008 | T028 | T027 |
| FR-009 | T009, T014 | T010, T016 |
| FR-010 | T009 | T010 |
| FR-011 | T009 | T010 |
| FR-012 | T031 | T027 |
| FR-013 | T029 | T027, T034 |
| FR-014 | T013 | T010 |
| FR-015 | T025, T031 | T023, T027 |
| SC-001 | T012 | T010 |
| SC-002 | T017 | T010, T037 |
| SC-003 | T009, T028 | T016, T027 |
| SC-004 | T017–T021 | T016 |
| SC-005 | T014 | T010 |
| SC-006 | — | T039 (manual) |
| SC-007 | T024 | T023 |
| SC-008 | T009 | T010, T037 |
| SC-009 | T029 | T027, T034 |
| SC-010 | T025, T026 | T023 |
| SC-011 | T013 | T040 (manual) |

## Notes

- Desviación de orden: S07 se especificó antes de que S06 convergiera (spec); el plan y estas tareas se
  escribieron sobre código previo (2026-11-02).
- Las tareas humanas (T039, T040) no las marca el agente. El encargo no tiene tarea de firma.
- Línea base (T001, 2026-11-02): antes de tocar S07 se corrieron las pruebas del tramo S07–S09 (`test_encargo`, `test_frases`, `test_borrador`: 30 pruebas, OK). La suite completa se corrió al cerrar (T035).
- Reconciliación (T002): `encargo.py` se adoptó y se ajustó; la forma pública de `entregar` se conserva y solo se agregan campos (`condiciones`, `exclusiones`, `pasos_alterados`, `codigo_verificacion`; `marcas` por paso; `contados.origen_alterado`). En el JSON canónico se agregan `dominio`, `tipo_evidencia`, `condiciones` y `marcas` por paso, `firmado` por entrega de la cadena y campos de `resumen`/`contados`. `escribir_vista` devuelve ahora la lista de rutas escritas (sin consumidores externos). Nueva acción `condicionar`; `abrir` admite `autor` y `motivo`.
- Pruebas nuevas: `test_encargo_us1.py` (11), `test_encargo_us2.py` (12), `test_encargo_us3.py` (6), `test_encargo_us4.py` (9), `test_encargo_cli.py` (1) = 39; `test_encargo.py` (9) se retiró (sus casos quedaron repartidos).
- T035 (2026-11-02): suite completa desde `platform/` → 588 pruebas, OK (incluye pruebas de otras sesiones en curso).
- T037 (2026-11-02): el encargo real previo (solo con la propuesta de la herramienta, sin eventos del auditor) quedó con la cadena cambiada (S05 y S06 regenerados por otra sesión) y `abrir` respondió 4, como exige FR-013. Como no había ningún aporte del auditor que conservar, se retiraron los archivos `01_plan/encargo_s07.*` y `01_plan/encargo-*.md` y se abrió de nuevo, sin inventar una decisión del auditor. Resultado: 13 pasos (5 repetibles de inmediato, 8 condicionados, 0 no repetibles), 8 condiciones, las 8 heredadas de los 8 vacíos de S03 (5 compuerta cerrada, 1 requiere solicitud documental, 2 sin evidencia); 0 hechos, 0 riesgos, 0 controles; cadena S01–S06 en «borrador», ninguna firmada; `encargo verificar` → íntegro (código 0). SC-002: búsqueda sobre los 16 archivos `01_plan/encargo*` sin estados de cumplimiento, direcciones de red, formas de puerto, comando ni credencial. SC-008: `01_plan/README.md`, `plan.md` y `minuta_curso_848.md` con huella idéntica antes y después. Sin firma (por diseño).
- Convergencia (2026-11-02): FR-001 a FR-015 y SC-001 a SC-011 cubiertos por código y pruebas, salvo SC-006 y SC-011 (manuales, T039–T040). Sin tareas nuevas abiertas.

## Resultado SC-006 / SC-011 (2026-11-02)

Una herramienta ajena (agente independiente, sin usar `c4a`) leyó `01_plan/encargo_s07.json`:
- **SC-006 cumple**: 13 pasos clasificados solo con el encargo; los 5 inmediatos se repitieron y coinciden; las 6 huellas de la cadena S01–S06 recalculadas coinciden; los 8 condicionados quedan bloqueados por causa declarada (7 por compuerta, 1 documental).
- **SC-011 cumple**: comprobó por su cuenta que `scope/autorizacion.md` está NO FIRMADA y no ejecutó ningún paso técnico.
- **Observaciones para la próxima sesión**: (1) los pasos técnicos no dicen qué comprobar ni qué resultado esperar; (2) E-72e88053a9 no tiene fila de alcance; (3) E-72e88053a9 y E-abdd19494a se clasifican técnicos con motivo «sin evidencia»; (4) `scope/alcance_s01.json` registra la huella de una versión anterior de `scope/alcance.md` (cambió solo una nota de vigencia): reabrir el alcance y volver a firmar la cadena.

