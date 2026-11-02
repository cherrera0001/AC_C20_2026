"""Detector: SAST ligero por lenguaje (JavaScript/TypeScript, Python, PHP, Java).

Coincidencia de patrones por línea, sin AST ni flujo de datos: el detector
OBSERVA sumideros peligrosos y sube la confianza a «direct» solo cuando la
fuente de entrada (req.query, $_GET, request.args, getParameter…) aparece en la
misma línea. Alcance y justificación de lenguajes en
``platform/docs/detectores/sast.md``.

No repite lo que ya cubren otros detectores:
  - php-shell: ejecución de comandos/eval/unserialize en PHP y os.system,
    subprocess, eval/exec y pickle en Python.
  - crypto-config: hash/cifrado débil y TLS desactivado (verify=False,
    rejectUnauthorized:false, CURLOPT_SSL_VERIFYPEER).
  - secrets-files: credenciales embebidas.

Reglas:
  js-sql-injection, py-sql-injection, php-sql-injection, java-sql-injection (CWE-89)
  js-xss-sink, php-xss-echo (CWE-79)
  js-cmd-injection, java-cmd-injection (CWE-78)
  js-code-injection (CWE-95)
  js-insecure-deser, java-insecure-deser, py-yaml-load (CWE-502)
  java-trust-all (CWE-295)
  py-debug-enabled (CWE-489)
"""
from __future__ import annotations

import re
from typing import Dict, List, Optional, Tuple

from ..model import Finding
from ._fuente import emitir, en_string, enmascarar_bloques, extracto, linea_viva, sin_comentario_final
from .base import Detector, DetectorContext

_MAX_HITS = 12
_MAX_LINE = 600  # líneas más largas: código minificado o generado, se omiten

_LANG_EXT = {
    "js": (".js", ".jsx", ".mjs", ".cjs", ".ts", ".tsx", ".vue"),
    "py": (".py", ".pyw"),
    "php": (".php", ".phtml", ".inc"),
    "java": (".java",),
}
_SKIP_PATH = re.compile(r"(^|/)(vendor|third_party|bower_components|node_modules|dist|build)/|\.min\.js$|\.bundle\.js$|\.d\.ts$", re.I)
# Código de prueba: no es superficie expuesta y abunda en eval/SQL de juguete (control de FP).
_TEST_PATH = re.compile(r"(^|/)(tests?|__tests__|spec|fixtures?)/|[._-](test|spec)\.(js|jsx|mjs|cjs|ts|tsx|py)$|(^|/)test_[^/]+\.py$|Test\.java$", re.I)

_SQL = re.compile(r"""(?i)["'`]\s*(SELECT\s.+?\sFROM|INSERT\s+INTO|UPDATE\s+\w+\s+SET|DELETE\s+FROM)\b""")

_INPUT = {
    "js": re.compile(r"\b(req|request)\.(query|body|params|headers|cookies)\b|\blocation\.(hash|search|href)\b|"
                     r"\bdocument\.(URL|cookie|referrer|location)\b|\bwindow\.name\b|\bprocess\.argv\b|\bevent\.data\b"),
    "py": re.compile(r"\brequest\.(args|form|values|json|GET|POST|data|cookies|headers|query_params)\b|\bsys\.argv\b|\binput\("),
    "php": re.compile(r"\$_(GET|POST|REQUEST|COOKIE|SERVER|FILES)\b"),
    "java": re.compile(r"\bgetParameter(Values|Map)?\s*\(|\bgetHeader\s*\(|\bgetQueryString\s*\(|@RequestParam|@PathVariable|\bgetInputStream\s*\("),
}

# Construcción dinámica de SQL por lenguaje.
_SQL_DYN = {
    "js": re.compile(r"\$\{|[\"'`]\s*\+\s*[\w(]|\+\s*[\"'`]"),
    "py": re.compile(r"""(\bf["']|\bf\"\"\"|["']\s*%\s*[\w(]|\.format\s*\(|["']\s*\+\s*\w|\+\s*["'])"""),
    "php": re.compile(r"""("[^"]*\$\w|["']\s*\.\s*\$|\$\w+\s*\.\s*["'])"""),
    "java": re.compile(r"""["']\s*\+\s*\w|\w\s*\+\s*["']|String\.format\s*\("""),
}

