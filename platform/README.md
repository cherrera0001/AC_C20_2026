# C4A — Plataforma de Auditoría de Ciberseguridad de Cumplimiento

Herramienta ejecutable que audita un repositorio o sistema y produce evidencia
verificable, hallazgos clasificados, correlación con CWE/CVSS, controles y
normativas, e informes reproducibles. Primer ciclo: **auditoría estática de
repositorio, de solo lectura**. La fase de red (pentest) permanece tras su
compuerta de autorización y no corre aquí.

Diseño: modular, **sin dependencias externas** (solo librería estándar de
Python 3.10+), para que cualquiera pueda re-ejecutar una auditoría sin instalar
nada. Esa es la base de la reproducibilidad.

## Uso

```bash
cd platform
python3 -m c4a catalog                      # detectores y normativas
python3 -m c4a init      --config config/audit.example.json
python3 -m c4a run       --config config/audit.vt.json
python3 -m c4a run       --config config/audit.vt.json --fail-on ALTO   # corta CI si hay altos abiertos
python3 -m c4a runs      --config config/audit.vt.json
python3 -m c4a reproduce --config config/audit.vt.json --run <RUN-ID>   # por ciclo (hash)
python3 -m c4a verify    --config config/audit.vt.json --run <RUN-ID>   # por hallazgo
python3 -m c4a triage    --config config/audit.example.json --finding <FID> --decision false-positive --reason "..." --by tu-nombre
python3 -m c4a run       --config config/audit.sca-demo.windows.json    # demo SCA (CVE reales vía OSV.dev)
```

### Instalar como comando `c4a` (M4)

`platform/pyproject.toml` declara el paquete `c4a` con el comando `c4a` y **sin
dependencias** en tiempo de ejecución (setuptools solo construye). La base de
conocimiento (`c4a/knowledge/*.json`) viaja dentro del paquete.

```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install .\platform          # o: pip install -e .\platform
.\.venv\Scripts\c4a --help
.\.venv\Scripts\c4a --version
pip install ".\platform[cvss4]"                               # opcional: puntaje CVSS v4.0
```

`--config` se resuelve contra el directorio actual (por defecto
`config/audit.example.json`): desde fuera de `platform/` pásala con su ruta.
`python -m c4a` sigue funcionando sin instalar nada.

En Windows, usa `py -3` o `python` y la config con rutas Windows
(`config/audit.vt.windows.json`). El acceso nativo a `F:\` es más rápido que
leer `/mnt/f` desde WSL.

## El alcance (S01)

`alcance` deja el producto de S01 en archivos nuevos de `scope/`. La herramienta
**propone**; el auditor **corrige** y **firma**. Solo lee `scope/alcance.md` y
`scope/autorizacion.md`; nunca los escribe ni toca la red.

```bash
cd platform
python3 -m c4a alcance proponer  --raiz ..        # borrador: scope/alcance_s01.json + .md
python3 -m c4a alcance compuerta --raiz ..        # firma, completitud y ventana (solo lectura)
python3 -m c4a alcance corregir  --raiz .. --fila <ID> --campo decision --valor excluido --motivo "..." --autor "..."
python3 -m c4a alcance revisar   --raiz .. --autor "..." --motivo "..."
python3 -m c4a alcance firmar    --raiz .. --firmante "..." --motivo "..."
python3 -m c4a alcance verificar --raiz ..        # huella firmada vs. bytes guardados
python3 -m c4a alcance consultar --raiz .. --tipo dominio --valor "..."   # dentro | fuera | pendiente
```

- `alcance_s01.json` es el contenido canónico y determinista; su huella SHA-256 es la que se firma.
- `alcance_s01.firma.json` guarda firmante, fecha, justificación, huella y pendientes al firmar.
  Cualquier corrección posterior anula la firma.
- `alcance_s01.md` es la vista legible, con una sola sección «Pendientes (N)».
- **Firmar el alcance no abre la compuerta de autorización.** Ninguna prueba técnica
  corre sin `scope/autorizacion.md` firmada, completa y con ventana vigente.

Contrato completo: `specs/001-alcance-auditoria/contracts/cli-alcance.md`.

## El registro (S02)

`registro` deja el producto de S02 en archivos nuevos de `02_evidencia/`: lo que se puede
afirmar sobre el activo, cada hecho con su evidencia y su huella, y lo que no consta. La
herramienta **propone**; el auditor **corrige**, **descarta**, **restablece** y **firma**. Lee el
alcance de S01 y la compuerta en solo lectura; no ejecuta pruebas ni toca la red.

```bash
cd platform
python3 -m c4a registro abrir     --raiz ..        # una entrada «no consta» por activo y dominio
python3 -m c4a registro aportar   --raiz .. --activo "..." --dominio <A-…|texto|activo> --afirmacion "..." \
        --resultado positivo --evidencia <ruta> --tipo documental --origen "..." --fecha-recoleccion AAAA-MM-DD --autor "..."
