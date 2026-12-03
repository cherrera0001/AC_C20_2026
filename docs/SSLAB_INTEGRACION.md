# Integración inspirada en SSLab (Georgia Tech) — hallazgos, arquitectura y backlog

**Estado**: borrador para revisión del auditor · **Fecha**: 2026-12-03 · Entregado: S11 (benchmarks, 7 casos) y S12 (MVP de verificación de especificaciones). Constitución enmendada a 1.2.0.

## 1. Estado real de C4A (Fase 1)

| Elemento | Hallazgo verificado |
|---|---|
| Plataforma | `platform/c4a`: 10 detectores estáticos (`secrets-files`, `dependencies`, `dockerfile`, `cicd`, `crypto-config`, `permissions`, `php-shell`, `iac`, `sast`, `cloud-iam`), solo librería estándar, CLI S01–S10 + `red` + `coherencia` + M2 |
| Línea base | `unittest discover` → **589 pruebas, OK (4 omitidas), 243 s**. No hay pytest instalado; el runner es `unittest` |
| Skills | 7 propias (`auditoria-php`, `correlacion-cumplimiento`, `diagnostico-curso`, `evidencia-integridad`, `net-*` ×3) + 9 `speckit-*` |
| Agentes | 4 en `.claude/agents/` (custodio, diagnóstico de red, guardián de alcance, redactor) |
| MCP | `.mcp.json` declara `evidencia` (filesystem vía npx) y `fetch` (uvx). Ambos cargan en esta sesión (probado `list_allowed_directories`). **Discrepancia**: el servidor activo permite la raíz completa del repo, no solo `./evidence ./docs ./scope` como declara `.mcp.json`; conviene revisar. `rea` y `playwright` que cita `EQUIPO_C4A.md` viven en `~/.kimi-code/mcp.json`, no en el repo |
| Constitución | Principio VI fija «diez sprints S01–S10». `.specify/feature.json` apunta aún a `006-lista-cis` (obsoleto). El árbol de git tiene ~95 archivos modificados previos a esta sesión: no se tocaron |

## 2. Investigación de proyectos SSLab (Fase 2)

Datos leídos de las páginas de GitHub el 2026-12-03; no se instaló ni ejecutó nada de ellos.

| Proyecto | Qué es (verificado) | Licencia | Lo que aprovecha C4A | Decisión | Costo / beneficio |
|---|---|---|---|---|---|
| **CRSBench** | Suite de benchmarks de OSS-CRS con verdad conocida completa (315 CPV, C/C++ y JVM); mide si se encuentra y se parchea. Requiere Linux + Docker + `uv` + endpoint LiteLLM; **dataset en HuggingFace restringido (DUA manual)**; README no documenta la fórmula de puntuación | MIT | El **concepto**: verdad conocida + arnés + comparación entre corridas | **Solo concepto → S11**. No integrar código: otro lenguaje de objetivo, dependencias pesadas, datos bajo acuerdo | Bajo costo, beneficio alto |
| **MSG** | Generador agéntico de especificaciones **para programas Move** (Aptos Move Prover, Rust, claves LLM). Publicado en ASE'25 | **No declarada** | El ciclo generar→verificar con prover→refinar con contraejemplo y la bitácora JSON | **Solo concepto → S12**. No sirve para requisitos en castellano ni para PHP/Python; licencia ambigua impide reutilizar código | Medio, beneficio medio |
| **RoboFuzz** | Fuzzing guiado por propiedades para ROS | MIT | Pruebas guiadas por propiedades (idea) | Solo concepto, diferido (sin objetivo ROS en C4A) | — |
| **MALintent** | Análisis/fuzzing de intents Android (Rust) | MIT | Útil para la línea `movil_*` | Diferido; exige laboratorio aislado y autorización (V) | Alto costo |
| **Rudra / QSYM** | Detección de memoria insegura en Rust / ejecución concólica para fuzzing híbrido (C++) | Apache-2.0 / no mostrada | Ninguna directa: C4A no analiza Rust ni binarios nativos | Descartados | — |

Conclusión: **ningún proyecto de SSLab es un MCP instalable ni encaja como dependencia**. La
integración útil es de método, y cabe en módulos Python existentes.

## 3. Matriz de capacidades

