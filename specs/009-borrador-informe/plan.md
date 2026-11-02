# Plan: S09 — El borrador

**Input**: especificación en `specs/009-borrador-informe/spec.md`.
**Branch**: `009-borrador-informe` (directorio de funcionalidad; sin rama git) · **Fecha**: 2026-11-02

## Summary

Módulo `platform/c4a/borrador.py` y subcomando `c4a borrador`. A partir de la entrega de S08
(`frases.entregar`) la herramienta ensambla el borrador del informe de cierre en seis secciones
(encabezado, resumen, desarrollo, acciones, vacíos, anexo), cada una con las huellas de las
entregas que la sostienen, y un anexo de trazabilidad con la cadena S01–S08 (huella y estado de
firma) y un **enlace por afirmación** (ficha o evidencia, huella esperada, entrega de origen).
Misma forma que S03–S08: `abrir` propone, el auditor `corregir`/`agregar`, `revisar` y `firmar`;
`verificar` recalcula; `entregar` deja el borrador completo para S10.

## Technical Context

- **Lenguaje**: Python 3 (solo biblioteca estándar), paquete `platform/c4a`.
- **Dependencias internas**: `frases.entregar` (S08), `encargo.entregar` (S07: cadena S01–S06,
  pasos, resumen), `cita.entregar`, `perfil.entregar`, `lista.entregar` (contenido del
  desarrollo), `alcance.serializar`, `alcance.limpiar`, `registro._PROHIBIDOS`, `util.short_id`.
  Solo se usa la forma pública de `entregar()` de cada sprint, más `perfil._slug` para la ruta de
  la ficha de cada función.
- **Almacenamiento**: archivos en `04_informe/` (JSON canónico, firma, vista legible).
- **Pruebas**: `unittest` con fixtures sintéticos rotulados (`tests/borrador_fixtures.py`).
- **Restricciones**: sin red, sin `.env`, determinista byte a byte, sin estados de cumplimiento.

## Constitution Check

| Principio | Cómo lo cumple S09 | Estado |
|---|---|---|
| I. La herramienta propone, el auditor firma | `abrir` solo propone; `firmar` es la única vía a «firmado» y exige «revisado», firmante y justificación; rehacer un borrador firmado exige `--autor` y `--motivo` | ✔ |
| II. Separación técnica / riesgo / dictamen | Ningún texto con `cumple`, `parcial`, `no-cumple`, `no-evaluado`, `no-aplica`; «no consta» con motivo, nunca favorable | ✔ |
| III. Integridad verificable | Firma sobre los bytes guardados; `verificar` recalcula producto, entrega de S08, cadena S01–S08, origen de cada sección y cada enlace (fichas y evidencias con su huella guardada); referencia sin copia declarada | ✔ |
| IV. Controles con marco, versión e identificador | El desarrollo reproduce marco y control de S04 tal cual (`pendiente-confirmar` si no consta); no inventa identificadores | ✔ |
| V. Alcance y compuerta | Sin red, sin `.env`; direcciones de red remitidas; puertos, comandos y credenciales rechazados; firmar no abre la compuerta | ✔ |
| VI. Proceso canónico | Fase Informar → `04_informe/`; solo archivos nuevos; reutiliza la plataforma. Desviación de orden declarada (spec) | ✔ con desviación |
| VII. Trazabilidad | Cada afirmación queda enlazada a su ficha, evidencia y entrega con huella; es la entrada de la tabla de recorrido de S10 | ✔ |
| VIII. Legibilidad | Castellano; `borrador-informe-cierre.md` legible sin la herramienta | ✔ |

## Estado del repositorio que este plan reconcilia