python3 -m c4a registro corregir  --raiz .. --entrada <ID> --campo resultado --valor inconcluso --motivo "..." --autor "..."
python3 -m c4a registro descartar --raiz .. --entrada <ID> --motivo "..." --autor "..."   # restablecer: igual
python3 -m c4a registro revisar   --raiz .. --autor "..." --motivo "..."
python3 -m c4a registro firmar    --raiz .. --firmante "..." --motivo "..."
python3 -m c4a registro verificar --raiz ..        # huella del registro y de cada evidencia
python3 -m c4a registro entregar  --raiz .. --json # entradas vigentes para S03
```

- `registro_s02.json` es el contenido canónico y determinista; su huella SHA-256 es la que se firma.
  `registro_s02.firma.json` guarda firmante, fecha, justificación, huella y cuántas «no consta» había.
  Cualquier escritura posterior anula la firma.
- `registro_s02.md` es la vista legible, con una sola sección «No consta (N)» y otra de rechazos.
- Cada evidencia aportada se copia a `evidence/registro_s02/` (fuera de git) y se registra la huella
  del original y la de la copia guardada. `--sin-copia` declara una referencia sin copia.
- Se rechaza, con su motivo, la evidencia de otro activo, de un dominio fuera del alcance, de una
  corrida sobre otro objetivo, la técnica sin autorización vigente en su fecha y la documental sin
  origen declarado.
- **«No consta» no es «sin hallazgos».** Quiere decir que no se miró o que falta evidencia.
- **Firmar el registro no abre la compuerta de autorización.**

Contrato completo: `specs/002-registro-hechos/contracts/cli-registro.md`.

## El ciclo de productos S03–S10

Cada sprint deja su producto con la misma forma: la herramienta **propone** (`abrir`),
el auditor **corrige** (`corregir` u su acción propia), **revisa** y **firma**; `verificar`
recalcula huellas y `entregar` da la lista vigente al sprint siguiente. Todo es
determinista (mismos insumos → mismos bytes), nada se borra y los archivos previos de
cada carpeta quedan intactos.

```bash
cd platform
python3 -m c4a enunciado abrir --raiz ..     # S03: un riesgo por hecho vigente (03_hallazgos/)
python3 -m c4a cita abrir --raiz ..          # S04: cada riesgo en un marco, con nombre y versión
python3 -m c4a perfil abrir --raiz ..        # S05: seis funciones del NIST CSF 2.0
python3 -m c4a lista abrir --raiz ..         # S06: CIS Controls v8.1 aplicables, partiendo por el inventario
python3 -m c4a encargo abrir --raiz ..       # S07: el trabajo escrito para repetir, SIN firmar (01_plan/)
python3 -m c4a frases abrir --raiz ..        # S08: el mismo resultado para gerencia y para quien corrige
python3 -m c4a borrador abrir --raiz ..      # S09: borrador del informe de cierre (04_informe/)
python3 -m c4a cierre abrir --raiz ..        # S10: exige el borrador FIRMADO (código 5 si no lo está)
```

Lo específico de cada producto:

- **enunciado**: propone condición, consecuencia, criterio y «lo que falta»; un hecho
  negativo lleva nota fija de que no acredita cumplimiento. Firmar exige criterio e
  impacto completados por el auditor.
- **cita** (S04): exige la entrega de S03 (sin ella, código 2 y no escribe nada). Propone
  una cita por riesgo vigente con marco (`ISO-27001:2022`, `NIST-CSF:2.0` o `CIS-v8.1`; la
  versión va en el nombre), control y fundamento: los términos del riesgo (dominio, criterio
  e impacto) que coinciden con un control del catálogo de `platform/c4a/knowledge/`. **La
  correspondencia es una sugerencia explicada, no un dictamen de cumplimiento.** El
  identificador queda `confirmado` solo si consta en ese catálogo; si no, `pendiente-confirmar`
  (sin coincidencias: sin marco ni control, y el auditor los completa). Un marco fuera de los
  tres es «aporte del auditor», con su fuente declarada. Produce `03_hallazgos/citas_s04.json`
  (canónico, lo que se firma), `.firma.json`, `.md` (con una sola sección «Identificadores
  pendientes de confirmar (N)») y una ficha `cita-<id>.md` por cita. Firmar exige marco en
  cada cita vigente y **no abre la compuerta de autorización**. Si la entrega de S03 cambia,
  las acciones del auditor terminan en código 4; firmada, `abrir` también.

  ```bash
  python3 -m c4a cita corregir --raiz .. --cita <C-…> --campo {marco,control,fundamento,fuente} --valor "..." --motivo "..." --autor "..."
  python3 -m c4a cita agregar  --raiz .. --cita <C-…> --marco "..." --control "..." --fundamento "..." [--fuente "..."] --motivo "..." --autor "..."
  python3 -m c4a cita descartar --raiz .. --cita <C-…> --motivo "..." --autor "..."   # restablecer: igual
  python3 -m c4a cita revisar  --raiz .. --autor "..." --motivo "..."
  python3 -m c4a cita firmar   --raiz .. --firmante "..." --motivo "..."
  python3 -m c4a cita verificar --raiz ..         # 0 íntegro · 3 huella/evidencia · 4 entrega de S03 cambiada
  python3 -m c4a cita entregar --raiz .. --json   # citas vigentes para S05
  ```

  Contrato: `specs/004-cita-marco/contracts/cli-cita.md`.
- **perfil** (S05): exige la entrega de S04 (sin ella, código 2 y no escribe nada). Propone
  seis secciones, una por función del NIST CSF 2.0 (Gobernar, Identificar, Proteger,
  Detectar, Responder, Recuperar), y asigna cada cita vigente a una o más funciones: por el
  prefijo NIST de la cita si lo trae; si no, por los términos del dominio del hecho, la
  condición y el fundamento. Cada asignación lleva su fundamento (sugerencia, no dictamen).
  Una función sin riesgos citados queda **«no consta» con su motivo** (heredado: compuerta
  cerrada, solicitud documental, sin evidencia), nunca «sin hallazgos» ni «cumple»; Gobernar,
  Responder y Recuperar añaden que una prueba de red no las acredita. Las citas descartadas o
  con evidencia alterada en S04 se listan aparte y no entran. Produce
  `03_hallazgos/perfil_s05.json`, `.firma.json`, `.md` (una sola sección «Funciones «no consta»
  (N)») y una ficha `perfil-<funcion>.md` por función. Firmar exige las seis síntesis
  **escritas por el auditor** (el borrador de la herramienta no cuenta) y no abre la compuerta.

  ```bash
  python3 -m c4a perfil asignar  --raiz .. --cita <C-…> --funcion Detectar [--adicional] --motivo "..." --autor "..."
  python3 -m c4a perfil asignar  --raiz .. --cita <C-…> --motivo "..." --autor "..."   # sin --funcion: «no asignado»
  python3 -m c4a perfil corregir --raiz .. --funcion Gobernar --campo sintesis --valor "..." --motivo "..." --autor "..."
  python3 -m c4a perfil revisar  --raiz .. --autor "..." --motivo "..."
  python3 -m c4a perfil firmar   --raiz .. --firmante "..." --motivo "..."
  python3 -m c4a perfil verificar --raiz ..         # 0 íntegro · 3 huella/evidencia · 4 cita de S04 cambiada
  python3 -m c4a perfil entregar --raiz .. --json   # seis secciones para S06
  ```

  Contrato: `specs/005-perfil-nist/contracts/cli-perfil.md`.
- **lista** (S06): exige la entrega de S05 (sin ella, código 2). Parte por el inventario: los
  hechos vigentes del registro que llegan como hecho de origen de cada riesgo del perfil. Propone
  los CIS Controls v8.1 (catálogo `knowledge/controls_cis.json`, 18 controles con número y título
  oficial verificados contra la fuente del CIS) cuyos términos coinciden con el dominio y la
  condición de esos hechos; **cada fila cita al menos un hecho ancla y su sección del perfil**. Los
  vacíos («no consta») no anclan: se declaran, y los controles que solo ellos sugerirían quedan como
  «candidatos desde el alcance», fuera de la selección. Un control que requiere políticas, personas o
  procesos queda **«pendiente-documental»** con su nota hasta que un hecho de un dominio documental del
  alcance, con evidencia documental, lo respalde (el cambio se anota en el historial). Un alta a mano
  exige justificación y fuente; fuera del catálogo queda «pendiente-confirmar». Las filas decididas por
  el auditor no se borran: si su ancla cae, se conservan con «ancla no vigente». Seleccionar un control
  **no es prueba de incumplimiento ni de cobertura**. Produce `03_hallazgos/lista_s06.json`,
  `.firma.json`, `.md` (una sola sección «Pendientes (N)») y una ficha `lista-<id>.md` por fila. Firmar
  exige justificación en cada seleccionada y no abre la compuerta.

  ```bash
  python3 -m c4a lista corregir  --raiz .. --fila <L-…> --campo justificacion --valor "..." --motivo "..." --autor "..."
  python3 -m c4a lista descartar --raiz .. --fila <L-…> --motivo "no aplica a este activo" --autor "..."   # recuperar: igual
  python3 -m c4a lista anadir    --raiz .. --control "..." --identificador "..." --justificacion "..." --fuente "..." --motivo "..." --autor "..."
  python3 -m c4a lista revisar   --raiz .. --autor "..." --motivo "..."
  python3 -m c4a lista firmar    --raiz .. --firmante "..." --motivo "..."
  python3 -m c4a lista verificar --raiz ..         # 0 íntegro · 3 huella/evidencia · 4 perfil cambiado o ancla no vigente
  python3 -m c4a lista entregar  --raiz .. --json   # controles seleccionados para S07
  ```

  Contrato: `specs/006-lista-cis/contracts/cli-lista.md`.
- **encargo** (S07): exige la cadena completa S01–S06 (si falta cualquier entrega, código 2 y no
  escribe nada). Propone un paso por sprint y un paso de verificación por dominio, con el tipo de
  evidencia esperada (`documental` o `técnica, solo con la compuerta vigente`) y la huella de su entrega
  de origen. Cada vacío heredado de S03 queda como **condición de la repetición** con su motivo
  (compuerta cerrada, solicitud documental, sin evidencia); nada se rellena. **Sin firma de aprobación**
  (la guía S07 es «sin firmar»): lleva autoría, historial y una huella de integridad del JSON, la vista y
  cada ficha (`01_plan/encargo_s07.integridad.json`). Nunca contiene comandos, direcciones de red,
  puertos ni credenciales, y no abre ni transporta la autorización: la corrida que repite verifica
  `scope/autorizacion.md` por sí misma. Si la cadena cambió, `abrir` termina con 4 y no escribe hasta
  que el auditor decide con `--autor` y `--motivo`; un paso cuyo origen desaparece se conserva como
  «no repetible» (`origen retirado`).

  ```bash
  python3 -m c4a encargo corregir    --raiz .. --paso <E-…> --campo {descripcion,entrada,salida_esperada} --valor "..." --motivo "..." --autor "..."
  python3 -m c4a encargo anadir      --raiz .. --descripcion "..." --entrada "..." --salida "..." --motivo "..." --autor "..."
  python3 -m c4a encargo condicionar --raiz .. --paso <E-…> --condicion "..." --motivo "..." --autor "..."
  python3 -m c4a encargo excluir     --raiz .. --paso <E-…> --motivo "..." --autor "..."   # incluir: igual
  python3 -m c4a encargo verificar   --raiz ..        # 0 íntegro · 3 integridad · 4 origen alterado
  python3 -m c4a encargo entregar    --raiz .. --json # encargo completo para S08
  ```

  Contrato: `specs/007-encargo/contracts/cli-encargo.md`.
- **frases** (S08): exige el encargo (código 2 si falta). Propone la frase de gerencia (un párrafo,
  lenguaje de negocio, sin identificadores de controles ni rutas) y la de quien corrige (huella del
  encargo, fichas, vacíos por causa y condiciones por dominio). Ambas deben decir el mismo resultado:
  `verificar` compara por dimensión (riesgos, vacíos, causas, dominios, controles, pendientes) y una
  corrección que rompe la consistencia se rechaza con el detalle. Cero riesgos se dice «no se
  enunciaron riesgos sobre lo verificado»; «sin hallazgos» y «todo en orden» se rechazan. Firmar exige
  «revisado», ambas frases consistentes y el encargo sin cambios, y **no abre la compuerta**. Con
  inconsistencias, `entregar` termina con 3 (no se entrega a S09).

  ```bash
  python3 -m c4a frases corregir  --raiz .. --frase {gerencia,tecnica} --valor "..." --motivo "..." --autor "..."
  python3 -m c4a frases revisar   --raiz .. --autor "..." --motivo "..."
  python3 -m c4a frases firmar    --raiz .. --firmante "..." --motivo "..."
  python3 -m c4a frases verificar --raiz ..        # 0 · 3 huella o inconsistencia · 4 encargo cambiado
  ```

  Contrato: `specs/008-dos-frases/contracts/cli-frases.md`.
- **borrador** (S09): exige la entrega vigente de S08 (sin ella, código 2 y no escribe
  nada; si una entrega intermedia S01–S07 cambió después del encargo o de las frases,
  código 4). Ensambla encabezado (cliente Comercial Andes Sur SpA), resumen (frase de
  gerencia), desarrollo (riesgos citados, perfil, lista CIS), acciones sin responsables ni
  fechas inventados, vacíos (con el resumen único de las partes «no consta» y su motivo)
  y anexo de trazabilidad: la cadena S01–S08 con huella y estado de firma, y un **enlace
  por afirmación** (ficha o evidencia, huella esperada y entrega de origen). Una
  corrección que omite un identificador, una huella o una ruta del texto propuesto, o que
  introduce un conteo que no consta, se rechaza con la huella que lo decide; el auditor
  puede añadir secciones propias (`agregar`). Firmar exige todas las secciones,
  consistentes y con el anexo verificando; firmado y con el origen cambiado, `abrir`
  termina en 4 salvo que el auditor decida rehacerlo (`--autor --motivo`). Solo archivos
  nuevos en `04_informe/`.

  ```bash
  python3 -m c4a borrador corregir --raiz .. --seccion acciones --valor "..." --motivo "..." --autor "..."
  python3 -m c4a borrador agregar  --raiz .. --titulo "..." --valor "..." --motivo "..." --autor "..."
  python3 -m c4a borrador verificar --raiz ..        # 0 íntegro · 3 huella o enlace · 4 origen alterado
  python3 -m c4a borrador entregar  --raiz .. --json # el borrador completo para S10
  ```

  Contrato: `specs/009-borrador-informe/contracts/cli-borrador.md`.
- **cierre** (S10): exige el borrador **firmado** (ausente → 2; sin firmar → 5). Copia
  sus secciones y arma la **tabla de recorrido**: una entrada por afirmación, con
  sección, ficha o evidencia, la huella que el borrador firmó y la de su entrega. Antes
  del recorrido recalcula cada huella: `no-verifica`, `ilegible` o `pendiente` (referencia
  sin copia) se resuelven con `resolver --modo declarar` (con motivo) o `--modo corregir`
  (tras restaurar los bytes) antes de firmar. Las conclusiones del auditor van con
  `concluir`, identificadas como su texto. El tercero recorre el informe **firmado** y su
  resultado se registra con `cierre registrar` en `04_informe/cierre_s10.recorrido.json`,
  fuera de la firma (la herramienta no simula el recorrido; anota las discrepancias).
  **El cierre no publica ni entrega el informe:** eso es decisión del dueño.

  ```bash
  python3 -m c4a cierre resolver  --raiz .. --entrada T-... --modo declarar --motivo "..." --autor "..."
  python3 -m c4a cierre registrar --raiz .. --tercero "..." --recorridos 10 --verificados 10 --entendido si --observaciones "..."
  python3 -m c4a cierre verificar --raiz ..          # 0 íntegro · 3 huella o enlace sin resolver · 4 origen cambió
  ```

  Contrato: `specs/010-cierre/contracts/cli-cierre.md`.

Especificaciones: `specs/003-enunciado-riesgo/` a `specs/010-cierre/`.

## Cómo funciona el workflow

Cuatro fases, cada una alimenta a la siguiente; todo lo escribe en las carpetas
del laboratorio (`01_plan/ … 04_informe/`, `evidence/`, `.c4a/`):

1. **Alcance** (`scope.py`) — resuelve el objetivo, aplica exclusiones y hace
   cumplir el acceso de SOLO LECTURA (nunca escribe en el objetivo; guarda
   contra path traversal).
2. **Inventario** (`inventory.py`) — recorre el objetivo una vez y describe
   lenguajes, dependencias, contenedores, IaC, CI/CD y archivos sensibles.
3. **Detección + evidencia** (`detectors/`, `evidence.py`) — cada detector
   observa y aporta evidencia con hash; **no concluye el riesgo**.
4. **Riesgo + correlación + reporte** (`risk.py`, `correlation.py`,
   `report.py`) — deriva severidad del CVSS, correlaciona a controles y
   normativas, y escribe los entregables.

El `orchestrator.py` encadena todo y registra una ejecución en el ledger.

## Cómo se integran Skills, MCP y scripts

- **Scripts**: el propio paquete `c4a` es el conjunto de scripts idempotentes
  (inventario, detección, validación de hashes, reportes, reproducción). Cada
  corrida es parametrizable por config y deja registro de ejecución.
- **Skills**: los detectores son la primera encarnación de *skills* de dominio
  (secretos, dependencias, Dockerfile, CI/CD, criptografía, permisos,
  webshells, IaC, SAST ligero y permisos de nube). Añadir una skill = añadir
  una subclase de `Detector` al registro (ver «Detectores»).
- **SCA / CVE** (`sca.py`, implementado): ejecuta `osv-scanner`/`trivy` locales
  o consulta la API de OSV.dev por red, parsea el resultado y genera hallazgos
  con CVE reales. Es el primer conector externo real; los demás (gitleaks,
  escaneo de imágenes, y la fase de red nmap/sslscan tras autorización) quedan
  como enganches marcados, sin fabricar resultados.

## Detectores

Cada detector es una subclase de `Detector` registrada en
`c4a/detectors/__init__.py`; se habilitan con `"detectors": ["all"]` o por id
(`python -m c4a catalog` los lista). Todos observan y aportan evidencia con
hash; ninguno concluye el riesgo.

| id | Qué observa | CWE principales |
|---|---|---|
| `secrets-files` | `.env` versionados y credenciales embebidas (con entropía, N3) | 798, 312, 200 |
| `dependencies` | higiene de dependencias (rangos de versión sin fijar; sin inventar CVE) | 1104, 1395 |
| `dockerfile` | imagen flotante, root, descarga sin verificar | 829, 250, 494 |
| `cicd` | acciones sin fijar por SHA, `pull_request_target` | 829 |
| `crypto-config` | hash/cifrado débil, TLS desactivado, `http://` | 327, 319 |
| `permissions` | archivos world-writable (solo POSIX) | 732 |
| `php-shell` | ejecución remota y webshells en PHP/Python | 78, 94, 98, 502, 434 |
| `iac` (M5) | Terraform y Kubernetes: red abierta, almacenamiento público, cifrado/TLS/logging, privilegios de contenedor, RBAC | 668, 732, 311, 319, 778, 250, 829, 269 |
| `sast` (M5) | SAST ligero JS/TS, Python, PHP y Java: SQLi, XSS, comandos, eval, deserialización, TrustManager, depuración | 89, 79, 78, 95, 502, 295, 489 |
| `cloud-iam` (M5) | IAM en archivos: AWS (JSON/Terraform), GCP (bindings), Azure (roles); nunca cuentas ni red | 269, 668 |

