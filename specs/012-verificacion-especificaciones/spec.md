# Spec S12 — Verificación de especificaciones (MVP)

**Estado**: borrador · **Origen**: ciclo de MSG (especificación → verificación → contraejemplo →
refinamiento), solo como concepto.

## Qué y por qué
Las specs S01–S10 declaran decenas de requisitos (FR-/SC-). Nada comprueba hoy cuáles tienen una prueba
que los mencione ni si tareas y pruebas citan requisitos que la spec no define. S12 lo hace visible,
con revisión humana y registro de contraejemplos.

## Historias
- **US1** Como auditor quiero extraer los requisitos como invariantes en borrador para revisarlos.
- **US2** Como auditor quiero ver qué requisitos están cubiertos, declarados sin prueba o sin cobertura, y las discrepancias de ids.
- **US3** Como auditor quiero registrar un contraejemplo que impida aprobar una invariante y aprobarla yo, con justificación.

## Requisitos
- FR-001 `extraer` MUST escribir solo `specs/<NNN>/invariantes.json`, estado `borrador`.
- FR-002 `verificar` MUST NOT escribir; clasifica cubierto / declarado-sin-prueba / sin-cobertura y lista ids duplicados o no definidos.
- FR-003 La cobertura MUST declararse como mención, no como demostración.
- FR-004 `revisar` MUST exigir persona y motivo y MUST NOT aprobar con contraejemplo abierto (código 3).
- FR-005 Si el texto de un requisito cambia, su revisión previa MUST invalidarse.
- FR-006 `contraejemplo` MUST ser append-only con autor y fecha.
- FR-007 Sin dependencias nuevas; los comandos de S01–S11 no cambian.
- Fuera de alcance (backlog): generar pruebas ejecutables, análisis semántico spec↔código, uso de LLM.

## Criterios de éxito
- SC-001 Sobre las specs reales produce conteos sin escribir nada.
- SC-002 Las 7 pruebas de `test_verifspec.py` pasan; la suite previa no regresiona.
