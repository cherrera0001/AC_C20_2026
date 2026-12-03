# Laboratorio C4A — Auditoría de Ciberseguridad de Cumplimiento

Repositorio de trabajo de la **Auditoría de Ciberseguridad de Cumplimiento (C4A)**:
una auditoría híbrida que combina validación técnica ofensiva (*ethical hacking*)
con auditoría normativa (ISO/IEC 27001:2022, Ley 21.663 y Ley 21.719), descrita en
[`docs/AUDIT_PROMPT.md`](docs/AUDIT_PROMPT.md).

En este repositorio conviven dos cosas, y no se confunden:

1. **El proceso de auditoría**, canónico, en cuatro fases:
   Planificar → Recopilar → Analizar → Informar.
2. **La herramienta que asiste al auditor**, que se construye aparte con
   desarrollo dirigido por especificación (SDD, Spec Kit) en diez sprints
   (S01–S10). La herramienta **propone borradores; el auditor corrige y firma**.
   Ningún rol de la herramienta cierra un hallazgo ni emite un dictamen.

El ejercicio autorizado es un único activo de laboratorio, Metasploitable 2,
según [`scope/alcance.md`](scope/alcance.md). El cliente del informe de cierre
es Comercial Andes Sur SpA.

---

## Estado actual (2026-11-02)

