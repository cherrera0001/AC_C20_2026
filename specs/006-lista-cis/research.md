# Research: S06 — La lista

Resuelve las incógnitas del plan. Sin NEEDS CLARIFICATION abiertos.

## D1: catálogo CIS Controls v8.1

- **Decision**: usar `platform/c4a/knowledge/controls_cis.json` a nivel control (18 controles), con los
  números y los títulos oficiales en inglés verificados el 2026-11-02 contra la fuente oficial del CIS
  (`https://www.cisecurity.org/controls/cis-controls-list`, página de CIS Controls v8.1). Se registran en
  el catálogo `_fuente` (con la URL), `_verificado` y `_validar` (lo que no es oficial: la traducción al
  castellano, los `terminos` y la marca `documental`).
- **Rationale**: la spec trabaja a nivel control («los CIS Controls que aplican»); las 153 salvaguardas no
  hacen falta y transcribirlas sin poder verificarlas una por una arriesgaría inventar identificadores
  (principio IV).
- **Alternatives**: incluir salvaguardas (descartado: fuera del alcance de la spec y no verificables aquí).
- **Ajuste**: control 9 (Email and Web Browser Protections) pasa a `documental: false`: sus salvaguardas son
  técnicas (navegadores soportados, filtrado DNS y URL, DMARC, antimalware de correo). Quedan documentales
  14 (concienciación), 15 (proveedores) y 17 (respuesta a incidentes). Marcado VALIDAR.

## D2: adoptar o reescribir `lista.py`

- **Decision**: adoptar la forma (historial, firma, entrega) y reescribir la derivación.
- **Rationale**: la forma pública la consumen S07–S10; la derivación violaba FR-003 (anclas en vacíos).

## D3: términos de la propuesta

- **Decision**: solo el campo `terminos` del catálogo (no el título), contra el dominio y la condición del
  hecho; palabras de 3 o más letras (para que `red`, `tls`, `ssh` cuenten) sin `gestion`, `control`,
  `seguridad` ni artículos.
- **Rationale**: «Gestión de …» aparece en siete títulos y en muchos dominios; con el título, cualquier
  hecho de gestión proponía siete controles.

## D4: confirmación documental

- **Decision**: ver plan, Decisión 4. El dominio documental sale del alcance de S01 (la misma clasificación
  que usa S02 para el motivo «requiere solicitud documental»); la evidencia documental, del tipo registrado
  en S02.
- **Rationale**: US3 escenario 2 («cuando el auditor aporta la evidencia documental en el registro de S02,
  la fila deja de depender de la solicitud») exige una regla observable; esta no infiere nada que no esté
  registrado. Sin alcance legible la regla es conservadora (todo documental sigue pendiente).

## D5: vacíos y candidatos desde el alcance

- **Decision**: los vacíos no anclan. Los controles que solo un vacío sugeriría se listan en
  `candidatos_alcance` (con los vacíos que los sugieren y si son documentales), fuera de `filas`.
- **Rationale**: FR-003 y SC-001 piden un hecho ancla por fila; US1 escenario 4 prohíbe apoyarse solo en una
  función «no consta»; el Edge Case «cero hechos» pide declarar la propuesta desde el alcance.

## D6: conservación de filas (FR-007)

- **Decision**: se conserva, con la marca persistida «ancla no vigente», toda fila propuesta con eventos del
  auditor cuyo ancla cayó. Las propuestas sin ninguna decisión se recalculan desde el inventario vigente y su
  ficha se retira (la propuesta original queda en el historial como evento `propuesta`).
- **Rationale**: «ninguna fila se borra» protege decisiones del auditor; conservar sugerencias que nadie
  decidió dejaría la lista anclada en hechos que ya no existen.

## D7: huellas y verificación

- **Decision**: igual que S03–S05: firma sobre bytes; `verificar` con `registro._evidencias_alteradas` sobre
  las evidencias guardadas en cada fila (no solo las del perfil vigente, que ya excluye las alteradas). Código
  3 huella/evidencia; 4 origen cambiado o ancla no vigente.
