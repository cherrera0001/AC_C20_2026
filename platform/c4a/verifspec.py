"""S12 — Verificación de especificaciones: trazabilidad requisito → tarea → prueba.

Inspirado en el ciclo de MSG (especificación → verificación → contraejemplo → refinamiento),
sin tomar su código (solo sirve para programas Move). Aquí:

  - `extraer`: lee `specs/<NNN>/spec.md` y propone invariantes (requisitos FR-/SC- con MUST)
    en `specs/<NNN>/invariantes.json`, estado `borrador`.
  - `verificar`: cruza cada requisito con `tasks.md` y con los archivos de prueba que ese
    `tasks.md` nombra. Reporta: cubierto / declarado-sin-prueba / sin-cobertura, y
    discrepancias (ids huérfanos en tareas o pruebas que la spec no define; ids duplicados).
  - `contraejemplo`: el auditor registra un caso que refuta una invariante (append-only).
  - `revisar`: una persona pasa una invariante a `revisado` o `firmado` con justificación.

La cobertura mide si una prueba MENCIONA el requisito, no que lo demuestre: es una señal de
trazabilidad, no una prueba de corrección. Nada aquí dictamina cumplimiento (principios I y II).
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Dict, List, Optional

from .util import now_iso

ESTADOS = ("borrador", "revisado", "firmado")
_REQ = re.compile(r"^- \*\*((?:FR|SC)-\d+)\*\*:\s*(.*)$")
_ID = re.compile(r"\b((?:FR|SC)-\d+)\b")


class VerifSpecError(Exception):
    def __init__(self, mensaje: str, codigo: int = 1):
        super().__init__(mensaje)
        self.codigo = codigo


def carpeta_spec(raiz: Path, spec: str) -> Path:
    base = Path(raiz) / "specs"
    hallada = sorted(p for p in base.glob(f"{spec}*") if p.is_dir())
    if not hallada:
        raise VerifSpecError(f"no existe specs/{spec}*", 2)
    return hallada[0]


def _requisitos(texto: str) -> List[Dict]:
    reqs: List[Dict] = []
    actual: Optional[Dict] = None
    for linea in texto.splitlines():
        m = _REQ.match(linea)
        if m:
            actual = {"id": m.group(1), "texto": m.group(2).strip()}
            reqs.append(actual)
        elif actual is not None and linea.startswith("  ") and linea.strip():
            actual["texto"] += " " + linea.strip()
        else:
            actual = None
    for r in reqs:
        r["tipo"] = "criterio-de-exito" if r["id"].startswith("SC") else "requisito"
        r["invariante"] = bool(re.search(r"\bMUST( NOT)?\b", r["texto"]))
    return reqs


def extraer(raiz, spec: str) -> Dict:
    carpeta = carpeta_spec(Path(raiz), spec)
    reqs = _requisitos((carpeta / "spec.md").read_text(encoding="utf-8"))
    previo = {}
    ruta = carpeta / "invariantes.json"
    if ruta.exists():
        previo = {i["id"]: i for i in json.loads(ruta.read_text(encoding="utf-8"))["invariantes"]}
    items = []
    for r in reqs:
        p = previo.get(r["id"], {})
        mismo = p.get("texto") == r["texto"]
        items.append({**r,
                      # si el texto cambió, la revisión previa deja de valer
                      "estado": p.get("estado", "borrador") if mismo else "borrador",
                      "historial": p.get("historial", []) + ([] if mismo or not p else
                                    [{"evento": "texto-cambiado", "cuando": now_iso()}])})
    doc = {"esquema": "c4a.invariantes/1", "spec": carpeta.name, "invariantes": items}
    ruta.write_text(json.dumps(doc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    return doc


def _pruebas(raiz: Path, tasks: str) -> Dict[str, str]:
    dir_t = Path(raiz) / "platform" / "tests"
    nombres = sorted(set(re.findall(r"\btest_[a-z0-9_]+\b", tasks)))
    return {n: (dir_t / f"{n}.py").read_text(encoding="utf-8")
            for n in nombres if (dir_t / f"{n}.py").exists()}


_TAREA = re.compile(r"^\s*- \[[ xX]\]\s+(T\d+)\b(.*)$")
_FILA_TABLA = re.compile(r"^\|\s*((?:FR|SC)-\d+)\s*\|[^|]*\|([^|]*)\|")


def _tabla_verificacion(tasks: str, raiz: Path) -> Dict[str, Dict]:
    """Tabla «Cobertura» de tasks.md: requisito → tareas de verificación → módulos de prueba
    que esas tareas nombran. `existen` = módulos que están en platform/tests/."""
    por_tarea: Dict[str, List[str]] = {}
    for linea in tasks.splitlines():
        m = _TAREA.match(linea)
        if m:
            por_tarea[m.group(1)] = sorted(set(re.findall(r"\btest_[a-z0-9_]+\b", m.group(2))))
    dir_t = Path(raiz) / "platform" / "tests"
    tabla: Dict[str, Dict] = {}
    for linea in tasks.splitlines():
        m = _FILA_TABLA.match(linea)
        if not m:
            continue
        tareas = re.findall(r"\bT\d+\b", m.group(2))
        mods = sorted({x for t in tareas for x in por_tarea.get(t, [])})
        tabla[m.group(1)] = {"tareas": tareas, "modulos": mods,
                             "existen": [x for x in mods if (dir_t / f"{x}.py").exists()]}
    return tabla


def _menciona(texto: str, rid: str) -> bool:
    pref, num = rid.split("-")
    return re.search(rf"(?i){pref}[-_]?0*{int(num)}(?!\d)", texto) is not None


def verificar(raiz, spec: str) -> Dict:
    carpeta = carpeta_spec(Path(raiz), spec)
    reqs = _requisitos((carpeta / "spec.md").read_text(encoding="utf-8"))
    tasks_p = carpeta / "tasks.md"
    tasks = tasks_p.read_text(encoding="utf-8") if tasks_p.exists() else ""
    pruebas = _pruebas(Path(raiz), tasks)
    ids = [r["id"] for r in reqs]
    tabla = _tabla_verificacion(tasks, Path(raiz))
    filas = []
    for r in reqs:
        en_tareas = _menciona(tasks, r["id"])
        en_pruebas = sorted(n for n, t in pruebas.items() if _menciona(t, r["id"]))
        t = tabla.get(r["id"], {})
        estado = ("cubierto" if en_pruebas else "cubierto-por-tabla" if t.get("existen")
                  else "declarado-sin-prueba" if en_tareas else "sin-cobertura")
        filas.append({"id": r["id"], "invariante": r["invariante"], "estado": estado,
                      "pruebas": en_pruebas or t.get("existen", [])})
    discrepancias = []
    dup = sorted({i for i in ids if ids.count(i) > 1})
    for i in dup:
        discrepancias.append({"tipo": "id-duplicado", "id": i})
    conocidos = set(ids)
    huerfanos = {i for i in _ID.findall(tasks) if i not in conocidos}
    for n, t in pruebas.items():
        huerfanos |= {i for i in _ID.findall(t) if i not in conocidos}
    for i in sorted(huerfanos):
        discrepancias.append({"tipo": "id-no-definido-en-spec", "id": i})
    for rid, t in sorted(tabla.items()):
        if rid not in conocidos:
            continue
        if t["modulos"] and len(t["existen"]) < len(t["modulos"]):
            discrepancias.append({"tipo": "tabla-apunta-a-prueba-inexistente", "id": rid,
                                  "modulos": sorted(set(t["modulos"]) - set(t["existen"]))})
    conteo = {e: sum(1 for f in filas if f["estado"] == e)
              for e in ("cubierto", "cubierto-por-tabla", "declarado-sin-prueba", "sin-cobertura")}
    return {"spec": carpeta.name, "total": len(filas), "conteo": conteo,
            "pruebas_consideradas": sorted(pruebas), "filas": filas, "discrepancias": discrepancias,
            "nota": "cubierto = una prueba menciona el requisito; cubierto-por-tabla = la tabla «Cobertura» de tasks.md lo vincula a una tarea de prueba cuyo módulo existe. Ninguno prueba que el requisito se cumpla."}


def _cargar(carpeta: Path) -> Dict:
    ruta = carpeta / "invariantes.json"
    if not ruta.exists():
        raise VerifSpecError("primero `verifspec extraer`", 2)
    return json.loads(ruta.read_text(encoding="utf-8"))


def contraejemplo(raiz, spec: str, rid: str, descripcion: str, autor: str) -> Dict:
    carpeta = carpeta_spec(Path(raiz), spec)
    doc = _cargar(carpeta)
    if rid not in {i["id"] for i in doc["invariantes"]}:
        raise VerifSpecError(f"{rid} no existe en la spec", 2)
    if not (descripcion.strip() and autor.strip()):
        raise VerifSpecError("el contraejemplo exige descripción y autor", 1)
    reg = {"id": rid, "descripcion": descripcion.strip(), "autor": autor.strip(), "cuando": now_iso(),
           "estado": "abierto"}
    with open(carpeta / "contraejemplos.jsonl", "a", encoding="utf-8", newline="\n") as fh:
        fh.write(json.dumps(reg, ensure_ascii=False) + "\n")
    return reg


def revisar(raiz, spec: str, rid: str, estado: str, por: str, motivo: str) -> Dict:
    carpeta = carpeta_spec(Path(raiz), spec)
    doc = _cargar(carpeta)
    if estado not in ESTADOS[1:]:
        raise VerifSpecError("el estado debe ser revisado o firmado", 1)
    if not (por.strip() and motivo.strip()):
        raise VerifSpecError("revisar exige quién y con qué justificación (principio I)", 1)
    ce = carpeta / "contraejemplos.jsonl"
    if ce.exists() and any(json.loads(l)["id"] == rid and json.loads(l)["estado"] == "abierto"
                           for l in ce.read_text(encoding="utf-8").splitlines() if l.strip()):
        raise VerifSpecError(f"{rid} tiene un contraejemplo abierto: no se puede aprobar", 3)
    for i in doc["invariantes"]:
        if i["id"] == rid:
            i["estado"] = estado
            i["historial"].append({"evento": estado, "por": por.strip(), "motivo": motivo.strip(),
                                   "cuando": now_iso()})
            (carpeta / "invariantes.json").write_text(
                json.dumps(doc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
            return i
    raise VerifSpecError(f"{rid} no existe en la spec", 2)
