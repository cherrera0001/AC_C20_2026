# Plan: S10 — El cierre

**Input**: especificación en `specs/010-cierre/spec.md`.
**Branch**: `010-cierre` (directorio de funcionalidad; sin rama git) · **Fecha**: 2026-11-02

## Summary

Módulo `platform/c4a/cierre.py` y subcomando `c4a cierre`. A partir del borrador **firmado** de
S09 (`borrador.entregar`), la herramienta deja el informe de cierre: las secciones del borrador,
la **tabla de recorrido** (una entrada por afirmación = cada enlace del anexo del borrador, con su
sección, ficha o evidencia, la huella que el borrador firmó y la de su entrega), las conclusiones
que el auditor escriba (identificadas como suyas) y el registro del recorrido del tercero en
blanco. Antes del recorrido recalcula cada huella; lo que no verifica se resuelve (declarar o
corregir) antes de firmar. El tercero recorre el informe firmado y su resultado se registra fuera
de la firma. Es el último sprint: el informe se recorre desde la afirmación (y el control citado)
hasta la evidencia con hash (constitución VII).

## Technical Context

- **Lenguaje**: Python 3 (solo biblioteca estándar), paquete `platform/c4a`.
- **Dependencias internas**: `borrador.entregar`, `borrador.verificar`, `borrador.comprobar_enlace`,
  `borrador.contradicciones`, `borrador.texto_seccion`, `alcance.serializar`, `alcance.limpiar`,
  `util.short_id`. No lee ningún otro sprint directamente: todo llega por el borrador firmado.
- **Almacenamiento**: `04_informe/cierre_s10.json`, `.firma.json`, `.recorrido.json`,
  `informe-cierre.md`.
- **Pruebas**: `unittest` con fixtures sintéticos rotulados (`tests/cierre_fixtures.py`).

## Constitution Check

| Principio | Cómo lo cumple S10 | Estado |
|---|---|---|
| I. La herramienta propone, el auditor firma | `abrir` propone; `firmar` única vía a «firmado»; las conclusiones son texto del auditor con autor; el recorrido lo hace un tercero y la herramienta solo lo registra | ✔ |
| II. Separación técnica / riesgo / dictamen | Cero estados de cumplimiento en lo que genera la herramienta; las conclusiones del auditor pasan por el mismo filtro; ningún pendiente se presenta como verificado | ✔ |
| III. Integridad verificable | Huella esperada = la que firmó el borrador; recálculo de cada ficha, evidencia y entrega antes del recorrido y en `verificar`; firma sobre bytes guardados | ✔ |
| IV. Controles citados | Reproduce sin cambios las citas y controles del borrador (marco, versión, identificador o `pendiente-confirmar`) | ✔ |
| V. Alcance y compuerta | Sin red, sin `.env`; datos personales enmascarados; firmar no publica ni abre la compuerta; publicar es decisión del dueño | ✔ |
| VI. Proceso canónico | Fase Informar → `04_informe/`; solo archivos nuevos. Desviación de orden declarada (spec) | ✔ con desviación |
| VII. Trazabilidad | Afirmación → sección → ficha (riesgo, cita con control, función, control CIS) → evidencia con hash → entrega con hash. Issue, remediación y reevaluación quedan fuera del producto (ver research D6) | ✔ con alcance declarado |
| VIII. Legibilidad | `informe-cierre.md` legible sin la herramienta, con instrucciones para verificar una huella a mano | ✔ |

## Estado del repositorio que este plan reconcilia

`cierre.py`, el subcomando `cierre` y `tests/test_cierre.py` existían sin plan ni tareas. Brechas
frente a la spec (research D1): la huella esperada se recalculaba al abrir (todo verificaba
siempre: FR-005 sin efecto); la ficha solo se comprobaba por existencia; sin evidencias en la
tabla; `abrir` firmado no rechazaba con 4 (FR-014/SC-011); registrar el recorrido escribía en el
JSON firmado y anulaba la firma (contradice US4: el tercero recorre el informe firmado); sin
conclusiones del auditor (FR-006); sin «corregido» (US3 escenario 4); sin corrección de la
redacción ni de la agrupación (FR-007); sin conteos del tercero ni discrepancias (FR-013, SC-010).
Decisión: **reescribir sobre la misma API** ampliada.

## Decisiones

1. **Origen**: sin `borrador_s09.json` → 2; borrador sin firmar → 5; ninguno escribe (FR-001).
2. **Huella de la entrega**: sobre el contenido de `borrador.entregar` (sin `estado`,
   `inconsistencias`, `anexo_rotos`), para que una evidencia alterada después de firmar el borrador
   no bloquee la resolución del enlace con código 4 (research D3).
3. **Tabla de recorrido**: una entrada por enlace del borrador; `huella_esperada` y `huella_origen`
   son las del borrador firmado; estado recalculado: `verifica`, `no-verifica` (huella, ficha
   inexistente u origen alterado), `ilegible` (no se lee o no es texto), `pendiente` (referencia sin
   copia sin el original a la vista), `declarado` (decisión del auditor con motivo).
4. **Resolver**: `declarar` (con motivo, sobre un enlace abierto) o `corregir` (el auditor restauró
   los bytes y el enlace vuelve a verificar; queda contado como corregido).
5. **Corregir**: la afirmación o la sección de una entrada, o la redacción de una sección, con la
   regla de contradicción de S09 (no omitir anclas, no introducir conteos) contra el borrador
   firmado.
6. **Conclusiones**: `concluir` guarda el texto del auditor con autor, fecha, motivo y la nota fija
   «Texto del auditor, firmado por él: no lo genera la herramienta.» Sin conclusiones, el informe lo
   dice.
7. **Registro del tercero**: el JSON firmado contiene el registro en blanco (campos y archivo); el
   recorrido se registra sobre el informe **firmado** en `cierre_s10.recorrido.json`, fuera de la
   firma, con la huella del informe recorrido, conteos, identidad, fecha, si lo entendió sin haber
   estado en la sala, observaciones y discrepancias (enlaces que el tercero no verificó y la
   herramienta da por sanos).
8. **Firmado y origen cambiado**: `abrir` y todas las acciones → 4 sin escribir; rehacer exige
   `--autor`/`--motivo` (y el borrador vuelto a firmar).

## Riesgos y mitigaciones

| Riesgo | Mitigación |
|---|---|
| Simular el recorrido | La herramienta no marca nada como recorrido; solo registra lo que declara el tercero, sobre el informe firmado |
| Presentar un pendiente como verificado | El estado se recalcula siempre; `declarado` y `corregido` se cuentan aparte |
| Datos personales del tercero | Correos, teléfonos y RUT enmascarados en todo texto libre |
| Borrador real sin firmar | Dependencia humana declarada; el cierre se demuestra de punta a punta con fixtures |

## Contratos

- `contracts/cli-cierre.md`: subcomandos, argumentos y códigos 0–5.
- `contracts/cierre_s10.schema.json`: esquema del JSON canónico.

## Project Structure

```text
platform/c4a/cierre.py
platform/c4a/cli.py                sección «cierre» (_cmd_cierre, _parser_cierre)
platform/tests/cierre_fixtures.py
platform/tests/test_cierre_us1.py … test_cierre_us4.py, test_cierre_cli.py
04_informe/cierre_s10.json · .firma.json · .recorrido.json · informe-cierre.md
```
