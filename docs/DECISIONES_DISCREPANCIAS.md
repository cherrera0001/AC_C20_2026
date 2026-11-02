# Decisiones sobre discrepancias

Registro de decisiones tomadas cuando dos fuentes del repositorio dicen cosas distintas,
o cuando el código contradecía la constitución (`.specify/memory/constitution.md`). Cada
decisión indica fuentes en conflicto, decisión, justificación y dónde se aplica. Estado:
**borrador**; las firma el auditor responsable. La herramienta no las marca como revisadas.

Fecha de registro: 2026-11-02. Documento compartido por varios frentes: cada uno edita solo sus secciones.

- Fase 3 — Analizar (catálogos, matriz, principio II, CVSS v4.0): D-01 a D-06.
- Proceso — evidencia y fases: «Cifrado y cadena de custodia» y «Excepción de la compuerta de fases para el ciclo estático».

---

## D-01 · Matriz canónica de cumplimiento (issue #28)

**Fuentes en conflicto**

- `docs/AUDIT_PROMPT.md`, Fase 3, y `03_hallazgos/README.md`: matriz por hallazgo con
  columnas `id, hallazgo, control_iso, ley_articulo, brecha, severidad, prioridad, accion`.
- `docs/CLAUDE_CODE_PROMPT.md` §5: columnas `id, hallazgo, control, requisito, evidencia,
  estado, severidad, prioridad, acción`.
- Código anterior (`report.write_matrix_csv`): matriz **por control** de 15 columnas,
  escrita en `03_hallazgos/matriz_cumplimiento.csv`.

**Decisión**

1. `03_hallazgos/matriz_cumplimiento.csv` es la matriz canónica, por hallazgo, con
   exactamente las ocho columnas de `docs/AUDIT_PROMPT.md`.
2. Se mantiene una matriz **por control** como vista auxiliar en
   `04_informe/matriz_controles.csv` (y su versión legible `04_informe/matriz_normativas.md`).
3. Las columnas de `docs/CLAUDE_CODE_PROMPT.md` no se adoptan. Lo que agregan
   (requisito, evidencia, estado) ya está en la ficha `03_hallazgos/<id>.md`, a la que se
   llega por el `id`.

**Justificación**

- La constitución (Gobernanza) toma `docs/AUDIT_PROMPT.md` como el formato de salida de
  las cuatro fases, y `03_hallazgos/README.md` ya documentaba esas columnas.
- La matriz por hallazgo cumple el criterio de trazabilidad: cada fila lleva del hallazgo
  al control ISO (`control_iso`), al artículo legal o `VALIDAR` (`ley_articulo`) y a la
  acción (`accion`). La ficha agrega evidencia con hash y reproducción.
- La vista por control sigue siendo útil para quien revisa por control: cuántas
  observaciones técnicas tiene cada uno y qué normativas lo citan. No reemplaza a la
  canónica y no emite dictamen (ver D-02).
- Las ocho columnas canónicas se dejan sin agregados para que la matriz se pueda comparar
  con la especificación sin ambigüedad.

**Dónde se aplica:** `platform/c4a/correlation.py` (`COLUMNAS_CANONICAS`,
`compliance_matrix`, `controls_matrix`), `platform/c4a/report.py` (`write_compliance_matrix`,
`write_matrix_csv`), `platform/tests/test_matriz.py`.

**Efecto colateral:** el archivo `03_hallazgos/matriz_cumplimiento.csv` cambia de forma.
`enunciado.py` (S03) solo lo nombra como producto previo que no toca; no lee sus columnas.

---

## D-02 · El cumplimiento por control no se deriva de la severidad (issue #29, principio II)

**Fuentes en conflicto**

- Código anterior, `correlation.controls_matrix`: un control con hallazgos quedaba
  `no-cumple` si la peor severidad era CRITICO o ALTO, y `parcial` si no. El resumen
  ejecutivo decía «Controles con incumplimiento: N; parciales: M».
- Constitución, principio II: «La severidad o el CVSS MUST NOT producir por sí solos una
  conclusión de cumplimiento»; «sin evidencia suficiente, el estado MUST ser `no-evaluado`
  o pendiente de validación»; toda conclusión exige revisión humana registrada.

**Decisión**

- Toda fila de la matriz por control queda `cumplimiento = no-evaluado`,
  `dictamen = pendiente de validación` y `aprobacion = borrador`.
- La columna `resultado` informa «observaciones técnicas: N (confirmadas por triaje: c;
  riesgo aceptado: r); peor severidad X». La columna `riesgo` conserva la peor severidad
  técnica: es otra dimensión, no un dictamen.
