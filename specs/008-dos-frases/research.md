# Research: S08 — Las dos frases

Sin NEEDS CLARIFICATION abiertos.

## D1: de dónde salen los datos

- **Decision**: de `encargo.entregar(raiz)`: `resumen` (activo, riesgos, vacíos, `vacios_por_causa`,
  citas, funciones con material, controles y pendientes) y `condiciones` (las de origen S03 dan el dominio
  y la condición de cada vacío).
- **Rationale**: FR-001/FR-003: ambas frases derivan de los mismos datos. S08 no lee S02–S06 directamente.

## D2: la misma causa en dos registros

- **Decision**: vocabulario fijo motivo → gerencia: `compuerta cerrada` → «pendiente(s) de autorización»;
  `requiere solicitud documental` → «pendiente(s) de documentación»; `sin evidencia` → «sin evidencia
  aportada»; otro motivo → «pendiente(s) por <motivo>». La técnica escribe «N por <motivo>» y lista cada
  condición con su dominio.
- **Rationale**: FR-005 y US3: la gerencia escucha la causa en términos generales; quien corrige, el
  dominio y la condición. El vocabulario fijo permite comprobar la paridad sin interpretar texto libre.

## D3: consistencia por dimensión

- **Decision**: se leen los números de cada frase con patrones por registro: riesgos («N riesgos»), vacíos
  («N vacíos»), dominios (gerencia «N áreas», técnica «N dominios»), controles (gerencia «N medidas de
  protección», técnica «N controles»), pendientes («N pendientes de confirmar») y causas. Cada dimensión
  debe coincidir con el conteo registrado (todas las menciones iguales; al menos una si el conteo es
  mayor que cero). Cero riesgos: «no se enunciaron riesgos»; cero vacíos: «no quedan vacíos declarados».
  La gerencia no puede contener identificadores de controles (ISO `A.x`, NIST `PR.AA`, «control N»).
- **Rationale**: FR-009 «informar la inconsistencia por dimensión»; caso borde «rechaza cualquier dato
  que la frase de quien corrige no respalde» (sin prohibir la jerga, que es estilo).
- **Alternatives**: comparar las frases entre sí sin la entrega (descartado: dos frases igualmente
  erróneas pasarían).

## D4: firma y origen

- **Decision**: mismo mecanismo de S01–S06: firma sobre los bytes guardados, anulada por cualquier
  escritura posterior. `abrir` con el encargo cambiado: aviso; firmado: código 4 sin escribir. Toda
  acción del auditor (corregir, revisar, firmar) exige el encargo sin cambios (código 4).
- **Rationale**: FR-008, FR-014, FR-015.

## D5: entrega a S09

- **Decision**: se conserva `{producto, firmado, estado, origen, gerencia, tecnica, conteos,
  inconsistencias}` y se agregan `integro`, `marcas` (por frase) y `pasos_origen_alterado`. Con una
  inconsistencia abierta, `entregar` termina con código 3 (US4 escenario 1, SC-009).
- **Rationale**: S09 consume la entrega; no se renombra nada.
