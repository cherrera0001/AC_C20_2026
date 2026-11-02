# Research: S09 — El borrador

Resuelve las incógnitas del plan. Sin NEEDS CLARIFICATION abiertos.

## D1: qué hacer con el `borrador.py` existente

- **Decision**: reescribir sobre la misma API pública, ampliándola (`agregar`, `texto_seccion`,
  `anclas`, `contradicciones`, `comprobar_enlace`; `abrir` con `autor`/`motivo` opcionales).
- **Rationale**: el código previo cubría FR-001, FR-003 (parcial), FR-008, FR-011, FR-012 y
  FR-014, pero no FR-002 (S07/S08), FR-006 (responsables y plazos), FR-007 (aportes y
  contradicción general), FR-009 (evidencias, origen por sección), FR-015 en `firmar` ni FR-016
  (su filtro `alcance.limpiar` colapsaba saltos de línea y quitaba las comillas invertidas, con lo
  que un anexo corregido dejaba de verificarse en silencio). `cierre.py` y la CLI dependían de su
  API; conservarla evita romperlos.
- **Alternatives**: parchear el código previo (descartado: el anexo como texto libre no se puede
  verificar con fiabilidad).

## D2: el anexo como datos, no como texto

- **Decision**: además del texto de la sección «anexo», el JSON guarda `enlaces[]` estructurados
  (sección, afirmación, tipo, ficha, huella de la ficha, entrega de origen y su huella).
- **Rationale**: FR-009 y SC-011 piden verificar cada enlace y nombrar el roto con su referencia
  exacta; S10 (FR-004) necesita una entrada por afirmación con la huella esperada firmada por el
  auditor en S09. Con el texto solo, una corrección podía borrar enlaces.
- **Alternatives**: leer las huellas del texto con una expresión regular (código previo;
  descartado por lo anterior).

## D3: huella de la entrega de S08

- **Decision**: huella sobre `producto`, `firmado`, `origen`, `gerencia`, `tecnica`, `conteos` de
  `frases.entregar`; no sobre `estado` ni `inconsistencias`.
- **Rationale**: esos dos campos se recalculan al verificar y cambiarían por causas ajenas al
  contenido, bloqueando las acciones del auditor con código 4 sin motivo. Firmar S08 sí cambia la
  huella (`firmado`), y el borrador debe declarar el estado de firma vigente (FR-002).

## D4: contradicción con el origen

- **Decision**: anclas (identificadores, huellas, rutas citadas, cliente, funciones, controles) y
  conteos con sustantivo (riesgos, vacíos, controles, medidas, secciones, enlaces). Una corrección
  contradice si omite un ancla o introduce un conteo nuevo.
- **Rationale**: determinista, explicable y con la huella que lo decide (SC-010). Permite reordenar
  y reescribir sin cambiar los hechos.
- **Alternatives**: comparar solo los conteos de resumen y acciones (código previo: no detectaba
  que el desarrollo omitiera un riesgo); comparación semántica (no determinista, fuera de alcance).

## D5: filtro de textos libres

- **Decision**: motivos, autores y títulos con el filtro de S02 y `alcance.limpiar`; el texto de
  una sección con el filtro de S02 sin aplanar, enmascarando antes los nombres de marco con versión
  (`ISO-27001:2022`, `NIST-CSF:2.0`) para que no se lean como puerto; las direcciones de red se
  reemplazan con la remisión fija.

## D5b: «no consta»

- **Decision**: cada sección lleva `no_consta[]` (`parte`, `motivo`); la sección de vacíos reúne
  todas las partes con su conteo y cuántas secciones tienen material (US3 escenario 4). Una sección
  está «sin material» si todas sus partes son «no consta» (el desarrollo: sin riesgos, sin controles
  y las seis funciones vacías).

## D6: códigos de `verificar`

- **Decision**: 3 si la huella del producto no corresponde (o el JSON es ilegible) o hay enlaces
  rotos; 4 si cambió la entrega de S08, una entrega de la cadena o el origen de una sección
  (precede a los enlaces rotos); 0 íntegro.
- **Rationale**: mismo significado que S04 (3 bytes, 4 origen).

## D7: plantilla `04_informe/PLANTILLA_CIERRE_C4A.md`

- **Decision**: S09 no la usa; solo la protege como archivo previo (FR-011).
- **Rationale**: la spec de S09 fija sus secciones (FR-003) y prohíbe el material que no conste en
  las entregas; la plantilla pide además cumplimiento propuesto por control, responsables y plazos,
  que la constitución (I, II, VII) y FR-006 excluyen del borrador.