Alcance, reglas con su CWE y control ISO 27001:2022, fixtures, controles de
falso positivo y talla de los detectores de M5: `docs/detectores/iac.md`,
`docs/detectores/sast.md` y `docs/detectores/nube.md`. Controles de falso
positivo comunes: comentarios (`#`, `//`, `/* */`), marcador `c4a:ignore`/`nosec`
y confianza indirecta → `requires-validation`. Fixtures sintéticos en
`examples/detectores-m5/`.

## Cómo se captura la evidencia

`evidence.py` registra cada pieza con identificador, tipo, fuente, ubicación,
fecha, **hash SHA-256**, responsable, alcance, estado, resultado y nivel de
confianza (directa/indirecta). Mecanismo único (igual en `../evidence/README.md`
y `../.gitignore`):

- `evidence/<run_id>/SHA256SUMS.txt` — **manifiesto de integridad canónico**: hash
  de **los bytes guardados** en la carpeta (incluido `MANIFEST.json`), formato
  `sha256sum`. Verificación externa: `sha256sum -c SHA256SUMS.txt` desde la carpeta,
  o `python -m c4a custodia sumas --carpeta ../evidence/<run_id>`. **Se versiona.**
- `evidence/<run_id>/MANIFEST.json` — procedencia: `sha256` (contenido original),
  `sha256_guardado` (bytes guardados), `artefacto`, `copiado`. Una pieza
  `copiado: false` referencia un archivo del objetivo sin copiarlo y lo declara.
  Queda local (puede traer extractos).