- Los falsos positivos triados no cuentan como observación. El riesgo aceptado se cuenta
  aparte y nunca se registra como cumplimiento.
- Sin observaciones, el resultado dice «sin observaciones técnicas en este ciclo
  estático (no implica «cumple»)».
- El resumen ejecutivo dice «Controles con observaciones técnicas: N de M en la matriz;
  el dictamen de cumplimiento de todos queda pendiente de validación».

**Justificación**

- El repositorio no tiene un mecanismo de firma de dictamen por control. El triaje
  (`triage.json`, decisión `confirmed`) confirma que la **observación técnica** es real,
  pero no aporta criterio, aplicabilidad ni firma de un dictamen de cumplimiento. Por eso
  un hallazgo confirmado tampoco mueve el control a `no-cumple`.
- Cuando exista un registro de dictamen firmado por control (criterio, aplicabilidad,
  evidencia, revisor y fecha), `controls_matrix` podrá leerlo. Queda fuera de este
  cambio y se propone como trabajo futuro.

**Dónde se aplica:** `platform/c4a/correlation.py::controls_matrix`, `compliance_matrix`
(columna `brecha`), `platform/c4a/report.py` (resumen ejecutivo, matriz de normativas,
fichas), `platform/tests/test_correlation_principio2.py`.

---

## D-03 · Ley 21.719 rotulada «brecha/preparación» mientras no rija (issues #10 y #29)

**Fuentes**

- `scope/alcance.md` §3: «Mientras la Ley 21.719 no rija, su componente se entrega como
  análisis de brecha y hoja de ruta».
- Texto oficial (BCN, consultado el 2026-11-02): el artículo primero transitorio de la
  Ley 21.719 fija la vigencia de las modificaciones a la Ley 19.628 en el día primero del
  mes vigésimo cuarto posterior a su publicación (publicada el 2024-12-13, por lo tanto
  2026-12-01). El texto no muestra modificación a esa fecha. El proyecto de postergación
  que menciona el alcance no figura como ley publicada.
- Catálogo anterior (`normativas.json`): «preparación (vigencia diferida; verificar a la
  fecha de ejecución)», sin fecha.

**Decisión**

- `knowledge/leyes_cl.json` registra `vigencia_desde = 2026-12-01` con su fundamento y la
  nota de postergación.
- `correlation.estado_ley` compara con la fecha de referencia del encargo (config
  `fecha_referencia`; por defecto, la fecha UTC de la corrida). Antes de 2026-12-01 el
  rótulo es «brecha/preparación: no rige al AAAA-MM-DD». Desde esa fecha el rótulo es
  «exigible desde 2026-12-01 (VALIDAR: confirmar que no se publicó una postergación)».
- El rótulo aparece en la ficha, en la columna `ley_articulo` y en `brecha` de la matriz
  canónica, en el resumen ejecutivo y en la matriz de normativas.
- Los artículos de la Ley 21.719 se citan como «Ley 21.719 (Ley 19.628 art. N)». La Ley
  21.719 es una ley modificatoria: sus deberes sustantivos son artículos de la Ley 19.628
  en el texto que rige desde 2026-12-01.

---

## D-04 · Artículo legal: solo con respaldo del catálogo; si no, VALIDAR (issues #10 y #25)

**Decisión**

- El artículo afectado se toma de una correspondencia control ISO → artículo curada en
  `knowledge/leyes_cl.json` (`correspondencias`), con su «por qué» y revisión humana
  pendiente. Solo se consideran las leyes que el mapa CWE asoció al hallazgo y que el
  encargo seleccionó.
- Si la ley está en juego pero ninguna correspondencia aplica, la entrada queda con
  `articulo = VALIDAR` y el motivo. Si el hallazgo no tiene ley, la matriz dice
  «VALIDAR (el catálogo no respalda un artículo legal para este hallazgo)». Si el perfil
  no incluye leyes, dice «n/a».
- La aplicabilidad al sujeto auditado no se infiere. El encargo la declara en
  `aplicabilidad_legal` (por ley, con su fundamento). Si no la declara, queda
  «aplicabilidad: VALIDAR». Por ejemplo, la Ley 21.663 obliga a las instituciones del
  art. 4 y el art. 8 solo a los operadores de importancia vital.

**Justificación:** principio IV («las obligaciones legales se registran con fuente
oficial, fecha de consulta, artículo y fundamento de aplicabilidad; si falta alguno,
VALIDAR»; «una correspondencia es una sugerencia explicada, nunca prueba de
incumplimiento»).

---

## D-05 · CVSS v4.0 en los hallazgos del motor (issue #27)