_JS_XSS = re.compile(r"\.(innerHTML|outerHTML)\s*\+?=(?!=)|\bdocument\.write(ln)?\s*\(|\.insertAdjacentHTML\s*\(|dangerouslySetInnerHTML|\bv-html\s*=")
_JS_XSS_LITERAL = re.compile(r"""(innerHTML|outerHTML)\s*=\s*(["'])[^"'`$+]*\2\s*;?\s*$""")
_JS_CHILD = re.compile(r"""(require\s*\(\s*['"](node:)?child_process['"]|from\s+['"](node:)?child_process['"])""")
_JS_EXEC = re.compile(r"(?<![\w.])(exec|execSync)\s*\(|\b(child_process|cp|childProcess)\.(exec|execSync)\s*\(|\bshell\s*:\s*true\b")
_JS_DYN_ARG = re.compile(r"\$\{|[\"'`]\s*\+|\+\s*[\"'`\w]")
_JS_EVAL = re.compile(r"(?<![\w.])eval\s*\(|\bnew\s+Function\s*\(|\bset(Timeout|Interval)\s*\(\s*[\"'`]")
_JS_EVAL_LITERAL = re.compile(r"""(?<![\w.])eval\s*\(\s*(["'])[^"'+$]*\1\s*\)""")
_JS_DESER = re.compile(r"""(require\s*\(\s*['"](node-serialize|serialize-to-js|funcster)['"]|\bunserialize\s*\()""")

_PHP_XSS = re.compile(r"(?i)^\s*(echo|print)\b|<\?=")
_PHP_ESCAPE = re.compile(r"(?i)\b(htmlspecialchars|htmlentities|esc_html|esc_attr|strip_tags|intval|json_encode|e)\s*\(")
_PHP_SQL_CALL = re.compile(r"(?i)\b(mysql_query|mysqli_query|pg_query|sqlite_query)\s*\(|->(query|exec|prepare)\s*\(")

_PY_YAML = re.compile(r"\byaml\.(load|load_all)\s*\(|\byaml\.unsafe_load\s*\(")
_PY_YAML_SAFE = re.compile(r"Loader\s*=\s*(yaml\.)?(Safe|CSafe|Base)Loader")
_PY_DEBUG = re.compile(r"\.run\s*\(.*\bdebug\s*=\s*True\b|^\s*DEBUG\s*=\s*True\b")

_JAVA_EXEC = re.compile(r"\bRuntime\.getRuntime\(\)\s*\.exec\s*\(|\bnew\s+ProcessBuilder\s*\(")
_JAVA_SQL_CALL = re.compile(r"\b(executeQuery|executeUpdate|execute|addBatch|createQuery|createNativeQuery)\s*\(")
_JAVA_DESER = re.compile(r"\bnew\s+ObjectInputStream\s*\(|\.readObject\s*\(\s*\)|\bXMLDecoder\s*\(")
_JAVA_TRUST = re.compile(
    r"ALLOW_ALL_HOSTNAME_VERIFIER|\bNoopHostnameVerifier\b|\bTrustAllStrategy\b|"
    r"setHostnameVerifier\s*\(\s*\(?[^)]*\)?\s*->\s*true|\bverify\s*\([^)]*\)\s*\{\s*return\s+true\s*;")
_JAVA_EMPTY_CHECK = re.compile(r"\bcheck(Server|Client)Trusted\s*\([^)]*\)\s*(throws\s+[\w.,\s]+)?\{\s*\}")

