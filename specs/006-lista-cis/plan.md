# Plan: S06 — La lista

**Input**: especificación en `specs/006-lista-cis/spec.md`.

**Constitution Check** (principios I–VIII de `.specify/memory/constitution.md`):

| Principio | Cómo lo cumple S06 | Estado |
|---|---|---|
| I. La herramienta propone, el auditor firma | `abrir` propone filas «propuesto»; el auditor corrige, descarta, recupera, añade, revisa y firma; nada llega a «firmado» sin `firmar` | ✔ |
| II. Evidencia, riesgo y dictamen separados | Aplicabilidad y confirmación no son cumplimiento; sin estados de cumplimiento; nota fija «no es prueba de incumplimiento ni de cobertura»; un pendiente nunca se presenta como cubierto | ✔ |
| III. Integridad verificable | Huella del perfil de origen y de su entrega; `verificar` recalcula producto, entrega y evidencias ancla | ✔ |
| IV. Controles con marco, versión e identificador | Solo identificadores del catálogo CIS v8.1 de la herramienta (números y títulos oficiales verificados contra la fuente del CIS, research D1); fuera del catálogo «pendiente-confirmar» con la fuente del auditor; v8 solo declarada | ✔ |
| V. Alcance y compuerta | Sin red ni `.env`; lee entregas S05 (y por ella S02–S04) y el alcance de S01; escribe solo en `03_hallazgos/`. Firmar no abre la compuerta | ✔ |
| VI. Proceso canónico | Fase Analizar; reutiliza `perfil.entregar`, `registro._evidencias_alteradas`, `registro._PROHIBIDOS`, `alcance.serializar/limpiar/cargar`, `util.short_id` | ✔ con desviación |
| VII. Trazabilidad sin duplicar | Cada fila cita ids de hecho, cita, riesgo, sección del perfil y evidencia; sin evidencia cruda | ✔ |
| VIII. Legibilidad | Vista `lista_s06.md` y una ficha por fila, en castellano | ✔ |

**Desviación de compuerta declarada**: la spec S06 se escribió el 2026-10-26 con S05 sin implementar; el
código de `lista.py` se escribió sin plan ni tareas. S05 convergió el 2026-11-02; este plan reconcilia.

## Estado del repositorio que este plan reconcilia (2026-11-02)

| Archivo | Estado observado | Tratamiento |
|---|---|---|
| `platform/c4a/lista.py` | Existe | **Adoptar y ajustar** (research D2). Brechas: las filas se anclaban en riesgos **y en vacíos** (FR-003 pide hechos; US1 escenario 4 prohíbe apoyarse solo en una función «no consta»); `firmar` sin `_cargar_vigente`; `verificar` no detectaba evidencia alterada cuando la cita ya había salido del perfil y no tenía código 4; propuestas que desaparecían al reabrir (FR-007); términos genéricos («gestión») que proponían controles sin relación; documentales sin vía de confirmación (US3 escenario 2); alta manual siempre «pendiente-confirmar» aunque el id conste |
| `platform/c4a/knowledge/controls_cis.json` | 18 controles, títulos en castellano, sin verificación declarada | Se agregan `titulo_en` oficiales verificados, URL de la fuente, fecha de verificación y la lista de campos VALIDAR; control 9 pasa a `documental: false` (sus salvaguardas son técnicas). Campos agregados: `cita.py` no cambia |
| `platform/tests/test_lista.py`, `lista_fixtures.py` | 11 pruebas sin estructura por historia | Se reemplazan por `test_lista_us1..us4.py`, `test_lista_cli.py` y un fixture rotulado |
| Consumidores (`encargo.py`, `borrador.py`, `cierre.py`, `frases.py`) | Leen `lista.cargar(...)["filas"]` (`id`, `control`, `estado_aplicabilidad`, `estado_confirmacion`) y `lista.entregar` (`controles`, `contados.pendientes`) | Forma conservada; solo se agregan campos |

## Summary técnico

Módulo `platform/c4a/lista.py`. Producto en `03_hallazgos/`: `lista_s06.json`, `.firma.json`, `.md` y una
ficha `lista-<id>.md` por fila. `abrir` propone; el auditor `corregir`, `descartar`, `recuperar`, `anadir`,
`revisar`, `firmar`; `verificar` recalcula; `entregar` deja los seleccionados para S07.

## Decisión 1: el producto anterior es obligatorio

Sin `03_hallazgos/perfil_s05.json`, `abrir` termina con código 2 antes de leer o escribir nada (FR-001).

## Decisión 2: anclas = hechos del inventario, organizados por el perfil

Ancla = hecho de origen de un riesgo citado vigente del perfil (`riesgos[].hecho`, agregado en S05), con su
sección (función) o «no asignado». Una fila por control (dos funciones → una fila con ambos anclajes). Los
vacíos se declaran en `vacios` y los controles que solo ellos sugerirían van a `candidatos_alcance`, fuera
de la selección y de la entrega (Edge Case «cero hechos»: se declara y el auditor decide a mano).

## Decisión 3: propuesta explicada

Términos del dominio y la condición del hecho contra `terminos` del catálogo, sin palabras genéricas
(`gestion`, `control`, `seguridad`). Justificación con los términos coincidentes, las anclas y sus
secciones, y «No es un dictamen».

## Decisión 4: confirmación

`confirmado` si el control consta en el catálogo y no es documental; documental → `pendiente-documental`
con nota, salvo que un hecho ancla esté en un dominio documental del alcance (observación de S01 «no se
acredita con una prueba técnica») con evidencia documental; alta fuera del catálogo → `pendiente-confirmar`.
Un cambio de confirmación entre aperturas se anota como evento `actualizacion` de la herramienta.

## Decisión 5: nada decidido se borra

Una fila con eventos del auditor cuyo ancla cae se conserva con la marca persistida «ancla no vigente»,
fuera de la entrega; las propuestas sin decisión se recalculan y sus fichas se retiran.

## Decisión 6: consistencia con S05 y dónde cae

`origen` guarda la huella del perfil y de su entrega; `abrir` avisa y, firmada, rechaza con 4; todas las
acciones del auditor (incluida `firmar`) exigen origen sin cambios. Solo archivos `lista*` en
`03_hallazgos/`.

## Riesgos y mitigaciones

| Riesgo | Mitigación |
|---|---|
| Inventar identificadores CIS | Catálogo de 18 controles con números y títulos oficiales verificados; nada fuera de él se confirma |
| Leer «seleccionado» como incumplimiento o cobertura | Nota fija; SC-003 en pruebas |
| Un vacío convierte «no consta» en control aplicable | Vacíos no anclan; candidatos declarados aparte |
| El producto real queda vacío (sin hechos vigentes) | Es lo correcto según FR-003; los candidatos y vacíos se declaran, y el auditor puede añadir a mano |
| Romper S07–S10 | Solo se agregan campos; suite completa al cerrar |

## Contratos

`contracts/cli-lista.md` y `contracts/lista_s06.schema.json`.

## Verificación de constitución (después del diseño)

I–VIII ✔; VI con la desviación de orden declarada.
