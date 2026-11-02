"""Gestor de evidencia (Fase 5): cada pieza con fuente, fecha, hash y estado.

Separa evidencia directa de indirecta y fija un nivel de confianza. Los
extractos se guardan con secretos y datos personales enmascarados. El crudo
persiste bajo `evidence/<run_id>/` con dos manifiestos:

- `SHA256SUMS.txt` (manifiesto de INTEGRIDAD, canónico): una línea por artefacto
  guardado en la carpeta de la corrida, con el SHA-256 de **los bytes guardados**
  (formato `sha256sum`, rutas relativas a la carpeta). Incluye `MANIFEST.json`.
  Se verifica de forma externa, sin esta herramienta: `sha256sum -c SHA256SUMS.txt`
  desde la carpeta, o `verificar_sumas()`.
- `MANIFEST.json` (manifiesto de PROCEDENCIA): cada pieza con su hash del contenido
  original (`sha256`), el de los bytes guardados (`sha256_guardado`), el artefacto
  y si se copió o solo se referenció.

Principio III de la constitución: todo hash publicado corresponde a los bytes
persistidos que acredita. La evidencia que referencia un archivo del objetivo sin
copiarlo (`from_file`) lo declara (`copiado: false`); su `sha256` acredita los
bytes del archivo del objetivo al momento de recolectar y no figura en
`SHA256SUMS.txt`, porque en la carpeta no hay bytes que verificar.
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Dict, List, Tuple

from .model import Evidence
from .util import now_iso, redact_line, sha256_bytes, sha256_file, sha256_text, short_id

SUMAS = "SHA256SUMS.txt"
MANIFIESTO = "MANIFEST.json"

NOTA_MANIFIESTO = (
    "sha256 = hash del contenido original (archivo del objetivo o salida recibida, antes de "
    "enmascarar); sha256_guardado = hash de los bytes persistidos en esta carpeta "
    "(artefacto). Las piezas con copiado=false referencian el objetivo sin copiarlo: su "
    "sha256 acredita el archivo del objetivo al recolectar y no figuran en SHA256SUMS.txt. "
    "SHA256SUMS.txt acredita los bytes guardados, incluido este MANIFEST.json."
)

# --- Enmascaramiento de datos personales (además de secretos, util.redact_line) ---

_RE_CORREO = re.compile(r"(?<![\w.+-])[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}(?![\w-])")
# RUT chileno con guion y dígito verificador (con o sin puntos).
_RE_RUT = re.compile(r"(?<![\w.])\d{1,2}(?:\.\d{3}){2}-[\dkK](?![\w])|(?<![\w.])\d{7,8}-[\dkK](?![\w])")
# Teléfono móvil chileno: +56 9 XXXX XXXX, 569XXXXXXXX o 9 XXXX XXXX.
_RE_FONO = re.compile(r"(?<![\w+])(?:\+?56[\s-]?)?9[\s-]?\d{4}[\s-]?\d{4}(?![\w])")

MASCARA_CORREO = "[correo enmascarado]"
MASCARA_RUT = "[RUT enmascarado]"
MASCARA_FONO = "[teléfono enmascarado]"


def enmascarar_personales(texto: str) -> Tuple[str, int]:
    """Enmascara correos, RUT y teléfonos. → (texto, n.º de reemplazos)."""
    n = 0
    for rx, masc in ((_RE_CORREO, MASCARA_CORREO), (_RE_RUT, MASCARA_RUT), (_RE_FONO, MASCARA_FONO)):
        texto, k = rx.subn(masc, texto)
        n += k
    return texto, n


def enmascarar(texto: str) -> Tuple[str, int]:
    """Secretos (línea a línea, `redact_line`) y datos personales. → (texto, reemplazos)."""
    lineas = texto.split("\n")
    n = 0
    salida = []
    for linea in lineas:
        r = redact_line(linea)
        # redact_line quita el salto final; se compara sin él
        if r != linea.rstrip("\n"):
            n += 1
        salida.append(r)
    t, k = enmascarar_personales("\n".join(salida))
    return t, n + k


def _escribir_bytes(path: Path, data: bytes) -> str:
    """Escribe en binario (sin traducción de fin de línea) y devuelve el hash de lo escrito."""
    with open(path, "wb") as fh:
        fh.write(data)
    return sha256_bytes(data)


class EvidenceStore:
    def __init__(self, run_id: str, raw_dir: Path, target: Path):
        self.run_id = run_id
        self.target = target
        self.run_dir = raw_dir / run_id
        self.run_dir.mkdir(parents=True, exist_ok=True)
        self._items: Dict[str, Evidence] = {}

    def from_file(
        self,
        path: Path,
        *,
        etype: str,
        responsible_role: str,
        result: str,
        description: str,
        relevance: str,
        excerpt_masked: str = "",
        line: int | None = None,
        confidence: str = "direct",
    ) -> Evidence:
        """Referencia a un archivo del objetivo, SIN copiarlo (se declara `copiado=False`)."""
        rel = path.relative_to(self.target).as_posix()
        location = f"{rel}:{line}" if line else rel
        file_hash = sha256_file(path)
        eid = short_id("E", self.run_id, location, file_hash, etype)
        extracto, n = enmascarar_personales(excerpt_masked or "")
        ev = Evidence(
            id=eid,
            type=etype,
            source=f"file:{rel}",
            location=location,
            collected_at=now_iso(),
            sha256=file_hash,
            responsible_role=responsible_role,
            scope="in-scope",
            status="collected",
            result=result,
            description=description,
            relevance=relevance,
            confidence=confidence,
            excerpt_masked=extracto,
            copiado=False,
            enmascarados=n,
        )
        self._items[eid] = ev
        return ev

    def from_command(
        self,
        *,
        command: str,
        output: str,
        etype: str,
        responsible_role: str,
        result: str,
        description: str,
        relevance: str,
        confidence: str = "direct",
    ) -> Evidence:
        """Persiste la salida de un comando como artefacto de la corrida.

        `sha256` = hash de la salida tal como se recibió (identidad y reproducción);
        `sha256_guardado` = hash de los bytes escritos (encabezado + salida
        enmascarada), que es el que se publica en `SHA256SUMS.txt`.
        """
        out_hash = sha256_text(output)
        eid = short_id("E", self.run_id, command, out_hash)
        fname = self.run_dir / f"{eid}.txt"
        salida, n = enmascarar(output)
        comando, n_cmd = enmascarar(command)
        recolectado = now_iso()
        contenido = (f"# comando: {comando}\n# recolectado: {recolectado}\n"
                     f"# sha256 de la salida original (antes de enmascarar): {out_hash}\n"
                     f"# valores enmascarados: {n + n_cmd}\n\n{salida}")
        guardado = _escribir_bytes(fname, contenido.encode("utf-8"))
        ev = Evidence(
            id=eid,
            type=etype,
            source=f"command:{comando}",
            location=fname.name,
            collected_at=recolectado,
            sha256=out_hash,
            responsible_role=responsible_role,
            scope="in-scope",
            status="collected",
            result=result,
            description=description,
            relevance=relevance,
            confidence=confidence,
            sha256_guardado=guardado,
            artefacto=fname.name,
            copiado=True,
            enmascarados=n + n_cmd,
        )
        self._items[eid] = ev
        return ev

    def items(self) -> List[Evidence]:
        return list(self._items.values())

    def write_manifest(self) -> Path:
        """Escribe MANIFEST.json y luego SHA256SUMS.txt con los hashes de los bytes guardados."""
        manifest = self.run_dir / MANIFIESTO
        data = {
            "run_id": self.run_id,
            "generated_at": now_iso(),
            "count": len(self._items),
            "copiados": sum(1 for e in self._items.values() if e.copiado),
            "referencias_sin_copia": sum(1 for e in self._items.values() if not e.copiado),
            "nota": NOTA_MANIFIESTO,
            "items": [e.to_dict() for e in self._items.values()],
        }
        texto = json.dumps(data, ensure_ascii=False, indent=2) + "\n"
        h_manifiesto = _escribir_bytes(manifest, texto.encode("utf-8"))
        lineas = []
        for e in sorted(self._items.values(), key=lambda x: x.artefacto):
            if not e.copiado:
                continue
            # se recalcula desde disco: lo publicado es exactamente lo persistido
            lineas.append(f"{sha256_file(self.run_dir / e.artefacto)}  {e.artefacto}\n")
        lineas.append(f"{h_manifiesto}  {MANIFIESTO}\n")
        _escribir_bytes(self.run_dir / SUMAS, "".join(lineas).encode("utf-8"))
        return manifest


# --- Verificación independiente de SHA256SUMS.txt -------------------------

def leer_sumas(path: Path) -> List[Tuple[str, str]]:
    """Lee un SHA256SUMS en formato `sha256sum` (modo texto «  » o binario « *»)."""
    out = []
    for linea in Path(path).read_bytes().decode("utf-8").splitlines():
        if not linea.strip() or linea.startswith("#"):
            continue
        m = re.match(r"^([0-9a-fA-F]{64}) [ *](.+)$", linea)
        if not m:
            out.append(("", linea))
            continue
        ruta = m.group(2)
        if ruta.startswith("./"):
            ruta = ruta[2:]
        out.append((m.group(1).lower(), ruta))
    return out


def verificar_sumas(carpeta: Path, *, archivo: str = SUMAS) -> Dict:
    """Recalcula cada hash de `SHA256SUMS.txt` contra los bytes en `carpeta`.

    Detecta: hash alterado, archivo faltante, línea ilegible, ruta que sale de la
    carpeta y archivos presentes que el manifiesto no lista (no acreditados).
    """
    carpeta = Path(carpeta)
    sumas = carpeta / archivo
    if not sumas.exists():
        return {"estado": "sin-manifiesto", "ok": [], "alterados": [], "faltantes": [],
                "ilegibles": [], "no_listados": [], "carpeta": str(carpeta)}
    ok, alterados, faltantes, ilegibles = [], [], [], []
    listados = set()
    base = carpeta.resolve()
    for h, ruta in leer_sumas(sumas):
        if not h:
            ilegibles.append(ruta)
            continue
        p = (carpeta / ruta)
        try:
            p.resolve().relative_to(base)
        except ValueError:
            ilegibles.append(ruta)
            continue
        listados.add(Path(ruta).as_posix())
        if not p.is_file():
            faltantes.append(ruta)
        elif sha256_file(p) != h:
            alterados.append(ruta)
        else:
            ok.append(ruta)
    no_listados = sorted(
        q.relative_to(carpeta).as_posix() for q in carpeta.rglob("*")
        if q.is_file() and q.name != archivo and q.relative_to(carpeta).as_posix() not in listados
    )
    integra = not (alterados or faltantes or ilegibles)
    return {"estado": "integra" if integra else "alterada", "ok": ok, "alterados": alterados,
            "faltantes": faltantes, "ilegibles": ilegibles, "no_listados": no_listados,
            "carpeta": str(carpeta)}


def sellar_carpeta(carpeta: Path, *, archivo: str = SUMAS) -> Path:
    """Escribe `SHA256SUMS.txt` con todos los archivos de `carpeta` (recursivo).

    Para carpetas de evidencia que no genera `c4a run` (p. ej. `evidence/registro_s02/`).
    Sellar acredita los bytes **a la fecha del sello**, no a la de recolección: el acto
    se registra en la cadena de custodia (`custodia.registrar`, acción «sellar»).
    """
    carpeta = Path(carpeta)
    lineas = []
    for q in sorted(carpeta.rglob("*")):
        if q.is_file() and q.name != archivo:
            lineas.append(f"{sha256_file(q)}  {q.relative_to(carpeta).as_posix()}\n")
    destino = carpeta / archivo
    _escribir_bytes(destino, "".join(lineas).encode("utf-8"))
    return destino
