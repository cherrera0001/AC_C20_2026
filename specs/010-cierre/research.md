# Research: S10 — El cierre

Resuelve las incógnitas del plan. Sin NEEDS CLARIFICATION abiertos.

## D1: qué hacer con el `cierre.py` existente

- **Decision**: reescribir sobre la misma API (`abrir`, `corregir`, `resolver`, `registrar`,
  `revisar`, `firmar`, `verificar`, `estado_efectivo`, `cargar`), ampliándola con `concluir`,
  `recalcular`, `cargar_recorrido` y `enmascarar`.
- **Rationale**: la huella esperada se calculaba al abrir sobre los archivos actuales, con lo que
  un enlace roto antes de abrir nunca se detectaba (FR-005, SC-004); registrar el recorrido anulaba
  la firma; faltaban FR-006 (conclusiones), FR-013 (conteos, discrepancias), FR-014 (código 4) y el
  conteo de corregidos (US3 escenario 4).

## D2: de dónde salen las afirmaciones y sus huellas

- **Decision**: de `borrador.entregar()["enlaces"]` (S09 los firma).
- **Rationale**: «el cierre recalcula todas las huellas que el borrador cita; si alguna dejó de
  corresponder, el recorrido lo marca antes de que el tercero empiece» (spec, evaluación de
  coherencia). Solo con la huella firmada en S09 se puede detectar un cambio posterior.
- **Alternatives**: recorrer los productos S03–S06 directamente (código previo; descartado por
  lo anterior y porque duplicaba la lógica de S09).

## D3: huella de la entrega de S09

- **Decision**: sobre `producto`, `firmado`, `huella`, `cliente`, `origen`, `cadena`, `secciones`,
  `enlaces`, `conteos`.
- **Rationale**: `estado`, `inconsistencias` y `anexo_rotos` cambian cuando se altera una evidencia;
  incluirlos bloquearía con 4 justo la acción que resuelve el enlace.

## D4: dónde vive el registro del tercero

- **Decision**: en `04_informe/cierre_s10.recorrido.json`, fuera del JSON firmado, con la huella del
  informe recorrido; el JSON firmado lleva el registro en blanco (FR-003).
- **Rationale**: US4 dice que el tercero recorre el informe **firmado**; si el registro se escribiera
  en el JSON, anularía la firma que acaba de verificar. `verificar` informa los recorridos hechos
  sobre otra versión del informe.

## D5: plantilla `04_informe/PLANTILLA_CIERRE_C4A.md`

- **Decision**: la spec de S10 no la usa ni la exige; el cierre no la sigue.
- **Rationale**: FR-003 fija el contenido (las secciones del borrador firmado, la tabla y el
  registro); FR-006 prohíbe el dictamen generado por la herramienta. La plantilla pide por control
  «cumplimiento propuesto», «responsable y plazo acordados», issue y reevaluación: lo primero lo
  prohíben la constitución (I, II) y FR-006; lo segundo, FR-006 de S09 y el principio VII («no se
  inventan responsables ni fechas»). Sigue siendo un archivo previo protegido (FR-011 de S09). Sus
  secciones «Identificación», «Resumen ejecutivo» y «Cierre y anexos» quedan cubiertas por el
  encabezado, el resumen, el anexo y la tabla.

## D6: alcance de la trazabilidad del principio VII

- **Decision**: el producto recorre afirmación → sección → ficha (riesgo, cita con marco y control,
  función del perfil, control CIS) → evidencia con hash → entrega con hash. Issue, remediación y
  reevaluación no están en la spec de S10 ni en las entregas S01–S09 y no se inventan.
- **Rationale**: FR-003 prohíbe material que no conste en S01–S09. Artefactos como
  `03_hallazgos/matriz_cumplimiento.csv`, `04_informe/matriz_controles.csv`,
  `evidence/<run>/SHA256SUMS.txt` o `evidence/CUSTODIA.jsonl` pertenecen a la corrida de la
  plataforma y a la custodia; ninguna entrega S01–S09 los cita, así que el recorrido no los
  necesita. Enlazarlos sería material ajeno a las entregas. Queda como propuesta para una épica
  posterior (ver `tasks.md` → Notes).

## D7: datos personales

- **Decision**: `enmascarar` reemplaza correos (`a***@dominio`), teléfonos chilenos y RUT en todo
  texto libre (afirmaciones, secciones, conclusiones, tercero, observaciones, firmante).