- `evidence/CUSTODIA.jsonl` — cadena de custodia append-only (quién, cuándo, qué,
  hash, acción), encadenada por hash (`custodia.py`). **Se versiona.**
- `evidence/registro_s02/` — copias de S02; sus hashes constan en
  `02_evidencia/registro_s02.json`; se puede sellar con `custodia sellar`.
- El crudo nunca entra a git. Secretos y datos personales (correo, RUT, teléfono)
  se enmascaran al guardar.

Corrección del principio III (2026-11-02): `from_command` hasheaba la salida antes
de añadir encabezados, así que `SHA256SUMS.txt` no verificaba el archivo guardado.
Ahora el hash publicado es el de los bytes persistidos (escritos en binario) y el
original queda aparte. Las corridas previas no se reescriben.

`04_informe/registro_evidencia.md` cuenta las piezas (`Evidence`) de la **última**
corrida del ciclo estático, copiadas o referenciadas; no cuenta colectas manuales,
`registro_s02` ni la custodia.

### Custodia y cifrado (#23)

```bash
cd platform
python3 -m c4a custodia verificar [--objetos]                    # recalcula la cadena
python3 -m c4a custodia sumas    --carpeta ../evidence/<run_id>  # verifica SHA256SUMS.txt
python3 -m c4a custodia sellar   --carpeta ../evidence/registro_s02 --quien "..."
python3 -m c4a custodia registrar --quien "..." --accion entregar --objeto <ruta> --sha256 <hash>
python3 -m c4a custodia cifrar   --archivo <ruta> --herramienta age --destinatario <clave> --quien "..."
```