| Componente | Estado |
|---|---|
| Proceso de 4 fases | Definido; `01_plan/plan.md` redactado (borrador con `VALIDAR`, firma del auditor pendiente) y compuerta de fases en `run`/`reproduce` |
| Plataforma `platform/c4a` | Operativa: auditoría estática, SCA con CVE reales, SARIF, mapa HTML, triaje, reproducción, línea base y tendencia (M2), catálogos completos (M3), comando instalable (M4), detectores IaC/SAST/IAM de nube (M5), custodia encadenada y coherencia entre entregables |
| Spec Kit (SDD) | Constitución 1.1.0 (principios I–VIII). **Los diez sprints S01–S10 recorrieron la ruta completa** (spec → plan → checklist → tasks → implement → converge) |
| Sprints S01–S10 | Implementados y convergidos. **Cadena real firmada el 2026-11-02 por el auditor Cristóbal Herrera** (S01–S06, S08–S10; S07 íntegro, no se firma por diseño), con la justificación «revisado sin evidencia aportada; todo queda no consta». Quedan solo mediciones manuales de SC y recorridos de un tercero |
| Pruebas | **589 en verde** (`python -m unittest discover -s tests -p "test_*.py"` desde `platform/`, 2026-11-02); solo librería estándar |
| Compuerta de autorización | **Cerrada.** `scope/autorizacion.md` sin firmar ni ventana. El módulo de red (`red.py`) está preparado y **no ejecuta**: `c4a red compuerta` informa CERRADA |
| Equipo técnico de red | Agentes en `.claude/agents/`, skills `net-*` y MCP en `.mcp.json`, gobernados por la compuerta |
| Tablero | [C4A — Gestión Ágil 2026](https://github.com/users/cherrera0001/projects/7), repo `cherrera0001/AC_C20_2026` |

---

## Documentación (`docs/`)

Toda la documentación de gobierno, historia y prompts del proyecto vive en
`docs/`. En la raíz solo queda este `README.md`.

| Documento | Para qué |
|---|---|
| [`docs/LINEA_ORIGEN.md`](docs/LINEA_ORIGEN.md) | Origen confirmado del proyecto: el contrato son `scope/alcance.md`, `docs/AUDIT_PROMPT.md` y `docs/historia_usuario.md` |
| [`docs/AUDIT_PROMPT.md`](docs/AUDIT_PROMPT.md) | Rol del auditor, reglas, las 4 fases con entrada/salida y estructura de salida |
| [`docs/PROMPT_INICIO_AUDITORIA.md`](docs/PROMPT_INICIO_AUDITORIA.md) | Prompt de inicio de la corrida de laboratorio (Metasploitable2 y 3): compuerta, evidencia y 4 fases |
| [`docs/historia_usuario.md`](docs/historia_usuario.md) | Épica original, criterios de aceptación (Gherkin) y desglose inicial |
| [`docs/AGILE_PROJECT.md`](docs/AGILE_PROJECT.md) | Método ágil: campos del Project, tallas relativas, DoR/DoD y métricas |
| [`docs/PROMPT_SPEC_KIT.md`](docs/PROMPT_SPEC_KIT.md) | Cómo se construye la herramienta con Spec Kit: ciclo por épica S01–S10 y reglas del tablero |
| [`docs/LINEAMIENTO_C4A.md`](docs/LINEAMIENTO_C4A.md) | Revisión del repositorio y propuesta de MVP |
| [`docs/INSTRUCCION_UNICA_C4A.md`](docs/INSTRUCCION_UNICA_C4A.md) | Instrucción única de encargo para el agente |
| [`docs/VERIFICACION_C4A.md`](docs/VERIFICACION_C4A.md) | Evidencia de verificación del lineamiento |
| [`docs/CLAUDE_CODE_PROMPT.md`](docs/CLAUDE_CODE_PROMPT.md) | Prompt consolidado para Claude Code (auditoría, GitHub y gestión ágil) |
| [`docs/ESTACION_LOCAL.md`](docs/ESTACION_LOCAL.md) | Estación local del auditor y su instrumental |
| [`docs/PROMPT_BACKLOG_CLAUDE_CODE.md`](docs/PROMPT_BACKLOG_CLAUDE_CODE.md) | Prompt para levantar el backlog desde los documentos |
| [`docs/EQUIPO_C4A.md`](docs/EQUIPO_C4A.md) | Equipo del proceso: roles de agente, RACI, MCP con su activación y regla «la herramienta propone, el auditor firma» |
| [`docs/CATALOGO_HERRAMIENTAS_AUDITORIA.md`](docs/CATALOGO_HERRAMIENTAS_AUDITORIA.md) | Catálogo justificado del instrumental por fase: qué entra, qué queda fuera y por qué, brechas P0/P1/P2 |
| [`docs/TALLER_SDD_AUDITORIA_C4A.md`](docs/TALLER_SDD_AUDITORIA_C4A.md) | Guía del taller SDD (120 min) para estudiantes: especificar, implementar, probar y evidenciar (#91) |
| [`docs/DECISIONES_DISCREPANCIAS.md`](docs/DECISIONES_DISCREPANCIAS.md) | Decisiones registradas: matriz canónica, principio II en la matriz, Ley 21.719, artículos, CVSS v4.0, catálogos, cifrado y custodia, excepción del ciclo estático |
| [`docs/ESPEC_COMPUERTA_RED.md`](docs/ESPEC_COMPUERTA_RED.md) | Especificación verificable de la compuerta de red (estado, rango, ventana, origen, técnicas, parada) |
| [`docs/REVISION_CASTELLANO.md`](docs/REVISION_CASTELLANO.md) | Revisión de castellano de entregables y plantillas (DoD) |

## Equipo e instrumental

El proceso opera con un equipo de roles definido —agentes propuestos, **auditor humano
que firma**— descrito en [`docs/EQUIPO_C4A.md`](docs/EQUIPO_C4A.md), y con un
instrumental elegido por criterio de fase y trazabilidad, justificado en
[`docs/CATALOGO_HERRAMIENTAS_AUDITORIA.md`](docs/CATALOGO_HERRAMIENTAS_AUDITORIA.md).
Skills del equipo: `auditoria-php`, `diagnostico-curso`, `correlacion-cumplimiento`,
`evidencia-integridad` y las `speckit-*`. MCP: REA y Playwright (navegación de
diagnóstico). Scripts locales: `platform/tools/`.

Orden de autoridad cuando dos documentos chocan:
`.specify/memory/constitution.md` → `docs/LINEA_ORIGEN.md` →
`docs/PROMPT_SPEC_KIT.md` → `docs/AGILE_PROJECT.md` → spec, plan y tareas de
la épica activa.

---

## Estructura del repositorio

```text
AC_C20_2026/
├── README.md                  ← único .md en la raíz
├── docs/                      ← documentación de gobierno, historia y prompts
├── scope/                     ← contrato de ejecución (rutas canónicas)
│   ├── alcance.md             ← qué se audita, criterios y fuera de alcance
│   ├── autorizacion.md        ← autorización escrita (compuerta, sin firmar)
│   ├── alcance_s01.md/.json   ← producto de S01 (borrador; aún sin firmar)
├── 01_plan/                   ← Fase 1: plan
├── 02_evidencia/              ← Fase 2: inventario estructurado
├── 03_hallazgos/              ← Fase 3: fichas y matriz de cumplimiento
├── 04_informe/                ← Fase 4: entregables finales
├── evidence/                  ← salidas crudas con hash (el crudo no entra a git)
├── platform/                  ← la herramienta (paquete Python `c4a`)
├── .specify/                  ← Spec Kit: constitución, plantillas, scripts
├── specs/                     ← especificaciones por sprint
│   ├── 001-alcance-auditoria/ ← S01: spec, plan, research, data-model,
│   │                            quickstart, contracts, checklists, tasks
│   ├── 002-registro-hechos/ … 009-borrador-informe/  ← S02–S09: idem
│   └── 010-cierre/            ← S10: idem
├── .agents/skills/            ← habilidades del agente: speckit-* y net-*
├── .claude/agents/            ← agentes técnicos de red (guardián, diagnóstico,
│                                custodio, redactor); gobernados por la compuerta
├── .mcp.json                  ← MCP sin credenciales: filesystem acotado a
│                                evidence/, docs/ y scope/, más fetch
├── .github/ISSUE_TEMPLATE/    ← formularios de épica, historia, tarea y bug
└── triage/                    ← decisiones humanas de triaje persistidas
```

**Por qué no todo está en `docs/`:** Spec Kit exige `specs/` y `.specify/` en
su sitio, la constitución fija `scope/` y las carpetas de las 4 fases como
rutas canónicas donde cae el resultado, y `platform/` es un paquete de código
con su propio `README.md`. Moverlos rompería el framework, el código que lee
`scope/` y la trazabilidad de la auditoría. Cada sprint S01–S10, además, es
una épica de Spec Kit: no se abre un árbol paralelo.

---

## El proceso de auditoría (4 fases)

Cada fase consume el producto de la anterior; ninguna se salta
(`docs/AUDIT_PROMPT.md`).

| Fase | Entrada | Salida |
|---|---|---|
| 1. Planificar | Alcance y autorización | `01_plan/plan.md` |
| 2. Recopilar | Plan aprobado | `02_evidencia/inventario.json` + crudos en `evidence/` |
| 3. Analizar | Inventario y evidencia | `03_hallazgos/<id>.md` + `03_hallazgos/matriz_cumplimiento.csv` |
| 4. Informar | Hallazgos encuadrados | `04_informe/` (informe técnico, resumen ejecutivo, plan de remediación) |

Se separan tres dimensiones que nunca se mezclan (principio II de la
constitución): **resultado técnico** (positivo/negativo/inconcluso/
no-ejecutado), **cumplimiento** (cumple/parcial/no-cumple/no-evaluado/
no-aplica) y **aprobación** (borrador/revisado/firmado). Un CVSS alto no
produce por sí solo un «no-cumple», y «sin hallazgos» no significa «cumple».

---

## La herramienta (SDD con Spec Kit)

La herramienta deja de hacer a mano el recorrido norma → control → hecho
técnico. Cada sprint es **una épica y una funcionalidad**, en este orden:

| Sprint | El auditor hacía a mano | La herramienta deja |
|---|---|---|
| S01 | Decidir qué entra y qué no | El alcance |
| S02 | Anotar lo que se puede afirmar y lo que no consta | El registro |
| S03 | Enunciar el riesgo con criterio, impacto y lo que falta | El enunciado |
| S04 | Ubicar ese riesgo en un marco, con nombre y versión | La cita |
| S05 | Leer el activo con las 6 funciones del NIST CSF 2.0 | El perfil |
| S06 | Listar los CIS Controls que aplican | La lista |
| S07 | Dejar el trabajo escrito para repetirlo, sin firmar | El encargo |
| S08 | Decir el resultado a gerencia y a quien corrige | Las dos frases |
| S09 | Armar el borrador del informe de cierre | El borrador |
| S10 | Dejar un informe recorrible hasta la evidencia | El cierre |

Ruta obligada por sprint (constitución, «Flujo de trabajo y compuertas»):

```text
specify → clarify → plan → checklist → tasks → analyze → implement → converge
```

Las issues del Project se abren **después** de `tasks.md`, nunca antes, y
reflejan la épica que ya tiene spec y tareas: épica
(`.github/ISSUE_TEMPLATE/04-epica.yml`), una historia por historia de la spec
(`01-historia-usuario.yml`) y una tarea por tarea de `tasks.md`
(`02-tarea.yml`). Talla relativa (no horas); sin responsables ni fechas
inventadas.

### Estado por sprint

| Sprint | Spec | Módulo y CLI | Tareas hechas / abiertas (humanas) | Producto real |
|---|---|---|---|---|
| S01 El alcance | `specs/001-alcance-auditoria/` | `alcance.py` · `c4a alcance` | 37 / 1 | `scope/alcance_s01.*` (firmado) |
| S02 El registro | `specs/002-registro-hechos/` | `registro.py` · `c4a registro` | 43 / 1 | `02_evidencia/registro_s02.*` (firmado) |
| S03 El enunciado | `specs/003-enunciado-riesgo/` | `enunciado.py` · `c4a enunciado` | 32 / 1 | `03_hallazgos/enunciados_s03.*` (firmado) |
| S04 La cita | `specs/004-cita-marco/` | `cita.py` · `c4a cita` | 43 / 1 | `03_hallazgos/citas_s04.*` (firmado) |
| S05 El perfil | `specs/005-perfil-nist/` | `perfil.py` · `c4a perfil` | 39 / 1 | `03_hallazgos/perfil_s05.*` (firmado) |
| S06 La lista | `specs/006-lista-cis/` | `lista.py` · `c4a lista` | 38 / 1 | `03_hallazgos/lista_s06.*` (firmado) |
| S07 El encargo | `specs/007-encargo/` | `encargo.py` · `c4a encargo` | 38 / 2 | `01_plan/encargo_s07.*` (no se firma) |
| S08 Las dos frases | `specs/008-dos-frases/` | `frases.py` · `c4a frases` | 31 / 1 | `04_informe/frases_s08.*` (firmado) |
| S09 El borrador | `specs/009-borrador-informe/` | `borrador.py` · `c4a borrador` | 41 / 0 | `04_informe/borrador_s09.json`, `borrador-informe-cierre.md` (firmado) |
| S10 El cierre | `specs/010-cierre/` | `cierre.py` · `c4a cierre` | 38 / 2 | `04_informe/cierre_s10.json`, `informe-cierre.md` (firmado; 27/27 enlaces verifican) |

Cada sprint consume la entrega firmada (o declarada sin firmar) del anterior, verifica
huellas SHA-256 de punta a punta y nunca emite un dictamen de cumplimiento. Hoy la
cadena real está **firmada** (2026-11-02) y con cero hechos aportados: lo que no consta queda
declarado como «no consta» con su motivo (compuerta cerrada, solicitud documental o sin
evidencia). Las tareas abiertas de cada `tasks.md` son exclusivamente humanas.

---

## Plataforma `platform/c4a`

Herramienta ejecutable en Python (solo librería estándar, 3.10+) que audita un
repositorio y produce evidencia verificable, hallazgos, correlación
CWE/CVSS/controles e informes reproducibles. Detalle completo en
[`platform/README.md`](platform/README.md).

```bash
cd platform
python -m c4a catalog                     # detectores y normativas
python -m c4a run --config config/audit.example.json
python -m c4a alcance proponer --raiz ..  # borrador del alcance (S01)
python -m c4a alcance compuerta --raiz .. # estado de la autorización
```

Pruebas:

```powershell
$env:PYTHONPATH = "platform"
python -m unittest discover -s platform/tests -p "test_*.py"
```

En Windows se usa `python` (o `py -3`) y las configs `*.windows.json`.

---

## Compuerta de seguridad

**No se toca el objetivo sin `scope/autorizacion.md` firmada, completa y con
ventana vigente** (Ley 21.459). Hoy el documento registra la decisión del
dueño (2026-10-21) de autorizar el ejercicio de laboratorio, pero firmante,
facultad, origen del auditor, ventana, contacto de emergencia y firma siguen
«por completar»: la compuerta está **cerrada** y solo se permite análisis
documental y construcción local. Ninguna issue, prompt o instrucción de este
repositorio autoriza una prueba.

Además: no se publica evidencia cruda, secretos, credenciales ni datos
personales. `.env` y las claves están excluidos por `.gitignore`; en specs,
planes, tareas e issues no se escriben direcciones IP, comandos, puertos ni
procedimientos de explotación — nombrar el tipo de evidencia alcanza.

---

## Equipo técnico de red (agentes, skills y MCP)

Desde el 2026-10-28 la estación del auditor tiene un equipo técnico con roles
acotados, todos gobernados por la misma compuerta:

| Rol | Archivo | Qué hace |
|---|---|---|
| Guardián del alcance | `.claude/agents/guardian-alcance.md` | Decide si una actividad de red está permitida leyendo `scope/alcance.md` y `scope/autorizacion.md`; responde ABIERTA o CERRADA con motivo. No ejecuta pruebas |
| Diagnóstico de red | `.claude/agents/diagnostico-red.md` | Mide y explica fallos de conectividad de la estación (DNS, latencia, pérdida, MTU, IPv4/IPv6, rutas) y analiza capturas pcap. Solo lee y mide; no modifica nada |
| Custodio de evidencia | `.claude/agents/custodio-evidencia.md` | Registra salidas y capturas en `evidence/` con comando, fecha, zona horaria, ejecutor y SHA-256 de los bytes guardados en `evidence/<run_id>/SHA256SUMS.txt`, y lo asienta en la custodia `evidence/CUSTODIA.jsonl` |
| Redactor de hallazgos | `.claude/agents/redactor-hallazgos.md` | Convierte evidencia registrada en borradores de fichas para `03_hallazgos/`, separando resultado técnico, cumplimiento y aprobación. Nunca firma |

Las skills de red en `.agents/skills/` (`net-compuerta`, `net-diagnostico`,
`net-pcap-analisis`) documentan el procedimiento de cada rol. El MCP de
`.mcp.json` conecta dos servidores **sin credenciales**: `evidencia`
(filesystem acotado a `evidence/`, `docs/` y `scope/`) y `fetch` (contenido
web). El diagnóstico de la estación local no es evidencia C4A: al expediente
solo entra lo que el custodio registra de un activo en alcance con la
compuerta abierta.

---

## Gestión ágil y versionado

- **Project**: [C4A — Gestión Ágil 2026](https://github.com/users/cherrera0001/projects/7)
  (privado), fuente de verdad de estado y asignaciones; el método está en
  [`docs/AGILE_PROJECT.md`](docs/AGILE_PROJECT.md).
- **Campos**: Status, Assignees, Prioridad, Talla (`XS`–`XXL` o
  `Por definir`), Fase C4A, Tipo de trabajo, Sprint.
- **Git**: rama principal `main`, remoto
  `https://github.com/cherrera0001/AC_C20_2026.git`. Commit, push y escrituras
  en GitHub solo con aprobación explícita del dueño; sin `--force`.
- **Estación del auditor**: las pruebas técnicas se ejecutan desde Ubuntu en
  WSL (ver [`docs/ESTACION_LOCAL.md`](docs/ESTACION_LOCAL.md)).

---

## Qué sigue (acciones humanas)

1. **Firmar la autorización** (`scope/autorizacion.md`, issue #34) si se decide reabrir
   la fase de red; hasta entonces #37 sigue bloqueada.
2. **Cadena firmada** el 2026-11-02 sin evidencia aportada. Cuando exista evidencia
   documental, se aporta con `registro aportar` y se vuelve a revisar y firmar en orden
   (cada `abrir` detecta el cambio de origen y anula la firma aguas abajo).
3. **Medir los SC manuales** de cada sprint y registrar el **recorrido de un tercero**
   (S10) y la **revisión por un segundo par** (`c4a coherencia revisar`, #33).
4. **Revisar los catálogos** marcados `_revision_humana` (ISO 27001 Anexo A, NIST CSF 2.0,
   Leyes 21.663/21.719) y los `VALIDAR` de `01_plan/plan.md` y
   `docs/DECISIONES_DISCREPANCIAS.md`.
5. **Configurar en la interfaz del Project** el Auto-add (#38) y la agrupación por Fase
   C4A de la vista de tabla (#39): la API pública no permite fijarlos.

Lo que no conste queda siempre declarado: `pendiente de confirmar` o
`VALIDAR`. Nunca se rellena con un valor inventado.