`borrador.py`, el subcomando `borrador` y `tests/test_borrador.py` existían sin plan ni tareas
(escritos el 2026-10-26 y adaptados a la cita nueva de S04). Brechas encontradas al compararlos con
la spec (ver `research.md` D1): sin aportes del auditor (FR-007), sin estado de firma de S07/S08
(FR-002), contradicción limitada a dos conteos (FR-007/SC-010), filtro que aplanaba el texto y
borraba las comillas del anexo (FR-016), sin evidencias en el anexo (FR-003/FR-009), sin «origen
alterado» por sección (FR-009), sin rechazo de responsables y plazos (FR-006), `firmar` sin exigir
frases inmutables (FR-015) y `verificar` sin códigos 3/4. Decisión: **reescribir sobre la misma API
pública** (`abrir`, `corregir`, `revisar`, `firmar`, `verificar`, `entregar`, `estado_efectivo`,
`cargar`, constantes de archivo), ampliándola.

## Decisiones

1. **Producto anterior obligatorio**: sin `04_informe/frases_s08.json` o con la entrega de S08 no
   disponible (S08 la retiene por inconsistencia), código 2 y nada escrito (FR-001).
2. **Huella de la entrega**: sobre las claves de contenido de `frases.entregar`
   (`producto`, `firmado`, `origen`, `gerencia`, `tecnica`, `conteos`), sin el estado volátil
   de verificación (research D3).
3. **Cadena S01–S08**: S01–S06 desde `encargo.entregar()["cadena"]`; S07 contra la huella que
   registran las frases; S08 la del propio JSON. Si una intermedia cambió después de registrarse,
   `abrir` termina en 4 sin escribir (caso borde) y las acciones del auditor también (FR-015).
4. **Contradicción** (FR-007): una corrección no puede omitir ningún ancla del texto propuesto
   (identificadores `X-hex10`, huellas, rutas entre comillas invertidas, cliente, funciones,
   controles) ni introducir conteos («N riesgos/vacíos/controles/medidas…») que no consten en él.
   El rechazo cita la huella del origen de la sección. Reordenar el desarrollo es una corrección
   que conserva las anclas.
5. **Responsables y fechas** (FR-006): se rechaza una corrección o un aporte que añade
   «Responsable:», «a cargo de», una fecha, «plazo», «antes del…», «dentro de N días».
6. **Enlaces del anexo**: un enlace por afirmación (alcance, frase de gerencia, cada enunciado,
   cada cita, cada evidencia de una cita, cada función del perfil, cada control, frase técnica,
   cada paso condicionado, vacíos, cada entrega S01–S08), con huella de la ficha (o
   `sha256_guardado` de la evidencia; `sha256_original` y nota «referencia sin copia» si no hay
   copia) y huella de su entrega.
7. **Firma**: exige «revisado», las seis secciones no vacías, ninguna marcada «contradice el
   origen», ninguna sección con origen alterado y ningún enlace roto.
8. **Rehacer firmado**: con el origen cambiado, `abrir` termina en 4; el auditor puede rehacerlo
   con `--autor` y `--motivo` (la anulación queda en el historial).

## Riesgos y mitigaciones

| Riesgo | Mitigación |
|---|---|
| S08 se rehace en paralelo (otra sesión) y cambia su API | Solo se usan claves públicas de `entregar`; error de S08 → código 2 con su mensaje |
| Falso positivo de puerto con `ISO-27001:2022` | El filtro de secciones enmascara los nombres de marco de `cita.MARCOS` antes de buscar |
| Ficha regenerada con otro contenido tras firmar | Se detecta como enlace roto: el borrador cita bytes, no rutas |
| Producto real de un esquema anterior | `entregar` lo rechaza con 4 y pide `borrador abrir` |

## Contratos

- `contracts/cli-borrador.md`: subcomandos, argumentos, códigos de salida, API para S10.
- `contracts/borrador_s09.schema.json`: esquema del JSON canónico.

## Project Structure

```text
platform/c4a/borrador.py           módulo S09
platform/c4a/cli.py                sección «borrador» (_cmd_borrador, _parser_borrador)
platform/tests/borrador_fixtures.py
platform/tests/test_borrador_us1.py … test_borrador_us4.py, test_borrador_cli.py
04_informe/borrador_s09.json · .firma.json · borrador-informe-cierre.md
```