**Contexto:** la versión objetivo es CVSS v4.0 (`scope/alcance.md` §7, constitución). Los
detectores (`detectors/`, a cargo de otro frente) asignan una línea base CVSS v3.1 por
clase de problema, y la severidad y la prioridad (`risk.py`) se derivan de ella. Ese valor
también entra en el `result_hash` de reproducibilidad.

**Decisión**

- Cada hallazgo conserva intacto su bloque `cvss` v3.1, rotulado «línea base del
  detector, v3.1». Nunca se renombra la versión.
- En la Fase 3 (`correlation.correlate`) cada hallazgo recibe un bloque `cvss_v4` con
  `version`, `vector`, `vector_origen`, `origen`, `estado` y, si se puede calcular,
  `base_score` y `base_severity`.
- El vector v4.0 se **transcribe** del v3.1 con esta regla mecánica:
  AV, AC y PR se copian; AT:N; UI:N→N y UI:R→P; VC/VI/VA = C/I/A; SC/SI/SA = C/I/A si
  S:C y N si S:U. **No es una equivalencia oficial de FIRST**: el bloque queda
  `estado = VALIDAR` hasta que el auditor ajuste el vector al contexto. Si la fuente ya
  trae un vector v4.0, se usa tal cual (`estado = calculado` si hay puntaje).
- El puntaje v4.0 lo calcula `cvss4.py` con el paquete opcional `cvss`. Sin el paquete,
  `base_score = None` con su motivo y la ficha dice «no calculado»: no se inventa.
- En esta entrega la severidad y la prioridad siguen derivándose de la línea base v3.1.
  Así se preserva el `result_hash` y no se cambia `risk.py`. El informe técnico lo declara
  en la metodología.

**Trabajo pendiente:** que los detectores declaren su propio vector v4.0 por clase de
problema, y migrar severidad y prioridad a v4.0 cuando ese vector deje de ser transcrito.
Requiere coordinación con el frente de `detectors/` (M5).

---

## D-06 · Catálogos completos sin romper los productos firmados (issues #9 y #11)

**Decisión**

- El Anexo A completo (93 controles) vive en un archivo nuevo,
  `knowledge/iso27001_2022_anexo_a.json`. `knowledge/controls_iso27001.json` se mantiene
  como la **selección del ciclo estático** (12 controles): lo leen `alcance.py` (S01,
  cobertura «12 de 93») y `cita.py` (S04, propuesta de control por términos), y
  ampliarlo cambiaría productos ya firmados. La matriz por control usa la selección, más
  cualquier control al que apunte una observación. Con `controles_matriz = "anexo-a"`
  usa los 93.
- NIST CSF 2.0 vive en `knowledge/nist_csf_2_0.json`. `perfil.py` (S05) conserva su
  tupla de seis funciones y no se modifica. Más adelante podría leer el catálogo, pero
  eso le corresponde al dueño de S05.
- Perfil normativo por encargo: `knowledge/perfiles_normativos.json`. La config elige uno
  con `perfil_normativo`. Si además declara `normativas` distintas, la carga falla. No se
  confunde con el perfil NIST CSF del activo (S05).
- Condición de uso: de ISO/IEC 27001 solo se registran identificador y título oficial (más
  una traducción de trabajo no oficial). De NIST, solo identificadores y nombres. De las
  leyes, número y epígrafe con su enlace a BCN. Los tres catálogos tienen
  `_revision_humana.estado = pendiente`.

---

## Cifrado y cadena de custodia (issue #23)

Estado: **adoptada por el frente de proceso, pendiente de revisión del auditor** (2026-11-02).
Implementación: `platform/c4a/custodia.py`, `platform/c4a/evidence.py`, `platform/c4a/cli_red.py`
(subcomando `custodia`). Pruebas: `platform/tests/test_custodia.py`,
`platform/tests/test_evidencia_integridad.py`.

**Fuentes en conflicto.** `scope/alcance.md` §6.5 y `docs/AUDIT_PROMPT.md` exigen que la
evidencia se guarde «cifrada, con cadena de custodia y hash». La plataforma solo tenía hashes (y
el de `evidence.py::from_command` no acreditaba el archivo guardado), sin custodia ni cifrado. La
constitución (principio III) dice que tener hashes no implica cifrado y que el cifrado de custodia
requiere una decisión explícita; además, el núcleo es solo librería estándar (`platform/README.md`).

**Alternativas evaluadas.**

