# Implementation Plan: S07 — El encargo

**Branch**: `007-encargo` (directorio de funcionalidad; no se creó rama git) | **Date**: 2026-11-02 |
**Spec**: [spec.md](spec.md)

**Input**: especificación en `specs/007-encargo/spec.md`.

## Summary

S07 consolida el trabajo de S01–S06 en **el encargo**: los mismos pasos (fijar el alcance, verificar
cada dominio con el tipo de evidencia esperada, enunciar, citar, perfilar y listar) escritos como datos
que otra herramienta puede repetir. Los vacíos heredados de S03 se escriben como **condiciones** de la
repetición, con su motivo. El encargo **no se firma** (spec, clarificaciones): lleva autoría registrada,
historial y una **huella de integridad** de los bytes guardados (JSON, vista y fichas). La herramienta
propone (`abrir`); el auditor corrige, añade pasos y condiciones, excluye o incluye pasos y revisa;
`verificar` recalcula integridad y cadena; `entregar` deja el encargo completo para S08.

## Technical Context

**Language/Version**: Python 3.12+ (se prueba con 3.14), solo biblioteca estándar.
**Primary Dependencies**: `platform/c4a` (`alcance`, `registro`, `enunciado`, `cita`, `perfil`, `lista`,
`util`).
**Storage**: archivos en `01_plan/` (JSON canónico, integridad, vista y fichas Markdown).
**Testing**: `unittest` desde `platform/` (`python -m unittest discover -s tests -p "test_*.py"`).
**Target Platform**: estación del auditor (Windows y WSL); sin red.
**Project Type**: CLI + biblioteca (`python -m c4a encargo …`).
**Performance Goals**: no aplica (decenas de pasos).
**Constraints**: determinismo byte a byte (FR-009); sin red ni `.env`; solo escritura en `01_plan/`.
**Scale/Scope**: un activo, decenas de dominios y vacíos.

## Constitution Check

*GATE: se evalúa antes de la investigación y se revisa después del diseño.*

| Principio | Cómo lo cumple S07 | Estado |
|---|---|---|
| I. La herramienta propone, el auditor firma | La herramienta solo propone pasos; toda corrección, alta, condición, exclusión, inclusión, revisión o actualización de origen exige autor y motivo. El encargo no se firma por diseño de la guía («sin firmar»): no es un dictamen; la decisión que sí se firma es la de cada sprint de origen | ✔ (desviación declarada de la convención de firma, prevista en la spec) |
| II. Separación técnica / riesgo / dictamen | Ningún archivo contiene estados de cumplimiento; las condiciones no se presentan como verificaciones hechas; nota fija «no es una evaluación hecha» | ✔ |
| III. Integridad verificable | Huella SHA-256 de los bytes guardados del JSON, la vista y cada ficha; `verificar` la recalcula y recalcula la huella de cada entrega de origen; un byte alterado se detecta | ✔ |
| IV. Controles con marco, versión e identificador | El encargo no cita controles nuevos: remite a los pasos de S04 y S06, que los citan | ✔ (no aplica directamente) |
| V. Alcance y compuerta | Sin comandos, direcciones de red, puertos ni credenciales: el filtro de S02 en todo texto libre y la remisión fija de red. El encargo no abre ni transporta la autorización (FR-014); la corrida que repite verifica la compuerta por sí misma | ✔ |
| VI. Proceso canónico y ciclo | Cae en `01_plan/` (Planificar); reutiliza `alcance.serializar`, `alcance.limpiar`, `util.short_id` y las entregas S01–S06; las pruebas existentes siguen pasando | ✔ con desviación de orden (spec) |
| VII. Trazabilidad ágil | Las issues de S07 se abren después de `tasks.md` (texto sugerido en el informe del agente; sin escrituras en GitHub) | ✔ |
| VIII. Legibilidad | Código, vista y fichas en castellano; la vista se lee sin la herramienta | ✔ |

**Desviación de compuerta declarada**: S07 se especificó antes de que S06 convergiera (spec). Este plan
se escribe sobre código existente sin plan ni tareas (`platform/c4a/encargo.py`, `tests/test_encargo.py`),
que se reconcilia contra la spec (ver «Reconciliación»).

## Estado del repositorio que este plan reconcilia