El núcleo sigue sin dependencias: el cifrado es **opcional y delegado** en `age`
(preferida) o `gpg`; sin la herramienta se rechaza, sin cifrado propio. Decisión y
alternativas: `../docs/DECISIONES_DISCREPANCIAS.md`.

## Cómo se clasifica un hallazgo

Tipo (`compliance | control | technical | risk | evidence`), severidad
(`CRITICO … INFORMACIONAL`, más `REQUIERE-VALIDACION` y `NO-REPRODUCIDO`),
estado del ciclo de vida (`detected → requires-validation → validated →
reproduced …`) y confianza. La severidad se **deriva del CVSS calculado**, no de
una opinión. La prioridad combina severidad técnica con impacto de cumplimiento:
una obligación exigible (p. ej. Ley 21.663) escala por encima de un CVSS alto
sin encuadre.

## Cómo se relaciona con CVE, CWE, CVSS y normas

- **CVSS**: la versión objetivo es **v4.0** (`scope/alcance.md` §7). `cvss.py`
  calcula el puntaje base v3.1 de la línea base de cada detector con la fórmula
  oficial de FIRST, y ese bloque se conserva rotulado como v3.1. En la Fase 3,
  `correlation.py` agrega a cada hallazgo un bloque `cvss_v4` (versión, vector, vector
  de origen, origen y estado). El vector v4.0 se transcribe del v3.1 con una regla
  registrada (`../docs/DECISIONES_DISCREPANCIAS.md`, D-05) y queda **VALIDAR**. El
  puntaje lo calcula `cvss4.py` con el paquete opcional `cvss`; sin el paquete queda
  «no calculado», nunca inventado. La severidad y la prioridad siguen derivándose de v3.1.
