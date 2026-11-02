# Plan: S05 — El perfil

**Input**: especificación en `specs/005-perfil-nist/spec.md`.

**Constitution Check** (principios I–VIII de `.specify/memory/constitution.md`):

| Principio | Cómo lo cumple S05 | Estado |
|---|---|---|
| I. La herramienta propone, el auditor firma | `abrir` propone asignación y síntesis «borrador»; solo `firmar` llega a «firmado» y exige las seis síntesis escritas por el auditor (`sintesis_por: auditor`) | ✔ |
| II. Evidencia, riesgo y dictamen separados | Sin estados de cumplimiento; una función sin material es «no consta» con motivo, nunca «sin hallazgos» ni «cumple»; nota fija en vista y fichas | ✔ |
| III. Integridad verificable | Huella de la cita de origen y de su entrega; `verificar` recalcula producto, entrega y evidencias con la regla de S02 | ✔ |
| IV. Controles con marco, versión e identificador | El perfil no cita controles nuevos: hereda marco, control y estado del identificador de S04. Funciones con los nombres de la constitución | ✔ |
| V. Alcance y compuerta | Sin red, sin `.env`; solo lee entregas S03/S04 y escribe en `03_hallazgos/`. Firmar no abre la compuerta | ✔ |
| VI. Proceso canónico | Fase Analizar; reutiliza `cita.entregar`, `enunciado.entregar`, `registro._evidencias_alteradas`, `alcance.serializar/limpiar`, `util.short_id` | ✔ con desviación |
| VII. Trazabilidad sin duplicar | Las secciones citan ids de cita, riesgo, hecho y evidencia; no copian evidencia cruda | ✔ |
| VIII. Legibilidad | Vista `perfil_s05.md` y una ficha por función, en castellano, legibles sin la herramienta | ✔ |

**Desviación de compuerta declarada**: la constitución (VI) ordena no especificar un sprint hasta que el
anterior converja. La spec S05 se escribió el 2026-10-26 con S04 sin implementar, y el código de
`platform/c4a/perfil.py` se escribió sin plan ni tareas. S04 convergió el 2026-11-02; este plan
reconcilia el código existente con la spec (orden del dueño: completar la ruta SDD de S05 y S06).

## Estado del repositorio que este plan reconcilia (2026-11-02)

| Archivo | Estado observado | Tratamiento |
|---|---|---|
| `platform/c4a/perfil.py` | Existe, adaptado a la API nueva de `cita.entregar` | **Adoptar y ajustar** (research D1): cubre FR-001, FR-003, FR-010, FR-014 y la forma básica; faltan FR-004 (marcas, falta, evidencias por riesgo), FR-005 (función adicional, fundamento), FR-007 (valor anterior), FR-008 (síntesis del auditor), FR-009 (marcas por sección, código), FR-013 (excluir alterados), FR-015 en `firmar` |
| `platform/tests/test_perfil.py`, `perfil_fixtures.py` | 11 pruebas sin estructura por historia | Se reemplazan por `test_perfil_us1..us4.py`, `test_perfil_cli.py` y un fixture rotulado |
| `platform/c4a/cli.py`, sección `perfil` | Existe; `verificar` solo devuelve 0 o 3 | Se ajusta al contrato (`asignar --adicional`; `verificar` 0, 3 o 4) |
| Consumidores (`lista.py`, `encargo.py`, `borrador.py`, `cierre.py`) | Leen `perfil.cargar(...)["secciones"]` (`funcion`, `riesgos`, `sintesis`), `perfil._slug`, `perfil.entregar` (`secciones[].riesgos`) | La forma pública se conserva: solo se **agregan** campos |

## Summary técnico

Módulo `platform/c4a/perfil.py`. Producto en `03_hallazgos/`: `perfil_s05.json` (canónico, lo que se
firma), `perfil_s05.firma.json`, `perfil_s05.md` y una ficha `perfil-<funcion>.md` por función. Misma
forma que S03/S04: `abrir` propone; el auditor `corregir` (síntesis), `asignar` (mover, agregar función o
dejar «no asignado»), `revisar` y `firmar`; `verificar` recalcula huellas; `entregar` deja las seis
secciones para S06.

## Decisión 1: el producto anterior es obligatorio

Sin `03_hallazgos/citas_s04.json`, `abrir` termina con código 2 antes de leer o escribir nada (FR-001).

## Decisión 2: identidad de la sección

Una sección por función, en el orden de la constitución; id `short_id("P", funcion)` (`P-` + 10 hex),
estable. La ficha se llama `perfil-<slug de la función>.md`.

## Decisión 3: propuesta de función (FR-005)

1. Si la cita (o una correspondencia adicional) está en NIST CSF 2.0, la función sale del prefijo del
   identificador (`GV`, `ID`, `PR`, `DE`, `RS`, `RC`): puede dar más de una función.
2. Si no, términos del dominio del hecho de origen (entrega de S03), la condición del riesgo y los
   segmentos citados entre «» del fundamento de S04 contra un vocabulario por función; gana la de más
   coincidencias, empate por orden de la constitución.
3. Sin coincidencia: «no asignado», declarado, con el fundamento «lo decide el auditor».
El fundamento de la asignación incluye el resultado técnico del hecho de origen. Es sugerencia
explicada, no dictamen.

## Decisión 4: vacíos y «no consta»

Los vacíos heredados se asignan por términos de su dominio y motivo; los que no tienen función derivable
van a `vacios_comunes`. Una función sin riesgos citados lleva `no_consta` con los motivos heredados (o
«sin riesgos citados ni vacíos…»), y las funciones Gobernar, Responder y Recuperar añaden la nota de
solicitud documental (research D5).

## Decisión 5: consistencia con S04

`origen` guarda la huella de `citas_s04.json` y la de `cita.entregar`. `abrir` avisa si cambió y, firmado,
rechaza con 4; toda acción del auditor (incluida `firmar`) exige origen sin cambios (FR-014, FR-015). Las
citas que no entran (descartada, evidencia alterada, riesgo no vigente) se listan en `citas_excluidas`.

## Decisión 6: dónde cae y qué no toca

Solo archivos `perfil*` en `03_hallazgos/` (FR-011); no se tocan `README.md`, `matriz_cumplimiento.csv`,
`enunciado-*.md`, `cita-*.md` ni los productos de S03/S04. SC-010 se prueba con huellas antes y después.

## Riesgos y mitigaciones

| Riesgo | Mitigación |
|---|---|
| Leer «no consta» como cumplimiento | Nota fija en vista y fichas; prueba SC-003/SC-011 |
| Palabras de plantilla del fundamento de S04 («riesgo», «cumplimiento») sesgan la propuesta | Solo se usan los segmentos entre «» del fundamento; vocabulario sin esas palabras (research D2) |
| La firma acepta el borrador de la herramienta como síntesis | `sintesis_por` distingue herramienta y auditor; `firmar` exige auditor en las seis |
| Romper a S06–S10 | Solo se agregan campos; la suite completa corre al cerrar |

## Contratos

- `contracts/cli-perfil.md`: subcomandos, argumentos, códigos de salida y API de Python.
- `contracts/perfil_s05.schema.json`: esquema del JSON canónico.

## Verificación de constitución (después del diseño)

Sin cambios respecto de la tabla inicial: I–VIII ✔; VI con la desviación de orden declarada.
