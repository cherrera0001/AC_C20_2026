# evidence/

Evidencia cruda de la auditoría. **El crudo nunca entra a git** (puede traer datos personales o
sensibles); se versionan solo los manifiestos de hashes y el registro de custodia. Este archivo,
`platform/README.md` («Cómo se captura la evidencia») y `.gitignore` describen el mismo y único
mecanismo.

## Qué hay y qué se versiona

| Ruta | Qué es | ¿En git? |
|---|---|---|
| `evidence/<run_id>/SHA256SUMS.txt` | **Manifiesto de integridad canónico.** SHA-256 de **los bytes guardados** en la carpeta de la corrida, formato `sha256sum`, rutas relativas a la carpeta; incluye `MANIFEST.json` | **Sí** |
| `evidence/<run_id>/MANIFEST.json` | Manifiesto de procedencia: cada pieza con `sha256` (contenido original), `sha256_guardado` (bytes guardados), `artefacto` y `copiado` | No (puede traer extractos e identificadores) |
| `evidence/<run_id>/*` (resto) | Crudo de la corrida (salidas de comandos, capturas) | **No** |
| `evidence/registro_s02/` | Copias de la evidencia aportada al registro S02; sus hashes (original y copia) constan en `02_evidencia/registro_s02.json`. Si se sella: `evidence/registro_s02/SHA256SUMS.txt` | Solo `SHA256SUMS.txt` |
| `evidence/CUSTODIA.jsonl` | **Cadena de custodia** append-only: quién, cuándo, qué, hash y acción, encadenada por hash | **Sí** |
| `evidence/README.md`, `evidence/.gitkeep` | Este documento | Sí |

`<run_id>` es `RUN-…` (ciclo estático, `c4a run`), `RED-…` (fase de red, hoy cerrada) o el de
una colecta manual que siga esta misma forma.

## Qué acredita cada hash (principio III)

- `SHA256SUMS.txt` acredita exactamente los bytes persistidos en la carpeta. Verificación externa,
  sin la herramienta: desde `evidence/<run_id>/`, `sha256sum -c SHA256SUMS.txt`; o con la
  herramienta: `python -m c4a custodia sumas --carpeta ../evidence/<run_id>` (detecta además
  archivos no listados).
- En `MANIFEST.json`, `sha256` es el hash del **contenido original** (el archivo del objetivo o la
  salida tal como se recibió, antes de enmascarar) y `sha256_guardado` el de los **bytes
  guardados** (encabezado + salida enmascarada). La salida guardada lleva en su encabezado el hash
  original.
- Una pieza con `copiado: false` **referencia un archivo del objetivo sin copiarlo** (lo declara):
  su `sha256` acredita ese archivo al recolectar y no figura en `SHA256SUMS.txt`.
- Corridas anteriores a esta corrección (2026-11-02) tienen un `SHA256SUMS.txt` con el hash de la
  salida antes de añadir encabezados y rutas relativas al objetivo: **no verifican** sus bytes.
  No se reescriben; si hace falta acreditar su estado actual, se sellan (abajo), lo que acredita
  los bytes a la fecha del sello, no a la de recolección.

## Datos personales y secretos

Al guardar, `from_command` enmascara secretos (contraseñas, tokens, claves) y datos personales
(correo, RUT, teléfono móvil chileno); los extractos de `from_file` se enmascaran igual. El número
de valores enmascarados queda en la pieza (`enmascarados`). Pruebas:
`platform/tests/test_evidencia_integridad.py`.

## Cadena de custodia y cifrado

- Cada `c4a run` registra en `CUSTODIA.jsonl` el hash de su `SHA256SUMS.txt` (acción
  `recolectar`) y, si corrió sin plan, la excepción (`excepcion`). La fase de red registra
  `recolectar`, `parar` y `reanudar`.
- Manual: `c4a custodia registrar --quien … --accion entregar|transferir|verificar … --objeto … --sha256 …`;
  sellar una carpeta: `c4a custodia sellar --carpeta ../evidence/registro_s02 --quien …`.
- Verificar la cadena: `c4a custodia verificar [--objetos]`.
- Cifrado: opcional y **delegado** en `age` (preferida) o `gpg`:
  `c4a custodia cifrar --archivo … --herramienta age --destinatario … --quien …`. Sin la
  herramienta se rechaza; no hay cifrado propio. El cifrado tampoco se versiona. Decisión y
  alternativas: `docs/DECISIONES_DISCREPANCIAS.md`.

## Qué cuenta `04_informe/registro_evidencia.md`

Lo genera `c4a run` (`report.py`) y se **sobrescribe en cada corrida**: lista las piezas de
evidencia (objetos `Evidence`) de la **última** corrida del ciclo estático, tanto las copiadas en
`evidence/<run_id>/` como las referencias sin copia al objetivo. No cuenta los archivos de las
carpetas de colecta manual, ni `evidence/registro_s02/` (eso está en `02_evidencia/registro_s02.md`),
ni las entradas de custodia. «Total: 0» significa que la última corrida no produjo piezas, no que
no exista evidencia en `evidence/`.