- **CWE**: cada detector asigna CWE justificadas (catálogo en `knowledge/`).
- **Normas/controles**: `correlation.py` usa un mapa curado CWE→control→norma y
  solo adjunta normativas que la config declaró aplicables.
- **Catálogos (M3)**: ISO/IEC 27001:2022 Anexo A completo
  (`knowledge/iso27001_2022_anexo_a.json`, 93 controles en 4 temas, solo identificador y
  título), NIST CSF 2.0 (`knowledge/nist_csf_2_0.json`, 6 funciones, 22 categorías, 106
  subcategorías) y las leyes 21.663 y 21.719 por artículo (`knowledge/leyes_cl.json`, con
  enlace oficial a BCN por artículo y fecha de verificación). Cada catálogo declara
  fuente, versión y condición de uso, y deja su revisión humana **pendiente** para que
  la firme el auditor. `controls_iso27001.json` sigue siendo la selección de 12 controles
  del ciclo estático, que usan S01 y S04.
- **Perfil normativo por encargo**: en la config, `"perfil_normativo": "<nombre>"`
  (ver `knowledge/perfiles_normativos.json` o `c4a catalog`) reemplaza a `"normativas"`.
  Solo esas normativas se correlacionan y aparecen en las matrices. Opcionales:
  `"aplicabilidad_legal": {"LEY-21663": "<fundamento>"}` para declarar por qué la ley
  aplica al sujeto auditado (sin esto, la aplicabilidad queda VALIDAR);
  `"fecha_referencia": "AAAA-MM-DD"` para juzgar si una ley rige;
  `"controles_matriz": "anexo-a"` para que la matriz por control use los 93 controles.
- **Artículo legal**: la ficha y la matriz lo muestran solo si una correspondencia
  control→artículo del catálogo lo respalda. Si no, **VALIDAR**. La Ley 21.719 se rotula
  «brecha/preparación» mientras no rija (vigencia 2026-12-01).
- **Cumplimiento (principio II)**: la severidad no produce un dictamen. Cada control
  queda `no-evaluado` («pendiente de validación») con su conteo de observaciones
  técnicas; el dictamen lo firma el auditor.
- **CVE**: correlación REAL por SCA (`sca.py`), no inventada. Si hay motor
  habilitado —`osv-scanner` o `trivy` locales, o la API de OSV.dev por red
  (opt-in)— se generan hallazgos con CVE reales, su peor CVSS y evidencia de la
  herramienta. Si no hay motor, se degrada con honestidad: «revisión manual».
  Config en el bloque `"sca"` (desactivado por defecto). Demostrado contra
  OSV.dev: `lodash@4.17.4` → 8 CVE, `minimist@1.2.0` → CVE-2020-7598 (CVSS 9.8).

## Cómo se genera el reporte

`report.py` escribe: resumen ejecutivo, informe técnico, plan de remediación,
reporte de riesgos, mapa CVE/CWE/CVSS, matriz de normativas, registro de
evidencia, de reproducción y de triaje, más un índice. En `03_hallazgos/` deja
una ficha por hallazgo y la `matriz_cumplimiento.csv` **canónica**, por hallazgo, con
las columnas de `docs/AUDIT_PROMPT.md` (`id, hallazgo, control_iso, ley_articulo,
brecha, severidad, prioridad, accion`). La vista por control queda en
`04_informe/matriz_controles.csv` y `matriz_normativas.md`. En `02_evidencia/` deja el
`inventario.json`. `htmlmap.py` genera `04_informe/mapa.html`: un mapa de
evidencia y resultados navegable, de un solo archivo sin red (tiles de
severidad, hallazgos con su detalle, filtro por texto/severidad y claro/oscuro).
Para integración con CI y code scanning, `sarif.py` emite
`04_informe/hallazgos.sarif.json` (SARIF 2.1.0); `--fail-on <sev>` corta el
pipeline con código de salida !=0 si queda algún hallazgo abierto en o sobre esa
severidad (los falsos positivos triados no cuentan).

## Cómo se reproduce una auditoría

Dos niveles:

- **Por ciclo** (`reproduce`): cada corrida calcula un `result_hash` a partir
  **solo del contenido** (ids de hallazgo deterministas + hashes de evidencia),
  nunca de relojes ni rutas. Re-ejecuta y compara: si el objetivo no cambió, el
  hash coincide; si cambió, lista qué hallazgos aparecen o desaparecen. Los
  hallazgos de SCA se excluyen del hash porque dependen de una base externa.