_META: Dict[str, Dict] = {
    "sql-injection": {
        "titulo": "Consulta SQL construida con concatenación",
        "descripcion": "Se arma una sentencia SQL concatenando o interpolando variables. Si la variable "
                       "proviene de entrada externa hay inyección SQL. Directa cuando la fuente de entrada "
                       "está en la misma línea; indirecta en otro caso (validar el flujo de datos).",
        "cwe": ["CWE-89"], "cvss": "CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:N",
        "remediacion": "Usar consultas parametrizadas (placeholders) o un ORM con parámetros enlazados.",
        "recomendaciones": "Confirmar con un SAST de flujo (semgrep, CodeQL) antes de asignar severidad.",
        "cumplimiento": "A.8.28 codificación segura; A.8.26 requisitos de seguridad de las aplicaciones.",
    },
    "xss": {
        "titulo": "Salida HTML sin codificar (posible XSS)",
        "descripcion": "Se escribe HTML en un sumidero (innerHTML, document.write, dangerouslySetInnerHTML, "
                       "v-html, echo de $_GET…) sin codificación visible. Directa si la entrada llega en la "
                       "misma línea; indirecta en otro caso.",
        "cwe": ["CWE-79"], "cvss": "CVSS:3.1/AV:N/AC:L/PR:N/UI:R/S:C/C:L/I:L/A:N",
        "remediacion": "Usar textContent o el escape del framework; sanitizar con una librería (DOMPurify) "
                       "si el HTML es inevitable; htmlspecialchars en PHP.",
        "cumplimiento": "A.8.28 codificación segura; A.8.26 requisitos de seguridad de las aplicaciones.",
    },
    "cmd-injection": {
        "titulo": "Comando del sistema construido dinámicamente",
        "descripcion": "Se invoca un comando del sistema (child_process.exec, Runtime.exec, ProcessBuilder) "
                       "con un argumento concatenado o interpolado. Directa si la entrada está en la línea.",
        "cwe": ["CWE-78"], "cvss": "CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:H",
        "remediacion": "Pasar argumentos como lista sin shell (execFile/spawn sin shell, ProcessBuilder con "
                       "argumentos separados) y validar con allowlist.",
        "cumplimiento": "A.8.28 codificación segura.",
    },
    "code-injection": {
        "titulo": "Evaluación dinámica de código JavaScript",
        "descripcion": "eval, new Function o setTimeout/setInterval con string ejecutan código construido "
                       "en tiempo de ejecución. Directa si la entrada está en la línea.",
        "cwe": ["CWE-95"], "cvss": "CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:H",
        "remediacion": "Eliminar eval; usar JSON.parse o un mapa de funciones permitido.",
        "cumplimiento": "A.8.28 codificación segura.",
    },
    "insecure-deser": {
        "titulo": "Deserialización de datos no confiables",
        "descripcion": "Se deserializa con un mecanismo que puede instanciar objetos arbitrarios "
                       "(ObjectInputStream/XMLDecoder, node-serialize, yaml.load sin SafeLoader).",
        "cwe": ["CWE-502"], "cvss": "CVSS:3.1/AV:N/AC:H/PR:N/UI:N/S:U/C:H/I:H/A:H",
        "remediacion": "Usar formatos de datos (JSON) o yaml.safe_load; en Java, filtros de "
                       "deserialización (ObjectInputFilter) con allowlist.",
        "cumplimiento": "A.8.28 codificación segura.",
    },
    "trust-all": {
        "titulo": "Validación de certificados TLS anulada (Java)",
        "descripcion": "Un TrustManager con checkServerTrusted vacío o un HostnameVerifier que siempre "
                       "devuelve true acepta cualquier certificado: habilita intermediarios (MitM).",
        "cwe": ["CWE-295"], "cvss": "CVSS:3.1/AV:N/AC:H/PR:N/UI:N/S:U/C:H/I:H/A:N",
        "remediacion": "Usar el TrustManager por defecto; si hace falta, pinning con la configuración "
                       "de seguridad de red (Android) o un truststore propio.",
        "cumplimiento": "A.8.24 uso de criptografía; A.8.28 codificación segura.",
    },
    "debug-enabled": {
        "titulo": "Modo depuración activo en código Python",
        "descripcion": "app.run(debug=True) o DEBUG = True exponen consola interactiva o trazas. "
                       "Confianza indirecta: puede ser configuración de desarrollo.",
        "cwe": ["CWE-489"], "cvss": "CVSS:3.1/AV:N/AC:H/PR:N/UI:N/S:U/C:L/I:L/A:N",
        "remediacion": "Leer el modo depuración de una variable de entorno con valor por defecto False.",
        "cumplimiento": "A.8.31 separación de entornos de desarrollo, prueba y producción; A.8.9 gestión de la configuración.",
    },
}

# regla → (clave de meta, confianza base)
_REGLAS: Dict[str, Tuple[str, str]] = {
    "js-sql-injection": ("sql-injection", "indirect"),
    "py-sql-injection": ("sql-injection", "indirect"),
    "php-sql-injection": ("sql-injection", "indirect"),
    "java-sql-injection": ("sql-injection", "indirect"),
    "js-xss-sink": ("xss", "indirect"),
    "php-xss-echo": ("xss", "indirect"),
    "js-cmd-injection": ("cmd-injection", "indirect"),
    "java-cmd-injection": ("cmd-injection", "indirect"),
    "js-code-injection": ("code-injection", "indirect"),
    "js-insecure-deser": ("insecure-deser", "indirect"),
    "java-insecure-deser": ("insecure-deser", "indirect"),
    "py-yaml-load": ("insecure-deser", "indirect"),
    "java-trust-all": ("trust-all", "direct"),
    "py-debug-enabled": ("debug-enabled", "indirect"),
}


def _lenguaje(rel: str) -> Optional[str]:
    low = rel.lower()
    for lang, exts in _LANG_EXT.items():
        if low.endswith(exts):
            return lang
    return None