| Capacidad | Ya existe | Brecha | Solución mínima | Prioridad |
|---|---|---|---|---|
| Medir precisión/recall de detectores | Solo pruebas de no regresión (`test_detectors_fp`) | Sin métrica global ni histórico | S11 `c4a bench` (entregado) | P0 |
| Evidencia reproducible de la medición | `reproduce`/`verify`, hashes | No cubre mediciones de calidad | Resultado con `.sha256` + `huella_resultado` (entregado) | P0 |
| Comparar corridas | `diff`/`tendencia` (hallazgos) | No de métricas | `bench comparar` (entregado) | P0 |
| Evaluar agentes de IA | No | Sin formato de costo/tokens | Campo `costo` ya reservado; casos y adaptador en S13 | P2 |
| Invariantes/criterios desde requisitos | `coherencia` (consistencia entre productos) | No extrae invariantes ni genera pruebas | S12: invariantes en YAML/JSON revisadas por humano + pruebas `unittest` generadas | P1 |
| Adaptador MCP | `evidencia`, `fetch` | Ninguno necesario aún | S13 solo si un caso no se resuelve con Python | P3 |
| Fuzzing (RoboFuzz/MALintent/QSYM) | No | Requiere laboratorio aislado | Backlog, con autorización verificable | P4 |

## 4. Arquitectura

```mermaid
flowchart TB
  subgraph Existente
    ORQ[orchestrator.run_audit] --> DET[10 detectores]
    DET --> EV[EvidenceStore + hashes]
    CLI[cli.py]
  end
  subgraph S11[S11 entregado]
    CASOS[(benchmarks/sinteticos)] --> BENCH[bench.py]
    BENCH --> ORQ
    BENCH --> RES[(reports/bench/BENCH-*.json + sha256)]
    CLIB[cli_bench.py] --> BENCH
    CLI --> CLIB
  end
  subgraph Futuro[Opcional y aislado]
    S12[S12 invariantes y contraejemplos] -.-> BENCH
    S13[S13 adaptador MCP, solo si hace falta] -.-> BENCH
  end
  RES --> AUD([Auditor revisa y firma])
```

## 5. Línea base frente a resultado (S11)

| Medida | Antes | Después |
|---|---|---|
| Pruebas | 589, OK (4 omitidas), 243 s | **597, OK (4 omitidas), 228 s** (589 previas + 8 nuevas; 0 regresiones) |
| Subcomandos | S01–S10, red, coherencia, M2 | + `bench` (sin cambiar los existentes) |
| Dependencias | 0 | 0 |

**Primera medición real** (3 casos sintéticos, 6 pares esperados):
precisión **100 %**, recall **83,3 %**, FP 0, FN 1, costo 0 USD, ~0,3 s, hash estable entre dos corridas.

- **FN genuino**: `php-shell` no marca `cmd.php` cuando la entrada del usuario se asigna a una variable
  en una línea anterior a `system(...)`: la regla exige entrada y sumidero en la misma línea. Es una
  decisión de precisión por sobre recall; queda visible, no se ajustó el caso.
- **Artefacto detectado y corregido**: en la primera ejecución `permissions` dio un FP porque en
  `/mnt/c` (DrvFs) todo archivo aparece con modo 777. Se excluyó ese detector de los casos y se
  documenta como límite; es exactamente el tipo de dato que el arnés debe exponer.
- **Límite de validez**: 3 casos pequeños escritos por el mismo autor del arnés; las cifras
  demuestran el mecanismo, **no** la calidad general de los detectores. No hay casos para `iac`,
  `cicd`, `cloud-iam` ni `dependencies`.

### S12 — medición sobre las specs reales S01–S10 (solo lectura)

`c4a verifspec verificar <NNN>` sobre las diez specs: **289 requisitos; 222 (76,8 %) con una prueba que los
menciona; 67 declarados en `tasks.md` sin prueba que los nombre; 0 sin cobertura; 0 discrepancias de ids.**
Más débiles: S03 (14 de 29), S01 (12), S02 (9), S10 (8). Es una señal de trazabilidad (la prueba nombra el
requisito), no demuestra que lo cumpla ni que esté sin probar: el auditor debe revisar los 67.
Nuevos casos S11b (cicd, iac, dependencies, cloud-iam): global **100 % precisión, 90,9 % recall (10/11)**;
el único FN sigue siendo `php-shell`. Suite completa: **604 pruebas, OK (4 omitidas), 232 s** (589 + 8 de S11 + 7 de S12; 0 regresiones).

```bash
python3 -m c4a verifspec extraer 010 --raiz ..         # escribe specs/010-cierre/invariantes.json (borrador)
python3 -m c4a verifspec verificar 010 --raiz .. [--estricto] [--json]
python3 -m c4a verifspec contraejemplo 010 --raiz .. --id FR-001 --descripcion "..." --autor "..."
python3 -m c4a verifspec revisar 010 --raiz .. --id FR-001 --estado revisado --por "..." --motivo "..."
```

### Mejora medida: recall de `php-shell` (detector corregido con el arnés)

Cambio: `php-shell` ahora sigue entrada del usuario asignada a una variable (intraarchivo, dos pasadas, sin
saneadas como `intval`, `escapeshellarg`, `(int)`). Antes/después con el mismo arnés:

| | Antes | Después |
|---|---|---|
| Recall global | 90,9 % (10/11) | 100 % (12/12) |
| Precisión | 100 % | 100 % |
| FP en casos negativos nuevos (saneado, constante, cast) | — | 0 |

Se añadió el caso `flujo-variable` (1 positivo, 3 negativos) antes de medir. Límite: sigue siendo un
análisis de un nivel, sin funciones ni arreglos; 100 % sobre 8 casos propios no es 100 % real.
Suite completa tras el cambio: **604 pruebas OK (4 omitidas)**.

### S12 refinado: la tabla «Cobertura» de `tasks.md`

La primera medición (67 requisitos «declarados sin prueba») subestimaba la trazabilidad: las specs vinculan
requisito → tarea → prueba en una tabla de `tasks.md`, y las pruebas se nombran por tarea, no por id.
`verifspec verificar` ahora usa esa tabla (`cubierto-por-tabla`, solo si el módulo de prueba existe) y marca
`tabla-apunta-a-prueba-inexistente`. Resultado sobre S01–S10: **289 requisitos; 222 con una prueba que los
menciona, 54 vinculados por tabla a una prueba existente, 9 sin prueba nombrada, 0 sin cobertura, 0 discrepancias.**
Los 9 restantes son criterios de éxito de revisión humana o medición manual (p. ej. SC-012: «un tercero recorre
una fila… se registra en el checklist humano»), que no se automatizan: S02 SC-009, S03–S06 y S10 SC-012,
S07 SC-006 y SC-011, S08 SC-011. Corrige la cifra de los «67» del párrafo anterior.

### Segundo hallazgo del arnés: `secrets-files` no detectaba `DB_PASSWORD = "Xk9#mP2$..."`

El caso `sast-js-py` (negativos difíciles incluidos) dio 1 FN real: el detector exigía `\b` antes del nombre
(el guion bajo cuenta como letra, así que `DB_PASSWORD` y `STRIPE_API_KEY` no coincidían) y el valor no admitía
símbolos. Corrección: límite «no alfanumérico» y símbolos `# $ @ ! % ^ &` en el valor. Una primera versión que
también admitía `* ? ~` subió los aciertos del repo de 24 a 215 por falsos positivos (`apiKey = process.env…?.trim()`,
valores enmascarados con asteriscos); la comprobación contra el propio repo lo detectó y se retiró.
Efecto final sobre el repo (sin `.audit-tools`): 3 coincidencias nuevas (2 secretos sintéticos de pruebas con
prefijo `DB_`/`API_`, 1 del caso nuevo). Arnés: 8 → 9 casos, 16/16 pares, precisión y recall 100 % (sobre casos propios).
Suite: **606 pruebas OK (4 omitidas)**.

## 6. Cómo activar, desactivar y reproducir

```bash
cd platform
python3 -m c4a bench ejecutar                      # guarda reports/bench/BENCH-*.json (+ .sha256)
python3 -m c4a bench verificar <resultado.json>    # integridad
python3 -m c4a bench comparar <antes.json> <despues.json>
python3 -m unittest tests.test_bench
```
Desactivar: no invocar `bench`; para retirarlo, borrar `c4a/bench.py`, `c4a/cli_bench.py`, y las dos
líneas de `cli_bench` en `c4a/cli.py`. Nada más depende de ello.

## 7. Enmienda constitucional (APLICADA el 2026-12-03, v1.2.0, autorizada por el usuario)

Principio VI: «La herramienta se construye en diez sprints (S01–S10)…» → agregar: «Las capacidades de
evaluación y verificación posteriores (S11 en adelante) siguen el mismo ciclo y las mismas
compuertas; no alteran S01–S10». Versión 1.2.0 (MINOR). Aplicada en `.specify/memory/constitution.md`; `.specify/feature.json` apunta a 011.

## 8. Backlog priorizado

1. **S11b (parcial)** Hecho: 7 casos. Falta: casos de otro autor y umbrales de regresión en CI.
2. **S12 (MVP hecho)** Falta: generar pruebas ejecutables desde invariantes, revisar los 67 requisitos sin prueba nombrada, comparación semántica spec↔código.
3. **S11c** Evaluar agentes de IA con los mismos casos (usa el campo `costo`).
4. **S13** Adaptador MCP solo si una capacidad no cabe en Python.
5. ~~Mejorar recall de `php-shell`~~ (hecho, ver arriba); siguiente: flujo por funciones y arreglos.
6. Fuzzing (MALintent/RoboFuzz) solo en laboratorio aislado con autorización firmada.
7. Corregir `.mcp.json` vs. permisos reales del servidor `evidencia`; actualizar `.specify/feature.json`.
