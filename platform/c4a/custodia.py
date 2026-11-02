"""Cadena de custodia de la evidencia (issue #23) y cifrado delegado.

Decisión (docs/DECISIONES_DISCREPANCIAS.md, «Cifrado y cadena de custodia»):

- El núcleo sigue siendo solo librería estándar. La integridad la dan los hashes
  (`evidence.py`) y este **registro de custodia append-only**, encadenado por hash.
- El **cifrado no se implementa aquí**: se delega en una herramienta externa
  probada (`age`, preferida, o `gpg`), si está instalada. Sin herramienta, el
  cifrado se rechaza con motivo; nunca hay cifrado casero ni degradación silenciosa.

Registro: `evidence/CUSTODIA.jsonl`, una entrada JSON por línea con
`n, fecha (UTC), quien, accion, objeto, sha256, detalle, previa, huella`.
`huella` = SHA-256 de la entrada canónica sin `huella`; `previa` = huella de la
entrada anterior (64 ceros en la primera). Alterar, borrar o reordenar una entrada
intermedia rompe la cadena y `verificar()` lo detecta. Truncar el final no se
detecta solo con la cadena: por eso el registro se versiona en git (contiene solo
hashes, rutas y nombres de rol) y `verificar()` informa la última huella para que
el informe la cite.
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence

from .util import now_iso, sha256_bytes, sha256_file

ARCHIVO = "CUSTODIA.jsonl"
CERO = "0" * 64
ACCIONES = ("recolectar", "copiar", "sellar", "verificar", "cifrar", "descifrar",
            "entregar", "transferir", "parar", "reanudar", "excepcion")
# Acciones que no se refieren a bytes concretos y pueden ir sin sha256.
_SIN_HASH = ("parar", "reanudar", "excepcion")
_RE_HEX = re.compile(r"^[0-9a-f]{64}$")

HERRAMIENTAS_CIFRADO = ("age", "gpg")


class CustodiaError(Exception):
    def __init__(self, mensaje: str, codigo: int = 1):
        super().__init__(mensaje)
        self.codigo = codigo


def ruta_registro(dir_evidencia: Path) -> Path:
    return Path(dir_evidencia) / ARCHIVO


def _canonico(entrada: Dict[str, Any]) -> bytes:
    sin = {k: v for k, v in entrada.items() if k != "huella"}
    return json.dumps(sin, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")


def leer(dir_evidencia: Path) -> List[Dict[str, Any]]:
    p = ruta_registro(dir_evidencia)
    if not p.exists():
        return []
    out = []
    for linea in p.read_bytes().decode("utf-8").splitlines():
        if linea.strip():
            out.append(json.loads(linea))
    return out


def registrar(dir_evidencia: Path, *, quien: str, accion: str, objeto: str, sha256: str = "",
              detalle: str = "", fecha: Optional[str] = None) -> Dict[str, Any]:
    """Agrega una entrada al final del registro. Nunca reescribe las anteriores."""
    if not (quien or "").strip():
        raise CustodiaError("la custodia exige quién actúa (rol o nombre); no se inventa")
    if accion not in ACCIONES:
        raise CustodiaError(f"acción desconocida «{accion}»; válidas: {', '.join(ACCIONES)}")
    if not (objeto or "").strip():
        raise CustodiaError("la custodia exige qué objeto (ruta relativa a evidence/)")
    sha256 = (sha256 or "").lower()
    if sha256 and not _RE_HEX.match(sha256):
        raise CustodiaError("sha256 inválido: se esperan 64 dígitos hexadecimales")
    if not sha256 and accion not in _SIN_HASH:
        raise CustodiaError(f"la acción «{accion}» exige el sha256 de los bytes del objeto")
    previas = leer(dir_evidencia)
    entrada = {
        "n": len(previas) + 1,
        "fecha": fecha or now_iso(),
        "quien": quien.strip(),
        "accion": accion,
        "objeto": objeto.strip(),
        "sha256": sha256,
        "detalle": detalle,
        "previa": previas[-1]["huella"] if previas else CERO,
    }
    entrada["huella"] = sha256_bytes(_canonico(entrada))
    p = ruta_registro(dir_evidencia)
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "ab") as fh:
        fh.write((json.dumps(entrada, ensure_ascii=False, sort_keys=True) + "\n").encode("utf-8"))
    return entrada


def verificar(dir_evidencia: Path, *, comprobar_objetos: bool = False) -> Dict[str, Any]:
    """Recalcula la cadena. Con `comprobar_objetos`, además re-hashea cada objeto que aún existe."""
    p = ruta_registro(dir_evidencia)
    if not p.exists():
        return {"estado": "sin-registro", "entradas": 0, "problemas": [], "ultima_huella": None}
    problemas: List[str] = []
    previa = CERO
    entradas = 0
    for i, linea in enumerate(p.read_bytes().decode("utf-8").splitlines(), start=1):
        if not linea.strip():
            continue
        entradas += 1
        try:
            e = json.loads(linea)
        except json.JSONDecodeError:
            problemas.append(f"línea {i}: no es JSON")
            previa = None
            continue
        if e.get("n") != entradas:
            problemas.append(f"línea {i}: número {e.get('n')} fuera de secuencia (se esperaba {entradas})")
        if previa is not None and e.get("previa") != previa:
            problemas.append(f"línea {i}: no encadena con la entrada anterior")
        if sha256_bytes(_canonico(e)) != e.get("huella"):
            problemas.append(f"línea {i}: huella no corresponde al contenido (entrada alterada)")
        if comprobar_objetos and e.get("sha256"):
            obj = Path(dir_evidencia) / e.get("objeto", "")
            if obj.is_file() and e["accion"] in ("recolectar", "copiar", "sellar", "cifrar", "verificar") \
                    and sha256_file(obj) != e["sha256"]:
                problemas.append(f"línea {i}: el objeto {e['objeto']} ya no tiene el hash registrado")
        previa = e.get("huella")
    return {"estado": "integra" if not problemas else "alterada", "entradas": entradas,
            "problemas": problemas, "ultima_huella": previa}


# --- Cifrado delegado (opcional) -------------------------------------------

Ejecutor = Callable[[Sequence[str]], Any]


def _comando_cifrado(herramienta: str, entrada: Path, salida: Path, destinatarios: Sequence[str]) -> List[str]:
    if herramienta == "age":
        cmd = ["age", "--encrypt"]
        for r in destinatarios:
            cmd += ["--recipient", r]
        return cmd + ["--output", str(salida), str(entrada)]
    if herramienta == "gpg":
        cmd = ["gpg", "--batch", "--yes", "--encrypt"]
        for r in destinatarios:
            cmd += ["--recipient", r]
        return cmd + ["--output", str(salida), str(entrada)]
    raise CustodiaError(f"herramienta de cifrado no soportada «{herramienta}»; use: {', '.join(HERRAMIENTAS_CIFRADO)}")


def _ejecutor_real(cmd: Sequence[str]) -> Any:
    # Sin shell; la herramienta externa es la que cifra. No toca la red.
    return subprocess.run(list(cmd), check=False, capture_output=True)


def cifrar(dir_evidencia: Path, archivo: Path, *, herramienta: str, destinatarios: Sequence[str],
           quien: str, ejecutor: Optional[Ejecutor] = None,
           disponible: Optional[Callable[[str], Optional[str]]] = None) -> Dict[str, Any]:
    """Cifra `archivo` con `age` o `gpg` (externos) y registra ambos hashes en la custodia.

    No borra el claro (decisión humana). No hay fallback: sin la herramienta, rechaza.
    """
    archivo = Path(archivo)
    if not archivo.is_file():
        raise CustodiaError(f"no existe el archivo a cifrar: {archivo}")
    if not destinatarios:
        raise CustodiaError("el cifrado exige al menos un destinatario (clave pública); no se inventa")
    disponible = disponible or shutil.which
    if herramienta not in HERRAMIENTAS_CIFRADO:
        raise CustodiaError(f"herramienta de cifrado no soportada «{herramienta}»; use: {', '.join(HERRAMIENTAS_CIFRADO)}")
    if not disponible(herramienta):
        raise CustodiaError(f"«{herramienta}» no está instalada: el cifrado se rechaza (no hay cifrado propio "
                            f"ni degradación silenciosa). Instálela o custodie en almacenamiento cifrado externo.", 3)
    salida = archivo.with_name(archivo.name + (".age" if herramienta == "age" else ".gpg"))
    h_claro = sha256_file(archivo)
    r = (ejecutor or _ejecutor_real)(_comando_cifrado(herramienta, archivo, salida, destinatarios))
    codigo = getattr(r, "returncode", 0)
    if codigo != 0 or not salida.is_file():
        raise CustodiaError(f"«{herramienta}» falló (código {codigo}); no se registra cifrado", 3)
    h_cifrado = sha256_file(salida)
    base = Path(dir_evidencia)
    try:
        rel = salida.resolve().relative_to(base.resolve()).as_posix()
    except ValueError:
        rel = salida.name
    entrada = registrar(base, quien=quien, accion="cifrar", objeto=rel, sha256=h_cifrado,
                        detalle=f"herramienta={herramienta}; sha256_claro={h_claro}; "
                                f"destinatarios={len(destinatarios)}")
    return {"salida": str(salida), "sha256_claro": h_claro, "sha256_cifrado": h_cifrado, "custodia": entrada}