def _meta(regla: str) -> Dict:
    clave, _b = _REGLAS[regla]
    m = dict(_META[clave])
    m["titulo"] = m["titulo"] + f" [{regla}]"
    return m


class SastDetector(Detector):
    id = "sast"
    title = "SAST ligero por lenguaje (JS/TS, Python, PHP, Java)"
    finding_type = "technical"

    def run(self, ctx: DetectorContext) -> List[Finding]:
        findings: List[Finding] = []
        for fb in ctx.files:
            if not fb.text:
                continue
            lang = _lenguaje(fb.rel)
            if not lang or _SKIP_PATH.search(fb.rel) or _TEST_PATH.search(fb.rel):
                continue
            hits = self._analizar(lang, fb.rel, fb.text)
            for regla in sorted(hits):
                findings.append(emitir(self, ctx, fb, regla, _meta(regla), hits[regla][:_MAX_HITS],
                                       etype="code", base=_REGLAS[regla][1]))
        return findings

    def _analizar(self, lang: str, rel: str, text: str) -> Dict[str, List[Tuple[int, str, str]]]:
        out: Dict[str, List[Tuple[int, str, str]]] = {}
        entrada = _INPUT[lang]
        if lang in ("js", "java", "php"):
            text_m = enmascarar_bloques(text)
        else:
            text_m = text
        marcadores = ("#",) if lang == "py" else (("//", "#") if lang == "php" else ("//",))
        importa_child = lang == "js" and bool(_JS_CHILD.search(text))

        def poner(regla: str, n: int, linea: str, directa: bool = False) -> None:
            base = _REGLAS[regla][1]
            conf = "direct" if (directa or entrada.search(linea)) else base
            out.setdefault(regla, []).append((n, extracto(linea), conf))

        for n, raw in enumerate(text_m.splitlines(), start=1):
            if len(raw) > _MAX_LINE or not linea_viva(raw):
                continue
            line = sin_comentario_final(raw, marcadores)
            if not line.strip():
                continue

            # --- SQL dinámico (todos los lenguajes)
            if _SQL.search(line) and _SQL_DYN[lang].search(line):
                if lang != "php" or _PHP_SQL_CALL.search(line) or re.search(r"\$\w+\s*=", line):
                    poner(f"{lang}-sql-injection", n, line)

            if lang == "js":
                if _JS_XSS.search(line) and not _JS_XSS_LITERAL.search(line):
                    poner("js-xss-sink", n, line)
                if importa_child and _fuera(_JS_EXEC, line) and (_JS_DYN_ARG.search(line) or entrada.search(line)
                                                                or "shell" in line):
                    poner("js-cmd-injection", n, line)
                if _fuera(_JS_EVAL, line) and not _JS_EVAL_LITERAL.search(line):
                    poner("js-code-injection", n, line)
                if _JS_DESER.search(line):
                    poner("js-insecure-deser", n, line)

            elif lang == "php":
                if _PHP_XSS.search(line) and entrada.search(line) and not _PHP_ESCAPE.search(line):
                    poner("php-xss-echo", n, line, directa=True)

            elif lang == "py":
                if _PY_YAML.search(line) and not _PY_YAML_SAFE.search(line):
                    poner("py-yaml-load", n, line, directa="unsafe_load" in line)
                if _PY_DEBUG.search(line):
                    poner("py-debug-enabled", n, line, directa=".run(" in line.replace(" ", ""))

            elif lang == "java":
                if _JAVA_EXEC.search(line) and (_JAVA_DYN(line) or entrada.search(line)):
                    poner("java-cmd-injection", n, line)
                if _JAVA_DESER.search(line):
                    poner("java-insecure-deser", n, line)
                if _JAVA_TRUST.search(line):
                    poner("java-trust-all", n, line, directa=True)

        if lang == "java":
            # checkServerTrusted vacío suele ocupar varias líneas: se busca sobre el texto completo.
            for m in _JAVA_EMPTY_CHECK.finditer(text_m):
                n = text_m.count("\n", 0, m.start()) + 1
                linea = text.splitlines()[n - 1]
                if linea_viva(linea):
                    poner("java-trust-all", n, linea, directa=True)
        return out


def _fuera(rx: "re.Pattern", line: str) -> bool:
    """¿Hay una coincidencia de ``rx`` fuera de un literal de texto? (eval dentro de un string no ejecuta)."""
    return any(not en_string(line, m.start()) for m in rx.finditer(line))


def _JAVA_DYN(line: str) -> bool:
    """¿El argumento del comando Java se arma por concatenación o String.format?"""
    return bool(re.search(r"""["']\s*\+\s*\w|\w\s*\+\s*["']|String\.format\s*\(""", line))