- **Por hallazgo** (`verify`, `reproduction.py`): re-ejecuta la comprobación de
  cada hallazgo de forma nativa (re-lee el componente, re-calcula su hash y
  re-corre el mismo detector acotado a ese archivo) y lo marca `reproduced`,
  `not-reproduced` o `external` (CVE, se re-verifica re-escaneando). Determinista
  y multiplataforma; no depende de que exista grep. Resultado en
  `.c4a/verify/<run_id>.json`.

Todo queda en el ledger append-only `.c4a/runs.jsonl`.

## Cómo entra la revisión humana (triaje)

`triage.py` + el subcomando `triage` guardan la decisión de un humano sobre un
hallazgo —`false-positive`, `accepted-risk` o `confirmed`— en `triage.json`,
indexada por el id determinista del hallazgo. En cada corrida la plataforma
aplica el triaje: cambia el estado, separa *abiertos* de *triados* y deja
`registro_triaje.md` con quién decidió y por qué. El triaje no altera el
`result_hash` (cambia estado, no severidad), así que la reproducibilidad del
análisis estático se preserva. Es la encarnación de «detección ≠ conclusión»:
el detector observa, el humano concluye, y la conclusión persiste entre corridas.

## Cómo se comparan corridas: línea base, diff y tendencia (M2)

`baseline.py` + los subcomandos `baseline`, `diff` y `tendencia`. Solo leen lo
que ya está registrado en `.c4a/` (el ledger `runs.jsonl` y los hallazgos de cada
corrida en `.c4a/findings/<run_id>.json`); no re-ejecutan detectores, no tocan el
objetivo, no cambian el `result_hash` de ninguna corrida ni escriben en
`triage.json`.

```bash
cd platform
python3 -m c4a baseline  --config config/audit.vt.json --fijar <RUN-ID> --por tu-nombre --motivo "..."
python3 -m c4a baseline  --config config/audit.vt.json                 # muestra la línea base fijada
python3 -m c4a diff      --config config/audit.vt.json --base <RUN-ID> --run <RUN-ID>
python3 -m c4a diff      --config config/audit.vt.json                 # base fijada vs última corrida
python3 -m c4a tendencia --config config/audit.vt.json
```

**Línea base.** Es una corrida registrada en el ledger, elegida por el auditor:
con `--base` en cada `diff` o fijada con `baseline --fijar` (queda en
`.c4a/baseline.json`, con quién la fijó, cuándo y por qué; los cambios se agregan
a un historial, no se borran). Una corrida que no está en el ledger, o cuyos
hallazgos no se guardaron, se rechaza: no se compara contra algo que no consta.

**Diff.** La clave es el **id determinista del hallazgo** (el mismo que usa el
triaje). Con B = ids de la línea base y R = ids de la corrida:

- **nuevos** = R − B: aparecen en la corrida y no en la línea base;
- **conocidos** = R ∩ B: estaban y siguen;
- **resueltos** = B − R: estaban y **ya no se observan** en la corrida. «Resuelto»
  aquí quiere decir *no re-detectado*; no acredita remediación (eso lo confirma
  `verify` o el auditor).

Cada hallazgo se lista con su severidad y su **estado de triaje**: la decisión
vigente en `triage.json` si existe (`false-positive`, `accepted-risk`,
`confirmed`) o, si no, «sin-triar». El triaje viaja con el id, así que un
hallazgo conocido conserva su decisión. Salida: resumen en consola,
`.c4a/diff/<base>_vs_<run>.json` y la vista legible `04_informe/diff_corridas.md`
(archivo propio, fuera de los informes que regenera `run`).

**Tendencia de cumplimiento — definición.** No es un porcentaje de cumplimiento
ni un dictamen: la herramienta no concluye «cumple» (constitución, principio II;
«sin hallazgos» no implica «cumple»). Es la **serie, en el orden del ledger, de
conteos observables por corrida registrada**:

| Columna | Qué cuenta (por corrida) |
|---|---|
| `hallazgos` | total de hallazgos guardados de la corrida |
| `abiertos[severidad]` | hallazgos que no están descartados (`false-positive`) ni con riesgo aceptado (`accepted-risk`), por severidad |
| `triados[decisión]` | hallazgos con estado de triaje `false-positive`, `accepted-risk` o `validated` (confirmado) en esa corrida |
| `controles_con_observaciones` | controles distintos citados por los hallazgos de la corrida (los que la matriz marca «con-observaciones») |
| `controles_no_evaluados` | filas de la matriz de esa corrida (`controls_evaluated` del ledger) menos las con observaciones; quedan «no-evaluado», nunca «cumple» |
| `nuevos` / `resueltos` | contra la corrida anterior **con datos** de la serie (la primera no tiene) |
| `Δ abiertos` | diferencia de abiertos totales contra esa misma corrida anterior |

Reglas: solo entran corridas registradas en el ledger; una corrida del ledger sin
hallazgos guardados aparece como «sin datos» y no se rellena ni se interpola; no
se proyecta hacia adelante, no se calculan pendientes ni promedios, y con una sola
corrida no hay variación que mostrar. Salida: consola, `.c4a/tendencia.json` y
`04_informe/tendencia_corridas.md`.

## Coherencia entre entregables y revisión por un segundo par (#33)

`c4a coherencia comprobar --raiz ..` cruza, sin escribir en ellos, los ids y totales de
las fichas `03_hallazgos/F-*.md`, la matriz canónica, el informe técnico, el plan de
remediación, el resumen ejecutivo y el registro de evidencia (siete comprobaciones,
C1–C7, incluida la huella de cada evidencia citada en una ficha). Cada una termina en
«coincide», «discrepa» o «no consta»; deja la vista en `04_informe/coherencia.md` y
sale con 3 si algo no cuadra.

