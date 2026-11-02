# Detector `sast` — SAST ligero por lenguaje

Issues: #16 (investigación) y #15 (implementación). Código:
`platform/c4a/detectors/sast.py`. Pruebas: `platform/tests/test_detectors_m5.py`.
Fixtures sintéticos: `platform/examples/detectores-m5/sast/`.

## Propósito y límites

Coincidencia de patrones **por línea**, sin AST ni análisis de flujo de datos
(solo librería estándar). El detector observa *sumideros* peligrosos; sube la
confianza a **directa** solo cuando una *fuente* de entrada externa aparece en
la misma línea (`req.query`, `request.args`, `$_GET`, `getParameter`…). En otro
caso queda **indirecta** y nace en `requires-validation`: el auditor valida el
flujo con una herramienta de flujo (Semgrep, CodeQL) o a mano. No concluye el riesgo.

No repite lo ya cubierto:

| Ya cubierto por | Qué |
|---|---|
| `php-shell` | system/exec/eval/unserialize/include en PHP; os.system, subprocess, eval/exec y pickle en Python |
| `crypto-config` | hash/cifrado débil; TLS desactivado (`verify=False`, `rejectUnauthorized:false`, `CURLOPT_SSL_VERIFYPEER`) |
| `secrets-files` (N3) | credenciales embebidas con entropía |

## Lenguajes iniciales y justificación

| Lenguaje | Extensiones | Por qué |
|---|---|---|
| JavaScript/TypeScript | `.js .jsx .mjs .cjs .ts .tsx .vue` | Stack más frecuente en los objetivos (Next.js/Turbo en las exclusiones de config, plataforma de concientización); sin cobertura previa. |
| PHP | `.php .phtml .inc` | Auditoría del curso/VT en PHP; `php-shell` cubre ejecución, faltaban SQLi y XSS. |
| Python | `.py .pyw` | Plataforma propia y scripts del laboratorio; faltaban SQLi, `yaml.load` y depuración activa. |
| Java | `.java` | Auditoría móvil: el código decompilado de APK (jadx) es Java; Runtime.exec, deserialización y TrustManager permisivo son clásicos de Android. |

Kotlin, Go y C# quedan para una iteración posterior.

## Reglas iniciales

| Regla | Sumidero observado | CWE | Control ISO 27001:2022 |
|---|---|---|---|
| `js-sql-injection`, `py-sql-injection`, `php-sql-injection`, `java-sql-injection` | literal con `SELECT…FROM`, `INSERT INTO`, `UPDATE…SET`, `DELETE FROM` + concatenación/interpolación (`${}`, `+`, `.`, f-string, `%`, `.format`, `String.format`) | CWE-89 | A.8.28, A.8.26 |
| `js-xss-sink` | `innerHTML/outerHTML =`, `document.write`, `insertAdjacentHTML`, `dangerouslySetInnerHTML`, `v-html` (no literal fijo) | CWE-79 | A.8.28, A.8.26 |
| `php-xss-echo` | `echo`/`print`/`<?=` con `$_GET…` sin `htmlspecialchars`/`htmlentities`/`esc_html` | CWE-79 | A.8.28, A.8.26 |
| `js-cmd-injection` | `exec/execSync` o `shell: true` con argumento dinámico, en archivos que importan `child_process` | CWE-78 | A.8.28 |
| `java-cmd-injection` | `Runtime.getRuntime().exec(` / `new ProcessBuilder(` con concatenación o entrada | CWE-78 | A.8.28 |
| `js-code-injection` | `eval(`, `new Function(`, `setTimeout/setInterval("…")` (no literal) | CWE-95 | A.8.28 |
| `js-insecure-deser` | `node-serialize`, `serialize-to-js`, `funcster`, `unserialize(` | CWE-502 | A.8.28 |
| `java-insecure-deser` | `new ObjectInputStream(`, `.readObject()`, `XMLDecoder` | CWE-502 | A.8.28 |
| `py-yaml-load` | `yaml.load`/`load_all` sin `SafeLoader`, `yaml.unsafe_load` | CWE-502 | A.8.28 |
| `java-trust-all` | `checkServerTrusted/checkClientTrusted` vacío, `ALLOW_ALL_HOSTNAME_VERIFIER`, `NoopHostnameVerifier`, verificador que devuelve `true` | CWE-295 | A.8.24, A.8.28 |
| `py-debug-enabled` | `app.run(debug=True)` (directa), `DEBUG = True` (indirecta) | CWE-489 | A.8.31, A.8.9 |

Justificación de las CWE: son las entradas base de MITRE para cada sumidero
(CWE-89 SQLi, CWE-79 XSS, CWE-78 OS command, CWE-95 eval injection, CWE-502
deserialización, CWE-295 validación de certificados, CWE-489 código de
depuración activo). Se evitan las categorías (p. ej. CWE-74) porque no se
pueden mapear a un control concreto. A.8.26 (requisitos de seguridad de las
aplicaciones) y A.8.31 (separación de entornos) aún no están en
`controls_iso27001.json` (M3).

## Fixtures

`examples/detectores-m5/sast/`: un `positivo` y un `negativo` por lenguaje
(`.js`, `.py`, `.php`, `.java`), rotulados «FIXTURE SINTÉTICO». Los negativos
usan consultas parametrizadas, `textContent`, `yaml.safe_load`,
`htmlspecialchars`, `ProcessBuilder` con argumentos separados, comentarios
`//`, `#` y `/* */`, `RegExp.exec` y `c4a:ignore`. En la prueba, en línea:
`eval`/`exec` dentro de un literal de texto y un archivo `*.test.js`.

## Controles de falso positivo

1. Comentarios de línea y de bloque (`/* */` en JS/Java/PHP) no cuentan; `c4a:ignore`/`nosec`/`noqa` suprime la línea.
2. `eval(`/`exec(` dentro de un literal de texto (incluido template literal) no se marca; las interpolaciones `${…}` sí cuentan como código.
3. `RegExp.prototype.exec` (`.exec(`) no es `child_process.exec`; la regla exige importar `child_process`.
4. Se omiten código de prueba (`tests/`, `__tests__/`, `*.test.*`, `*.spec.*`, `test_*.py`, `*Test.java`), dependencias de terceros (`vendor/`, `third_party/`, `node_modules/`, `dist/`, `build/`), `*.min.js`, `*.bundle.js`, `*.d.ts` y líneas de más de 600 caracteres (minificado).
5. Asignaciones literales fijas (`innerHTML = ''`, `eval("…")` constante) no se marcan.
6. En la autoauditoría se excluyen `examples/`, `tests/`, `detectors/` (N3) y `.audit-tools/` (herramientas externas ignoradas por git; ver ROADMAP M5).

## Talla estimada

**L** (historia #15): 4 lenguajes, 14 reglas, controles de FP y pruebas. La
investigación (#16) es **S**. Un SAST con flujo de datos real (taint) sería
**XXL** y se recomienda delegarlo a un conector (Semgrep/CodeQL) que degrade con
honestidad si no está instalado.
