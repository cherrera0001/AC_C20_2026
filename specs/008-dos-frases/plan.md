# Implementation Plan: S08 — Las dos frases

**Branch**: `008-dos-frases` (directorio de funcionalidad; no se creó rama git) | **Date**: 2026-11-02 |
**Spec**: [spec.md](spec.md)

**Input**: especificación en `specs/008-dos-frases/spec.md`.

## Summary

S08 dice el resultado del encargo (S07) en dos registros: la **frase de gerencia** (un párrafo en
lenguaje de negocio, sin identificadores de controles ni rutas) y la **frase de quien corrige**
(apartados con remisión a fichas, huellas y condiciones). Ambas derivan de la misma entrega y deben decir
lo mismo: mismos conteos por dimensión (riesgos, vacíos, causas, dominios, controles, pendientes) y los
mismos vacíos con la misma causa. La herramienta propone (`abrir`); el auditor corrige con motivo (una
corrección que rompe la consistencia se rechaza con el detalle por dimensión), revisa y firma;
`verificar` recalcula huellas y consistencia; `entregar` deja las dos frases para S09.

## Technical Context

**Language/Version**: Python 3.12+ (se prueba con 3.14), solo biblioteca estándar.
**Primary Dependencies**: `platform/c4a` (`encargo.entregar`, `alcance.serializar`, `alcance.limpiar`,
`registro._PROHIBIDOS`, `util`).
**Storage**: `04_informe/frases_s08.json`, `.firma.json`, `.md`, `frase-gerencia.md`, `frase-tecnica.md`.
**Testing**: `unittest` desde `platform/`.
**Target Platform**: estación del auditor; sin red.
**Project Type**: CLI + biblioteca (`python -m c4a frases …`).
**Constraints**: determinismo byte a byte (FR-010); solo escritura en `04_informe/` y sin tocar sus
productos previos (FR-011).
**Scale/Scope**: dos frases.

## Constitution Check

| Principio | Cómo lo cumple S08 | Estado |
|---|---|---|
| I. La herramienta propone, el auditor firma | Solo `firmar` (desde «revisado», con firmante y justificación) deja «firmado»; toda escritura posterior anula la firma | ✔ |
| II. Separación técnica / riesgo / dictamen | Sin estados de cumplimiento; «sin hallazgos» y «todo en orden» se rechazan; cero riesgos se dice «no se enunciaron riesgos sobre lo verificado» con nota de que no es ausencia de problemas; un vacío nunca es favorable | ✔ |
| III. Integridad verificable | La firma registra la huella de los bytes guardados; `verificar` la recalcula, recalcula la huella de la entrega de S07 y la consistencia | ✔ |
| IV. Controles con marco, versión e identificador | La gerencia puede nombrar el marco (NIST CSF 2.0) pero no identificadores de controles (FR-004); la técnica remite a las fichas que los citan | ✔ |
| V. Alcance y compuerta | Filtro de S02 en todo texto libre; firmar no abre la compuerta (nota fija) | ✔ |
| VI. Proceso canónico y ciclo | Cae en `04_informe/` (Informar); reutiliza la plataforma; S09–S10 siguen pasando | ✔ con desviación de orden (spec) |
| VII. Trazabilidad ágil | Issues después de `tasks.md`; texto sugerido en el informe del agente | ✔ |
| VIII. Legibilidad | Castellano; vista y fichas legibles sin la herramienta | ✔ |

**Desviación de compuerta declarada**: S08 se especificó antes de que S07 convergiera (spec); este plan se
escribe sobre código previo sin plan ni tareas.

## Estado del repositorio que este plan reconcilia

| Archivo | Estado observado (2026-11-02) | Tratamiento |
|---|---|---|
| `platform/c4a/frases.py` | Existe sin plan ni tareas; abrir, corregir, revisar, firmar, verificar, entregar | Se **adopta y ajusta**; `borrador.py` (S09) consume `entregar` y `ARCHIVO_JSON`: solo se agregan campos |
| `platform/tests/test_frases.py`, `frases_fixtures.py` | 11 pruebas en verde | Se reparten en `test_frases_us1..us4.py` y `test_frases_cli.py`; el fixture se conserva (lo usan S09–S10) |

## Brechas encontradas al reconciliar (spec ↔ código)

| Requisito | Brecha | Decisión |
|---|---|---|
| FR-005, SC-008 | Las causas se tomaban «las dos primeras» y sin conteo; la consistencia no las comparaba | Conteo por causa en ambos registros con vocabulario fijo (D2) y comparación por causa |
| FR-009, US4-1 | Consistencia solo de riesgos y vacíos; sin dimensiones dominios, controles, pendientes; repetir un número en la misma frase daba falso positivo | Dimensiones `riesgos`, `vacios`, `causas`, `dominios`, `controles`, `pendientes` (D3) |
| FR-006, caso borde | Cero riesgos («no dejó riesgos») no se reconocía como 0; «sin hallazgos» no se rechazaba | Frase fija de cero y rechazo de lo favorable |
| FR-004 | La técnica decía «huella del encargo» con la huella de S06 | Huella completa del JSON del encargo |
| FR-002 | `origen.firmado` llevaba la integridad del encargo; la cadena llevaba el estado en `firmado` | `firmado: false` (el encargo no se firma), `integro`, y por sprint `{firmado, estado}` |
| FR-015 | `firmar` no exigía el encargo sin cambios | `firmar` usa `_cargar_vigente` y rechaza pasos con «origen alterado» |
| US4-1, SC-009 | Con una inconsistencia abierta, `entregar` entregaba igual | `entregar` termina con código 3 |
| US4-3 | «Origen alterado» del encargo no se informaba | `verificar` informa `pasos_origen_alterado` y marca ambas frases |
| US1-3, US3-4 | La vista no mostraba el estado de firma de la cadena ni los vacíos por frase | Secciones «Estado de firma de las entregas del encargo» y «Vacíos declarados por frase» |
| FR-010 | Las fichas se escribían en modo texto (fin de línea del sistema) | Escritura binaria UTF-8 |

## Project Structure

```text
specs/008-dos-frases/
├── plan.md · research.md · data-model.md · quickstart.md · tasks.md
├── contracts/ (cli-frases.md, frases_s08.schema.json)
└── checklists/ (requirements.md, frases.md)

platform/c4a/frases.py · platform/c4a/cli.py (sección `frases`)
platform/tests/frases_fixtures.py · test_frases_us1..us4.py · test_frases_cli.py
```

## Riesgos y mitigaciones

| Riesgo | Mitigación |
|---|---|
| La gerencia omite lo que la técnica declara | Comparación por dimensión y por causa; corrección rechazada con el detalle |
| Maquillar el vacío | Frase fija «trabajo pendiente, no un resultado favorable»; rechazo de «sin hallazgos» y «todo en orden» |
| Romper S09 | `entregar` conserva su forma (se agregan `integro`, `marcas`, `pasos_origen_alterado`); los conteos se mencionan una sola vez por frase, como espera el borrador |
| Nombres de dominio con «A.5» en la gerencia | La gerencia no nombra dominios (habla de «áreas»); la técnica sí |