`c4a coherencia revisar --revisor R --autor A --resultado aprobado|con-observaciones|rechazado --motivo M`
registra en `04_informe/revision_par.json` (append-only) la revisión que **declara** una
persona: rechaza revisor = autor y guarda la huella de cada entregable revisado.
`c4a coherencia estado` informa si la última revisión sigue vigente o quedó «vencida»
porque un entregable cambió después. La herramienta no revisa por nadie.

La prioridad combinada se muestra con coma decimal en las vistas legibles; el CSV y los
puntajes CVSS conservan el punto (revisión de castellano, `docs/REVISION_CASTELLANO.md`).

## Cómo se evita la sobreespeculación

- La detección se separa de la conclusión: un detector observa, otro rol valida.
- Los hallazgos de confianza indirecta nacen en `requires-validation`.
- No se afirma «seguro» sin evidencia; se registra la incertidumbre y los
  posibles falsos positivos en las notas.
- No se inventan CVEs ni resultados de herramientas no ejecutadas.
- Controles de falso positivo en origen: se ignoran coincidencias en comentarios,
  se exige entropía mínima a los valores de secreto (un `password=example` no es
  secreto), y se respeta un marcador en línea `# c4a:ignore` (estilo `nosec`).
  Lo que el control no decide, lo decide el humano con el triaje.

## Cómo se controla el acceso

- Solo lectura sobre el objetivo; la plataforma jamás escribe en él.
- Guarda contra salir del directorio objetivo (path traversal).
- La fase de red exige `scope/autorizacion.md` firmado (Ley 21.459) y NO forma
  parte de este ciclo.
- El ledger es append-only: no se borran registros de auditoría.

### Compuerta de fases (#21)

`c4a run` y `c4a reproduce` no avanzan a la Fase 2 sin `01_plan/plan.md` (código 4,
sin escribir nada). Excepción **solo del ciclo estático** (sin red):
`--sin-plan "<motivo>"`, que queda en el ledger (`params.compuerta_plan`) y en la
custodia. La API `orchestrator.run_audit` no la exige por defecto (consumidores y
pruebas), pero registra si había plan.

### Fase de red: preparada y cerrada (#35, #36)

`red.py` evalúa la compuerta leyendo `scope/autorizacion.md` (FIRMADA, partes,
rango, hosts, exclusiones, ventana con zona horaria, IP de origen, contacto, firma
y vigencia) y `scope/alcance.md` (§6.3 lista blanca; §5/§6.4 prohibidas). No infiere
valores; todo faltante o vencido cierra con motivo. Parada por archivo
(`.c4a/red/STOP`) y por criterio de impacto; evidencia con hash de bytes guardados
y custodia. **No hay ejecutor real ni subcomando que ejecute**: el ejecutor por
defecto se niega. Especificación: `../docs/ESPEC_COMPUERTA_RED.md`.

```bash
python3 -m c4a red compuerta --raiz .. [--objetivo X] [--tecnica enumeracion] [--json]   # ABIERTA/CERRADA
python3 -m c4a red parar     --raiz .. --motivo "..." --quien "..."
python3 -m c4a red reanudar  --raiz .. --motivo "..." --quien "..."
```

## Estructura del código

```
platform/
  c4a/
    cli.py  orchestrator.py  config.py  scope.py  inventory.py  alcance.py
    evidence.py  ledger.py  model.py  cvss.py  risk.py  correlation.py  report.py
    sca.py  reproduction.py  baseline.py  triage.py  sarif.py  htmlmap.py  cvss4.py
    red.py  custodia.py  fases.py  coherencia.py  cli_red.py  cli_coherencia.py
    registro.py  enunciado.py  cita.py  perfil.py  lista.py  encargo.py  frases.py
    borrador.py  cierre.py   (productos S02–S10)
    detectors/  (secrets_files, dependencies, dockerfile, cicd, crypto_config, permissions,
                 php_shell, iac, sast, cloud_iam, _fuente)
    knowledge/  (cwe.json, cwe_map.json, controls_iso27001.json, normativas.json,
                 iso27001_2022_anexo_a.json, nist_csf_2_0.json, leyes_cl.json,
                 perfiles_normativos.json)
  config/   (audit.example.json, audit.vt*.json, audit.sca-demo.windows.json)
  examples/ (vuln-demo/ — fixture con dependencias vulnerables para el SCA)
  tests/    (una prueba por historia de cada sprint, test_<x>_us1..us4.py y test_<x>_cli.py,
             con fixtures sintéticos rotulados; más las de plataforma: test_smoke, test_cvss*,
             test_sca, test_detectors_*, test_catalogos, test_matriz, test_baseline,
             test_red, test_custodia, test_fases, test_coherencia, …)
  pyproject.toml  (M4: comando `c4a` instalable, sin dependencias)
```

## Pruebas

```bash
cd platform && python3 -m unittest discover -s tests -v
```

## Equipo e instrumental

Esta plataforma es el núcleo del instrumental C4A. Los roles que la operan (agente
propone, auditor humano firma), los skills (`auditoria-php`, `diagnostico-curso`,
`correlacion-cumplimiento`, `evidencia-integridad`, `speckit-*`), los MCP configurados
(REA, Playwright) y los scripts locales de diagnóstico (`tools/`) están definidos en
[`../docs/EQUIPO_C4A.md`](../docs/EQUIPO_C4A.md) y justificados por fase en
[`../docs/CATALOGO_HERRAMIENTAS_AUDITORIA.md`](../docs/CATALOGO_HERRAMIENTAS_AUDITORIA.md).