| Alternativa | A favor | En contra | Resultado |
|---|---|---|---|
| `age` (herramienta externa) | Moderna, simple, claves públicas cortas, sin llaveros ni configuración; formato abierto y auditado | Hay que instalarla; no viene con Windows | **Elegida, preferida**, por delegación |
| GPG (herramienta externa) | Estándar OpenPGP; suele estar presente con Git for Windows | Manejo de llaveros y confianza complejo; más fácil de usar mal | **Aceptada como alternativa**, por delegación |
| `cryptography` (paquete Python opcional) | Cifrado dentro del proceso | Rompe «núcleo solo stdlib» si se vuelve necesario; obliga a diseñar formato de contenedor y manejo de claves propios (riesgo de cifrado casero) | Descartada |
| Volumen o contenedor cifrado (BitLocker, VeraCrypt) | Cifra todo `evidence/` en reposo, transparente para la herramienta | Fuera del control y del registro de la herramienta; no deja rastro por archivo | **Recomendada como medida complementaria** del puesto; ubicación: VALIDAR |
| Solo hash + almacenamiento externo cifrado | Cero dependencias; integridad verificable | La confidencialidad depende de un tercero que aquí no se verifica | Es el **piso**: lo que el núcleo garantiza siempre |
| Cifrado propio (stdlib, XOR u otro) | — | Cifrado casero: inaceptable | Rechazada |

**Decisión.**

1. **Integridad y custodia en el núcleo (stdlib).** `evidence/<run_id>/SHA256SUMS.txt` publica el
   hash de los bytes guardados (verificable con `sha256sum -c`). `evidence/CUSTODIA.jsonl` es un
   registro append-only encadenado por hash, con `n, fecha (UTC), quien, accion, objeto, sha256,
   detalle, previa, huella`.
2. **Cifrado opcional y delegado** en `age` (preferida) o `gpg`, invocados sin shell. Se registran
   el hash del claro y el del cifrado. El claro no se borra (decisión humana). Sin la herramienta,
   el cifrado **se rechaza** con motivo: no hay cifrado propio ni degradación silenciosa.
3. **Git:** ni el crudo ni el cifrado se versionan; solo `SHA256SUMS.txt` y `CUSTODIA.jsonl`
   (hashes, rutas y roles). Detalle en `evidence/README.md` y `.gitignore`.

**Motivo.** Cumple «cifrada, con custodia y hash» sin agregar dependencias obligatorias ni
inventar criptografía: la confidencialidad la da una herramienta probada; la integridad y la
trazabilidad, mecanismos verificables por un tercero con herramientas estándar.

**Procedimiento.**

1. Cada `c4a run` registra automáticamente en la custodia el hash de su `SHA256SUMS.txt`
   (acción `recolectar`), y la excepción `--sin-plan` si la hubo (acción `excepcion`).
2. Verificar una corrida: `c4a custodia sumas --carpeta ../evidence/<run_id>` (o `sha256sum -c`).
3. Verificar la cadena: `c4a custodia verificar --objetos`. Alterar, borrar o reordenar una
   entrada intermedia se detecta; truncar el final no se detecta con la cadena sola, por eso el
   registro se versiona y el informe cita la última huella.
4. Carpetas que no genera `c4a run` (p. ej. `evidence/registro_s02/`):
   `c4a custodia sellar --carpeta … --quien …` (acredita los bytes a la fecha del sello).
5. Movimientos: `c4a custodia registrar --accion entregar|transferir|verificar …`.
6. Cifrar: `c4a custodia cifrar --archivo … --herramienta age --destinatario <clave pública> --quien …`.

**Pendiente humano (VALIDAR).** Herramienta y destinatarios (claves), y el almacenamiento cifrado
externo o del puesto (`01_plan/plan.md` §7).

---

## Excepción de la compuerta de fases para el ciclo estático (issue #21)

Estado: **adoptada por el frente de proceso, pendiente de revisión del auditor** (2026-11-02).

- **Fuentes:** `docs/AUDIT_PROMPT.md` y `docs/historia_usuario.md` exigen no pasar a la Fase 2 sin
  `01_plan/plan.md`; `docs/DECISION_TESIS_CANONICA.md` dice que el análisis estático de archivos
  locales no requiere la compuerta de autorización.
- **Decisión:** `c4a run` y `c4a reproduce` exigen el plan (código 4, mensaje explícito, sin
  escribir nada). Excepción `--sin-plan "<motivo>"`, **solo** para el ciclo estático: exige motivo
  y queda en el ledger (`params.compuerta_plan`) y en la custodia (acción `excepcion`). No habilita
  la fase de red, cuya compuerta (`platform/c4a/red.py`) no admite excepción.
- La API de biblioteca (`orchestrator.run_audit`) no exige el plan por defecto, para no romper a
  sus consumidores y pruebas; registra igualmente si el plan estaba (`no-exigida (llamada de
  biblioteca)`). La compuerta vive en el flujo (CLI).