| Archivo | Estado observado (2026-11-02) | Tratamiento |
|---|---|---|
| `platform/c4a/encargo.py` | Existe, sin plan ni tareas; cubre abrir, corregir, añadir, excluir, incluir, revisar, verificar y entregar | Se **adopta y ajusta**: la API pública (`entregar`, `cargar`, `ARCHIVO_JSON`, `EncargoError`) la consumen `frases.py` y `borrador.py`; se agregan campos, no se renombran |
| `platform/tests/test_encargo.py`, `encargo_fixtures.py` | 9 pruebas en verde | Se reparten en `test_encargo_us1..us4.py` y `test_encargo_cli.py`; el fixture se conserva (lo usan S08–S10) y se amplía |
| `01_plan/encargo_s07.*`, `01_plan/encargo-*.md` | Producto real generado sin plan | Se regenera sin firmar al final |

## Brechas encontradas al reconciliar (spec ↔ código)

| Requisito | Brecha | Decisión |
|---|---|---|
| FR-004, SC-007, US3 | Las condiciones eran genéricas (un dominio sin hechos) y no heredaban el motivo de los vacíos de S03 | Una condición por vacío heredado, con su motivo y su texto según la causa (D3) |
| FR-003, US1-4 | Los pasos de dominio no declaraban el dominio ni el tipo de evidencia como dato | Campos `dominio` y `tipo_evidencia` (D2) |
| FR-008, SC-003 | La integridad cubría solo el JSON; las fichas y la vista podían alterarse sin detección; «origen alterado» se informaba por sprint, no por paso | Integridad de todos los archivos escritos; `pasos_alterados` por paso; evidencia alterada del registro marca el paso del dominio (D5) |
| FR-009, SC-005 | El registro de integridad llevaba `now_iso()` en cada apertura | Autor y fecha de la integridad = los del último evento del historial (D6) |
| FR-013, SC-009 | `abrir` escribía con un aviso cuando la cadena cambiaba | `abrir` termina en código 4 sin escribir; el auditor decide con `--autor` y `--motivo` (evento `actualizacion_origen`) (D4) |
| FR-007, US2 | No se podía añadir una condición; dos altas con el mismo inicio de texto chocaban | Acción `condicionar`; id de alta sobre el texto completo y rechazo de duplicado |
| FR-007 «ningún paso se borra» | Un paso cuyo origen desaparecía se perdía al reabrir | Se conserva como «no repetible» con la marca `origen retirado` (D4) |
| FR-012 | La entrega no listaba condiciones ni exclusiones con motivo | `entregar` agrega `condiciones`, `exclusiones`, `pasos_alterados` y marca `origen alterado` |

## Project Structure

### Documentation (this feature)

```text
specs/007-encargo/
├── plan.md              # este archivo
├── research.md          # decisiones D1–D7
├── data-model.md        # JSON canónico, integridad, eventos, verificación
├── quickstart.md        # validación de punta a punta
├── contracts/
│   ├── cli-encargo.md
│   └── encargo_s07.schema.json
├── checklists/
│   ├── requirements.md  # checklist del producto (spec)
│   └── encargo.md       # calidad del requisito (compuerta de /speckit-checklist)
└── tasks.md
```

### Source Code (repository root)

```text
platform/c4a/encargo.py          # módulo S07
platform/c4a/cli.py              # subcomando `encargo` (solo esa sección)
platform/tests/encargo_fixtures.py
platform/tests/test_encargo_us1.py … test_encargo_us4.py, test_encargo_cli.py
01_plan/encargo_s07.json · encargo_s07.integridad.json · encargo_s07.md · encargo-<id>.md
```

**Structure Decision**: un módulo, como S01–S06; producto en la carpeta de la fase Planificar.

## Riesgos y mitigaciones

| Riesgo | Mitigación |
|---|---|
| Presentar una condición como verificación hecha | Texto de condición fijo por causa; repetibilidad «condicionada»; prueba US3 |
| Que el encargo se lea como autorización | Nota fija de compuerta en JSON, vista y entrega; prueba de que `scope/` no cambia (FR-014) |
| Romper S08–S10 al cambiar la entrega | Solo se agregan campos; `frases`, `borrador` y `cierre` siguen pasando |
| Texto libre con comandos o red | Filtro de S02 + `alcance.limpiar`; prueba SC-002 sobre todos los archivos |
| Falsos positivos del patrón de puerto `:\d{2,5}` con fechas y huellas | La búsqueda SC-002 usa la forma «puerto N» y los patrones de comando y credencial (mismo criterio que S04) |

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|---|---|---|
| El encargo no lleva firma (rompe la convención S01–S06) | La guía S07 dice «sin firmar»: el encargo es trabajo para repetir, no un dictamen | Firmarlo lo convertiría en un resultado; la trazabilidad la dan autoría, historial e integridad |
