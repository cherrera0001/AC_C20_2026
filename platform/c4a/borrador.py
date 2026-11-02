"""S09 — El borrador: el informe de cierre ensamblado desde las entregas S01–S08.

La herramienta ABRE el borrador a partir de la entrega de S08 (`frases.entregar`) y
ENSAMBLA las secciones del informe de cierre, cada una derivada de las entregas que la
sostienen y citando sus huellas (FR-003, FR-004): encabezado (cliente y alcance), resumen
para la gerencia (la frase de gerencia), desarrollo (riesgos citados, perfil por funciones
y lista CIS), acciones sugeridas para quien corrige (la frase técnica y las condiciones del
encargo), vacíos declarados (con el resumen de las partes «no consta») y anexo de
trazabilidad. El anexo guarda además los ENLACES: cada afirmación del borrador con su ficha,
la huella esperada de la ficha (o de la evidencia citada) y la huella de su entrega de
origen; es lo que S10 convierte en la tabla de recorrido.

El auditor CORRIGE con motivo —una corrección que contradice su entrega de origen se
rechaza con la huella que la decide (FR-007)—, AGREGA secciones a mano como su aporte,
REVISA y FIRMA (principio I). El borrador no dictamina: presenta el trabajo hecho, sin
estados de cumplimiento y sin responsables ni fechas inventados (FR-006). Solo escribe
archivos nuevos en `04_informe/`: los informes previos de la carpeta quedan intactos
(FR-011).

Archivos que produce (specs/009-borrador-informe/data-model.md):
  - 04_informe/borrador_s09.json           contenido canónico (lo que se firma)
  - 04_informe/borrador_s09.firma.json     firma: firmante, fecha, justificación y huella
  - 04_informe/borrador-informe-cierre.md  informe legible, mismo contenido que el JSON

Reglas de diseño (misma forma que S03–S08): el historial es la fuente, nada se borra
(FR-007), el resultado es determinista (FR-010) y firmar exige todas las secciones
completas y consistentes con sus entregas (FR-008).
"""
from __future__ import annotations

import json
import re
import unicodedata
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from . import alcance
from . import cita
from . import encargo
from . import enunciado
from . import frases
from . import lista
from . import perfil
from . import registro
from .util import now_iso, sha256_bytes, sha256_file, short_id

PRODUCTO = "S09 — El borrador"
VERSION_ESQUEMA = "1"
CLIENTE = "Comercial Andes Sur SpA"

APROBACION = ("borrador", "revisado")
EVENTOS = ("propuesta", "correccion", "aporte", "revision", "firma_anulada")

SECCIONES = ("encabezado", "resumen", "desarrollo", "acciones", "vacios", "anexo")
TITULOS = {
    "encabezado": "Encabezado",
    "resumen": "Resumen para la gerencia",
    "desarrollo": "Desarrollo",
    "acciones": "Acciones sugeridas para quien corrige",
    "vacios": "Vacíos declarados",
    "anexo": "Anexo de trazabilidad",
}
PREFIJO_APORTE = "aporte-"
TIPOS_ENLACE = ("entrega", "ficha", "evidencia")
MARCA_CONTRADICE = "contradice el origen"

NOTA_FIRMA = "Firmar el borrador no abre la compuerta de autorización."
NOTA_BORRADOR = ("El borrador presenta el trabajo registrado y citado: no contiene "
                 "conclusiones de cumplimiento ni responsables ni fechas inventados.")
NOTA_NO_CONSTA = ("«No consta» quiere decir que la entrega de origen no trae material para esa "
                  "parte: es trabajo pendiente, no un resultado favorable.")
NOTA_SIN_COPIA = "referencia sin copia: remite al original"

ARCHIVO_JSON = "04_informe/borrador_s09.json"
ARCHIVO_MD = "04_informe/borrador-informe-cierre.md"
ARCHIVO_FIRMA = "04_informe/borrador_s09.firma.json"
RESPONSABLE_HERRAMIENTA = "C4A (propuesta de la herramienta)"

# Entregas de la cadena S01–S08 que cita el anexo (en orden).
CADENA = (("S01", alcance.ARCHIVO_JSON), ("S02", registro.ARCHIVO_JSON),
          ("S03", enunciado.ARCHIVO_JSON), ("S04", cita.ARCHIVO_JSON),
          ("S05", perfil.ARCHIVO_JSON), ("S06", lista.ARCHIVO_JSON),
          ("S07", encargo.ARCHIVO_JSON), ("S08", frases.ARCHIVO_JSON))

# Claves de la entrega de S08 que fijan su contenido (sin el estado volátil de verificación).
_CLAVES_ENTREGA = ("producto", "firmado", "origen", "gerencia", "tecnica", "conteos")


class BorradorError(Exception):
    """Operación rechazada. `codigo`: 1 regla, 2 falta S08 o el producto, 3 huella, 4 origen cambió."""

    def __init__(self, mensaje: str, codigo: int = 1):
        super().__init__(mensaje)
        self.codigo = codigo


# --- Rutas, lectura y escritura (FR-011) ------------------------------------

def _rutas(raiz) -> Dict[str, Path]:
    r = Path(raiz)
    return {"raiz": r, "json": r / ARCHIVO_JSON, "md": r / ARCHIVO_MD, "firma": r / ARCHIVO_FIRMA,
            "frases": r / frases.ARCHIVO_JSON}


def cargar(raiz) -> Dict[str, Any]:
    ruta = _rutas(raiz)["json"]
    if not ruta.exists():
        raise BorradorError(f"no existe {ARCHIVO_JSON}: ejecute primero «borrador abrir»", 2)
    return json.loads(ruta.read_bytes().decode("utf-8"))


def _exigir(valor: Optional[str], nombre: str) -> str:
    v = (valor or "").strip()
    if not v:
        raise BorradorError(f"falta {nombre}: es obligatorio")
    return v


def _texto_libre(valor: Optional[str], nombre: str, obligatorio: bool = True) -> str:
    """Filtro de S02 para motivos, autores y títulos (FR-016)."""
    v = _exigir(valor, nombre) if obligatorio else (valor or "").strip()
    for clase, patron in registro._PROHIBIDOS:
        if patron.search(v):
            raise BorradorError(f"{nombre} contiene {clase}: el borrador no lo admite (FR-016)")
    return alcance.limpiar(v)


def _sin_red(texto: str) -> str:
    return alcance._RE_IP.sub(alcance.REMISION_RED, texto or "")


def texto_seccion(valor: Optional[str], nombre: str = "el valor nuevo") -> str:
    """Filtro de S02 para el texto de una sección (FR-016). Conserva saltos de línea y comillas
    invertidas (las huellas y rutas citadas); los nombres de marco con versión (p. ej.
    `ISO-27001:2022`) no se leen como puerto. Las direcciones de red se reemplazan."""
    v = _exigir(valor, nombre)
    prueba = v
    for m in cita.MARCOS:
        prueba = prueba.replace(m, " ")
    for clase, patron in registro._PROHIBIDOS:
        if patron.search(prueba):
            raise BorradorError(f"{nombre} contiene {clase}: el borrador no lo admite (FR-016)")
    return _sin_red(v)


# --- Contradicción con el origen (FR-007, SC-010) -----------------------------

_RE_ID = re.compile(r"\b[A-Z]-[0-9a-f]{10}\b")
_RE_HUELLA = re.compile(r"\b[0-9a-f]{64}\b")
_RE_RUTA = re.compile(r"`([^`\s]+\.(?:json|md|txt|csv|html))`")
_RE_CONTEO = re.compile(r"(\d+)\s+(riesgos?|vac[ií]os?|controles|medidas|secciones|enlaces)\b",
                        re.IGNORECASE)
_RE_RESPONSABLE = re.compile(r"\b(responsables?|encargad[oa]s?)\s*:|\ba cargo de\b", re.IGNORECASE)
_RE_FECHA = re.compile(r"\b\d{4}-\d{2}-\d{2}\b|\b\d{1,2}/\d{1,2}/\d{2,4}\b|\bplazos?\b|"
                       r"\ba más tardar\b|\bantes del?\s+\d|\bdentro de \d+\s+d[ií]as\b",
                       re.IGNORECASE)


def _norm(palabra: str) -> str:
    t = unicodedata.normalize("NFKD", palabra.lower())
    t = "".join(c for c in t if not unicodedata.combining(c))
    return t[:-1] if t.endswith("s") and t not in ("controles",) else t


def anclas(texto: str, extra: Tuple[str, ...] = ()) -> List[str]:
    """Lo que una corrección no puede omitir: identificadores, huellas, rutas citadas y las
    anclas propias de la sección (cliente, funciones, controles)."""
    t = texto or ""
    salida = set(_RE_ID.findall(t)) | set(_RE_HUELLA.findall(t)) | set(_RE_RUTA.findall(t))
    salida |= {x for x in extra if x and x in t}
    return sorted(salida)


def _conteos_txt(texto: str) -> set:
    return {(n, _norm(p)) for n, p in _RE_CONTEO.findall(texto or "")}


def contradicciones(propuesto: str, nuevo: str, huella: str,
                    extra: Tuple[str, ...] = ()) -> List[str]:
    """Una corrección contradice su origen si omite un ancla del texto propuesto o si
    introduce un conteo que no consta en él. Cada problema cita la huella que lo decide."""
    problemas: List[str] = []
    faltan = [a for a in anclas(propuesto, extra) if a not in (nuevo or "")]
    if faltan:
        problemas.append("omite " + ", ".join(faltan[:6]) + (" …" if len(faltan) > 6 else ""))
    nuevos = sorted(_conteos_txt(nuevo) - _conteos_txt(propuesto))
    if nuevos:
        problemas.append("introduce conteos que no constan en el origen: "
                         + ", ".join(f"{n} {p}" for n, p in nuevos))
    return [f"{p} (huella que lo decide: {huella})" for p in problemas]


def _inventados(propuesto: str, nuevo: str) -> List[str]:
    """FR-006: responsables o fechas que no estaban en la propuesta."""
    problemas = []
    if len(_RE_RESPONSABLE.findall(nuevo)) > len(_RE_RESPONSABLE.findall(propuesto)):
        problemas.append("un responsable")
    if len(_RE_FECHA.findall(nuevo)) > len(_RE_FECHA.findall(propuesto)):
        problemas.append("una fecha o un plazo")
    return problemas


# --- Contexto de origen (FR-001, FR-002, FR-014) ------------------------------

def _huella_entrega(entrega: Dict[str, Any]) -> str:
    return sha256_bytes(alcance.serializar({k: entrega.get(k) for k in _CLAVES_ENTREGA}))


def _sha(r: Path, archivo: str) -> Optional[str]:
    ruta = r / archivo
    try:
        return sha256_file(ruta) if ruta.is_file() else None
    except OSError:
        return None


def _origen(raiz, entrega: Dict[str, Any]) -> Dict[str, Any]:
    p = _rutas(raiz)
    return {"archivo": frases.ARCHIVO_JSON, "sha256": sha256_file(p["frases"]),
            "entrega_sha256": _huella_entrega(entrega), "firmado": bool(entrega.get("firmado")),
            "estado": entrega.get("estado")}


def _cadena(raiz, entrega: Dict[str, Any], enc: Dict[str, Any]) -> Tuple[Dict[str, Any], List[str]]:
    """Estado de firma y huella de S01–S08 (FR-002) y las entregas intermedias que cambiaron
    después de que el encargo (S01–S06) o las frases (S07) registraran su huella."""
    r = Path(raiz)
    cadena: Dict[str, Any] = {}
    cambiadas: List[str] = []
    declarada = enc.get("cadena", {})
    for sprint, archivo in CADENA[:6]:
        actual = _sha(r, archivo)
        reg = declarada.get(sprint) or {}
        cadena[sprint] = {"archivo": archivo, "sha256": actual, "estado": reg.get("estado", "desconocido")}
        if actual is None or (reg.get("sha256") and reg["sha256"] != actual):
            cambiadas.append(f"{sprint} ({archivo})")
    s07 = _sha(r, encargo.ARCHIVO_JSON)
    cadena["S07"] = {"archivo": encargo.ARCHIVO_JSON, "sha256": s07,
                     "estado": f"{enc.get('estado', 'desconocido')}"
                               + (" · íntegro" if enc.get("integro") else " · no íntegro")}
    registrado = (entrega.get("origen") or {}).get("sha256")
    if s07 is None or (registrado and registrado != s07):
        cambiadas.append(f"S07 ({encargo.ARCHIVO_JSON})")
    cadena["S08"] = {"archivo": frases.ARCHIVO_JSON, "sha256": _sha(r, frases.ARCHIVO_JSON),
                     "estado": entrega.get("estado") or ("firmado" if entrega.get("firmado") else "borrador")}
    return cadena, cambiadas


def _exigir_frases(raiz) -> None:
    if not _rutas(raiz)["frases"].exists():
        raise BorradorError(f"no existe {frases.ARCHIVO_JSON}: falta el producto anterior de S08; "
                            "ejecute primero «frases abrir»", 2)


def _origen_cambio(raiz, contenido: Dict[str, Any]) -> bool:
    p = _rutas(raiz)
    ctx = contenido["origen"]
    if not p["frases"].exists() or sha256_file(p["frases"]) != ctx["sha256"]:
        return True
    try:
        return _huella_entrega(frases.entregar(raiz)) != ctx["entrega_sha256"]
    except Exception:
        return True


def _cadena_alterada(raiz, contenido: Dict[str, Any]) -> List[str]:
    r = Path(raiz)
    return [s for s, c in sorted(contenido.get("cadena", {}).items())
            if _sha(r, c["archivo"]) != c["sha256"]]


def _cargar_vigente(raiz) -> Dict[str, Any]:
    """FR-015: toda acción del auditor exige que las frases (y la cadena) no hayan cambiado."""
    contenido = cargar(raiz)
    if _origen_cambio(raiz, contenido):
        raise BorradorError("las frases de origen (S08) cambiaron desde que se abrió el borrador: "
                            "ejecute «borrador abrir» y revise antes de cambiar nada", 4)
    alteradas = _cadena_alterada(raiz, contenido)
    if alteradas:
        raise BorradorError("cambiaron entregas de la cadena desde que se abrió el borrador ("
                            + ", ".join(alteradas) + "): ejecute «borrador abrir» y revise", 4)
    return contenido


# --- Ensamblaje de secciones y enlaces (FR-003, FR-004, FR-005) ----------------

def _enlace(r: Path, seccion: str, afirmacion: str, ficha: str, origen: str,
            tipo: str = "ficha", huella_ficha: Optional[str] = None, nota: Optional[str] = None,
            sin_copia: bool = False) -> Dict[str, Any]:
    if huella_ficha is None and not sin_copia:
        huella_ficha = _sha(r, ficha)
        if huella_ficha is None:
            nota = "la ficha no existe al abrir el borrador"
    return {"id": short_id("V", seccion, tipo, ficha), "seccion": seccion,
            "afirmacion": _sin_red(afirmacion), "tipo": tipo, "ficha": _sin_red(ficha),
            "huella_ficha": huella_ficha, "origen": origen, "huella_origen": _sha(r, origen),
            "sin_copia": sin_copia, "nota": nota}


def _seccion(r: Path, nombre: str, contenido: str, origen: str, archivos: List[str],
             no_consta: List[Dict[str, str]]) -> Dict[str, Any]:
    return {"id": short_id("B", nombre), "nombre": nombre, "titulo": TITULOS.get(nombre, nombre),
            "origen": origen, "origenes": [{"archivo": a, "sha256": _sha(r, a)} for a in archivos],
            "contenido": _sin_red(contenido), "no_consta": no_consta, "aporte": False,
            "estado_aprobacion": "borrador", "marcas": [], "correcciones": []}


def _ensamblar(raiz, entrega: Dict[str, Any], enc: Dict[str, Any],
               cadena: Dict[str, Any]) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]],
                                               Dict[str, Tuple[str, ...]], List[str]]:
    r = Path(raiz)
    resumen = enc.get("resumen", {}) or {}
    activo = resumen.get("activo") or "el activo del alcance"
    conteos = entrega.get("conteos", {})
    avisos: List[str] = []
    enlaces: List[Dict[str, Any]] = []
    extra: Dict[str, Tuple[str, ...]] = {}

    # encabezado (S01)
    alcance_sha = cadena["S01"]["sha256"]
    encabezado = (f"Informe de cierre — {CLIENTE}\n\n"
                  f"Activo auditado: {activo}.\n"
                  f"Alcance: `{alcance.ARCHIVO_JSON}` (huella `{alcance_sha}`).\n"
                  f"Cliente: {CLIENTE}.\n"
                  "Cadena de productos: S01–S08, con su huella y estado de firma en el anexo de "
                  "trazabilidad.")
    extra["encabezado"] = (CLIENTE, activo)
    enlaces.append(_enlace(r, "encabezado", "El alcance del ejercicio es el declarado y firmado en S01",
                           alcance.ARCHIVO_MD, alcance.ARCHIVO_JSON))

    # resumen (S08, frase de gerencia)
    gerencia = (entrega.get("gerencia") or "").strip()
    nc_resumen = [] if gerencia else [{"parte": "frase de gerencia",
                                       "motivo": "la entrega de S08 no trae frase de gerencia"}]
    resumen_txt = gerencia or "«No consta»: la entrega de S08 no trae frase de gerencia."
    enlaces.append(_enlace(r, "resumen", "El resumen para la gerencia es la frase de gerencia de S08",
                           frases.FICHA_GERENCIA, frases.ARCHIVO_JSON))

    # desarrollo (S03–S06)
    nc_des: List[Dict[str, str]] = []
    citas = cita.entregar(raiz)["citas"]
    if citas:
        lineas_citas = []
        for x in citas:
            rid = x["riesgo"]["id"]
            lineas_citas.append(
                f"- `{x['id']}` · riesgo `{rid}`: {x['riesgo']['condicion']} · "
                f"{x['marco'] or 'sin marco (lo completa el auditor)'} · "
                f"{x['control'] or cita.PENDIENTE} ({x['identificador']['estado']})")
            enlaces.append(_enlace(r, "desarrollo", f"El riesgo {rid} enuncia: {x['riesgo']['condicion']}",
                                   f"{enunciado.PREFIJO_FICHA}{rid}.md", enunciado.ARCHIVO_JSON))
            enlaces.append(_enlace(r, "desarrollo",
                                   f"La cita {x['id']} ubica el riesgo {rid} en "
                                   f"{x['marco'] or 'un marco por completar'} · {x['control'] or cita.PENDIENTE}",
                                   f"{cita.PREFIJO_FICHA}{x['id']}.md", cita.ARCHIVO_JSON))
        txt_citas = "\n".join(lineas_citas)
    else:
        txt_citas = "- «No consta»: la entrega no trae riesgos citados."
        nc_des.append({"parte": "riesgos citados",
                       "motivo": "la entrega de S08 declara 0 riesgos: no hay riesgo citado que desarrollar"})
    if len(citas) != conteos.get("riesgos", len(citas)):
        avisos.append(f"La entrega de S04 trae {len(citas)} citas vigentes y las frases de S08 cuentan "
                      f"{conteos.get('riesgos')} riesgos: revise la cadena antes de firmar.")
    # evidencias citadas (una vez cada una)
    vistas: Dict[str, bool] = {}
    for x in citas:
        for ev in x.get("evidencias", []):
            if ev["id"] in vistas:
                continue
            vistas[ev["id"]] = True
            if ev.get("copia"):
                enlaces.append(_enlace(r, "desarrollo",
                                       f"La evidencia {ev['id']} ({ev.get('tipo', 'evidencia')}) sostiene "
                                       f"la cita {x['id']}", ev["copia"], cita.ARCHIVO_JSON,
                                       tipo="evidencia", huella_ficha=ev["sha256_guardado"]))
            else:
                enlaces.append(_enlace(r, "desarrollo",
                                       f"La evidencia {ev['id']} ({ev.get('tipo', 'evidencia')}) sostiene "
                                       f"la cita {x['id']}", ev.get("ubicacion_original") or "—",
                                       cita.ARCHIVO_JSON, tipo="evidencia",
                                       huella_ficha=ev.get("sha256_original"), nota=NOTA_SIN_COPIA,
                                       sin_copia=True))
    lineas_perfil = []
    for s in perfil.entregar(raiz)["secciones"]:
        nr, nv = len(s["riesgos"]), len(s.get("vacios", []))
        if nr or nv:
            lineas_perfil.append(f"- {s['funcion']}: {nr} riesgo(s) citado(s); {nv} vacío(s) con motivo")
        else:
            lineas_perfil.append(f"- {s['funcion']}: «no consta» — sin riesgos citados ni vacíos "
                                 "registrados para la función")
            nc_des.append({"parte": f"perfil · {s['funcion']}",
                           "motivo": "sin riesgos citados ni vacíos registrados para la función"})
        enlaces.append(_enlace(r, "desarrollo",
                               f"La función {s['funcion']} del perfil recoge {nr} riesgo(s) citado(s)",
                               f"{perfil.PREFIJO_FICHA}{perfil._slug(s['funcion'])}.md", perfil.ARCHIVO_JSON))
    lis = lista.entregar(raiz)
    controles = lis["controles"]
    if controles:
        lineas_lista = "\n".join(f"- {f['control']} ({f['estado_confirmacion']})" for f in controles)
        for f in controles:
            enlaces.append(_enlace(r, "desarrollo", f"El control {f['control']} aplica según su justificación",
                                   f"{lista.PREFIJO_FICHA}{f['id']}.md", lista.ARCHIVO_JSON))
    else:
        lineas_lista = "- «No consta»: la lista no trae controles seleccionados."
        nc_des.append({"parte": "controles CIS", "motivo": "la lista de S06 no trae controles seleccionados"})
    pend = lis.get("contados", {}).get("pendientes", 0)
    desarrollo = (f"Riesgos citados ({len(citas)}):\n{txt_citas}\n\n"
                  f"Perfil por funciones del NIST CSF 2.0:\n" + "\n".join(lineas_perfil) + "\n\n"
                  f"Controles CIS v8.1 propuestos ({len(controles)}, {pend} pendientes de confirmar "
                  f"o documentales):\n{lineas_lista}")
    extra["desarrollo"] = tuple(perfil.FUNCIONES) + tuple(f["control"] for f in controles)

    # acciones (S08 frase técnica + S07 condiciones)
    nc_acc: List[Dict[str, str]] = []
    tecnica = (entrega.get("tecnica") or "").strip()
    if not tecnica:
        nc_acc.append({"parte": "frase técnica", "motivo": "la entrega de S08 no trae frase técnica"})
        tecnica = "«No consta»: la entrega de S08 no trae frase técnica."
    enlaces.append(_enlace(r, "acciones", "La frase para quien corrige es la frase técnica de S08",
                           frases.FICHA_TECNICA, frases.ARCHIVO_JSON))
    condicionados = [x for x in enc.get("pasos", []) if x.get("repetibilidad") == encargo.CONDICIONADA]
    if condicionados:
        lineas_cond = []
        for x in condicionados:
            lineas_cond.append(f"- Verificar según el paso `{x['id']}`: {x['descripcion']}")
            enlaces.append(_enlace(r, "acciones", f"El paso {x['id']} del encargo queda condicionado",
                                   f"{encargo.PREFIJO_FICHA}{x['id']}.md", encargo.ARCHIVO_JSON))
        txt_cond = "\n".join(lineas_cond)
    else:
        txt_cond = "- «No consta»: el encargo no registra pasos condicionados."
        nc_acc.append({"parte": "condiciones del encargo", "motivo": "el encargo no registra pasos condicionados"})
    acciones = (tecnica + "\n\nAcciones sugeridas para quien corrige (sin responsables ni fechas: "
                "los define quien ejecuta):\n" + txt_cond)

    # vacíos (S03 vía S04, S07)
    vacios_s03 = cita.entregar(raiz).get("vacios", [])
    causas = "; ".join(resumen.get("vacios_causas", []) or []) or "sin causa registrada"
    lineas_v = "\n".join(f"- `{v['id']}` · {v['dominio']['valor']} · motivo: {v.get('motivo') or 'no consta'}"
                         for v in vacios_s03) or "- Sin vacíos heredados en la entrega de S04."
    vacios = (f"Vacíos declarados: {conteos.get('vacios', len(vacios_s03))}.\nCausas: {causas}.\n"
              f"Los vacíos no se presentan como resultado favorable: son trabajo pendiente.\n\n"
              f"{lineas_v}")
    enlaces.append(_enlace(r, "vacios", "Los vacíos quedan escritos como condición en el encargo",
                           encargo.ARCHIVO_MD, encargo.ARCHIVO_JSON))
    enlaces.append(_enlace(r, "vacios", "Los vacíos provienen del registro de hechos de S02",
                           registro.ARCHIVO_MD, registro.ARCHIVO_JSON))

    # anexo (S01–S08)
    lineas_anexo = "\n".join(f"- {s} · `{c['archivo']}` · `{c['sha256']}` · estado: {c['estado']}"
                             for s, c in cadena.items())
    for s, c in cadena.items():
        enlaces.append(_enlace(r, "anexo", f"La entrega {s} es la que cita este borrador",
                               c["archivo"], c["archivo"], tipo="entrega"))
    anexo = ("Trazabilidad de las entregas de las que deriva este borrador (huellas SHA-256 sobre "
             "los bytes guardados y estado de firma):\n" + lineas_anexo + "\n\n"
             "Cada afirmación del borrador queda enlazada a su ficha, a su evidencia y a su entrega en "
             "la tabla de enlaces del anexo.")

    secciones = [
        _seccion(r, "encabezado", encabezado, "S01 (alcance)", [alcance.ARCHIVO_JSON], []),
        _seccion(r, "resumen", resumen_txt, "S08 (frase de gerencia)", [frases.ARCHIVO_JSON], nc_resumen),
        _seccion(r, "desarrollo", desarrollo, "S03–S06 (enunciado, cita, perfil, lista)",
                 [enunciado.ARCHIVO_JSON, cita.ARCHIVO_JSON, perfil.ARCHIVO_JSON, lista.ARCHIVO_JSON], nc_des),
        _seccion(r, "acciones", acciones, "S08 (frase técnica) y S07 (condiciones)",
                 [frases.ARCHIVO_JSON, encargo.ARCHIVO_JSON], nc_acc),
        _seccion(r, "vacios", vacios, "S07 (resumen del encargo) y S04 (vacíos heredados)",
                 [encargo.ARCHIVO_JSON, cita.ARCHIVO_JSON], []),
        _seccion(r, "anexo", anexo, "S01–S08", [a for _, a in CADENA], []),
    ]
    return secciones, enlaces, extra, avisos


def _resumen_no_consta(secciones: List[Dict[str, Any]]) -> str:
    partes = [(s["nombre"], x) for s in secciones for x in s["no_consta"]]
    con_material = sum(1 for s in secciones if not _sin_material(s))
    lineas = "\n".join(f"- {n} · {x['parte']}: {x['motivo']}" for n, x in partes) or "- Ninguna."
    return (f"Partes «no consta» del borrador ({len(partes)}), cada una con su motivo:\n{lineas}\n"
            f"Secciones con material: {con_material} de {len(secciones)}; "
            f"secciones «no consta»: {len(secciones) - con_material}.")


def _sin_material(s: Dict[str, Any]) -> bool:
    if s["nombre"] == "desarrollo":
        return len(s["no_consta"]) >= 1 + len(perfil.FUNCIONES) + 1
    if s["nombre"] in ("resumen",):
        return bool(s["no_consta"])
    return False


def _derivar(raiz, historial: List[Dict[str, Any]], entrega: Dict[str, Any], enc: Dict[str, Any],
             cadena: Dict[str, Any]) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]],
                                             Dict[str, str], Dict[str, Tuple[str, ...]], List[str]]:
    """Secciones propuestas + historial. Devuelve también el texto propuesto de cada sección
    (para juzgar contradicciones) y sus anclas propias."""
    secciones, enlaces, extra, avisos = _ensamblar(raiz, entrega, enc, cadena)
    vacios = next(s for s in secciones if s["nombre"] == "vacios")
    vacios["contenido"] += "\n\n" + _resumen_no_consta(secciones)
    propuestos = {s["nombre"]: s["contenido"] for s in secciones}
    por_nombre = {s["nombre"]: s for s in secciones}
    aportes: List[Dict[str, Any]] = []
    for ev in historial:
        if ev["tipo"] == "aporte":
            s = {"id": short_id("B", ev["seccion"]), "nombre": ev["seccion"], "titulo": ev["titulo"],
                 "origen": "aporte del auditor", "origenes": [], "contenido": ev["nuevo"],
                 "no_consta": [], "aporte": True, "estado_aprobacion": "revisado", "marcas": [],
                 "correcciones": [{"autor": ev["autor"], "fecha": ev["fecha"], "anterior": None,
                                   "nuevo": ev["nuevo"], "motivo": ev["motivo"]}]}
            por_nombre[ev["seccion"]] = s
            propuestos[ev["seccion"]] = ev["nuevo"]
            aportes.append(s)
        elif ev["tipo"] == "correccion":
            s = por_nombre.get(ev["seccion"])
            if s is None:
                continue
            s["contenido"] = ev["nuevo"]
            s["correcciones"].append({"autor": ev["autor"], "fecha": ev["fecha"],
                                      "anterior": ev["anterior"], "nuevo": ev["nuevo"],
                                      "motivo": ev["motivo"]})
            s["estado_aprobacion"] = "revisado"
    # Una corrección guardada que ya no cuadra con su origen actual queda marcada (FR-009).
    for s in secciones:
        if s["correcciones"]:
            huella = (s["origenes"][0]["sha256"] if s["origenes"] else "") or ""
            if contradicciones(propuestos[s["nombre"]], s["contenido"], huella, extra.get(s["nombre"], ())):
                s["marcas"] = [MARCA_CONTRADICE]
                avisos.append(f"La corrección de la sección «{s['nombre']}» contradice su entrega de "
                              "origen actual: revísela antes de firmar.")
    ordenadas = [por_nombre[n] for n in SECCIONES[:-1]] + aportes + [por_nombre["anexo"]]
    return ordenadas, enlaces, propuestos, extra, avisos


def _estado(historial: List[Dict[str, Any]]) -> str:
    estado = "borrador"
    for ev in historial:
        if ev["tipo"] in ("correccion", "aporte", "revision"):
            estado = "revisado"
    return estado


def _conteos(entrega: Dict[str, Any], secciones, enlaces) -> Dict[str, Any]:
    c = entrega.get("conteos", {})
    con_material = sum(1 for s in secciones if not _sin_material(s))
    return {"riesgos": c.get("riesgos", 0), "vacios": c.get("vacios", 0),
            "controles": c.get("controles", 0), "pendientes": c.get("pendientes", 0),
            "secciones": len(secciones), "secciones_con_material": con_material,
            "secciones_no_consta": len(secciones) - con_material,
            "partes_no_consta": sum(len(s["no_consta"]) for s in secciones),
            "enlaces": len(enlaces),
            "evidencias": sum(1 for e in enlaces if e["tipo"] == "evidencia"),
            "referencias_sin_copia": sum(1 for e in enlaces if e.get("sin_copia"))}


def _componer(origen, cadena, entrega, secciones, enlaces, historial, avisos) -> Dict[str, Any]:
    return {"producto": PRODUCTO, "version_esquema": VERSION_ESQUEMA, "cliente": CLIENTE,
            "origen": origen, "cadena": cadena, "secciones": secciones, "enlaces": enlaces,
            "conteos": _conteos(entrega, secciones, enlaces),
            "estado_aprobacion": _estado(historial), "historial": historial, "avisos": avisos}


# --- Escritura ----------------------------------------------------------------

def _anular_firma(raiz, historial: List[Dict[str, Any]], autor: str, fecha: str,
                  motivo: str = "Cambio posterior a la firma: se exige una nueva firma.") -> None:
    ruta = _rutas(raiz)["firma"]
    if ruta.exists():
        ruta.unlink()
        historial.append({"tipo": "firma_anulada", "autor": autor, "fecha": fecha, "motivo": motivo})


def _escribir(raiz, contenido: Dict[str, Any]) -> None:
    p = _rutas(raiz)
    p["json"].parent.mkdir(parents=True, exist_ok=True)
    p["json"].write_bytes(alcance.serializar(contenido))
    escribir_vista(raiz)


def _entorno(raiz) -> Tuple[Dict[str, Any], Dict[str, Any], Dict[str, Any], Dict[str, Any], List[str]]:
    _exigir_frases(raiz)
    try:
        entrega = frases.entregar(raiz)
        enc = encargo.entregar(raiz)
    except (frases.FrasesError, encargo.EncargoError) as e:
        raise BorradorError(f"la entrega vigente de S08 no está disponible ({e}): el borrador no se "
                            "arma sin ella; corrija las frases o el encargo y vuelva a abrir", 2)
    origen = _origen(raiz, entrega)
    cadena, cambiadas = _cadena(raiz, entrega, enc)
    return entrega, enc, origen, cadena, cambiadas


def _guardar(raiz, contenido: Dict[str, Any], evento: Dict[str, Any]) -> Dict[str, Any]:
    historial = contenido["historial"] + [evento]
    _anular_firma(raiz, historial, evento["autor"], evento["fecha"])
    entrega, enc, origen, cadena, _ = _entorno(raiz)
    secciones, enlaces, _, _, avisos = _derivar(raiz, historial, entrega, enc, cadena)
    nuevo = _componer(origen, cadena, entrega, secciones, enlaces, historial,
                      list(dict.fromkeys(contenido["avisos"] + avisos)))
    _escribir(raiz, nuevo)
    return nuevo


# --- Abrir (US1, FR-001, FR-014) ----------------------------------------------

def abrir(raiz, fecha: Optional[str] = None, autor: Optional[str] = None,
          motivo: Optional[str] = None) -> Dict[str, Any]:
    """Ensambla el borrador. Sin S08 → código 2. Una entrega intermedia cambiada → código 4.
    Firmado y con el origen cambiado → código 4, salvo que el auditor decida rehacerlo con
    `autor` y `motivo` (la firma se anula de forma explícita y queda en el historial)."""
    p = _rutas(raiz)
    entrega, enc, origen, cadena, cambiadas = _entorno(raiz)
    if cambiadas:
        raise BorradorError("cambiaron entregas intermedias después de que el encargo o las frases "
                            "registraran su huella: " + ", ".join(cambiadas) + ". Vuelva a abrir el "
                            "encargo y las frases antes del borrador; no se escribe nada.", 4)
    previo = cargar(raiz) if p["json"].exists() else None
    avisos: List[str] = []
    if previo is None:
        historial: List[Dict[str, Any]] = [{
            "tipo": "propuesta", "autor": RESPONSABLE_HERRAMIENTA, "fecha": fecha or now_iso(),
            "motivo": "Ensamblaje del borrador a partir de la entrega vigente de S08."}]
    else:
        historial = list(previo["historial"])
        if (previo["origen"]["sha256"] != origen["sha256"]
                or previo["origen"]["entrega_sha256"] != origen["entrega_sha256"]):
            avisos.append("Cambiaron las frases de origen (S08) desde la versión anterior del borrador.")
    secciones, enlaces, _, _, av = _derivar(raiz, historial, entrega, enc, cadena)
    contenido = _componer(origen, cadena, entrega, secciones, enlaces, historial, avisos + av)
    if previo is not None and alcance.serializar(contenido) != p["json"].read_bytes() \
            and estado_efectivo(raiz) == "firmado":
        if not (autor and motivo):
            raise BorradorError("El borrador está firmado y su origen cambió. No se actualiza solo: "
                                "para rehacerlo, el auditor lo decide con «--autor» y «--motivo» "
                                "(la firma se anula y se exige una nueva).", 4)
        autor_l = alcance.limpiar(_exigir(autor, "el autor"))
        motivo_l = _texto_libre(motivo, "el motivo")
        _anular_firma(raiz, historial, autor_l, fecha or now_iso(), motivo_l)
        secciones, enlaces, _, _, av = _derivar(raiz, historial, entrega, enc, cadena)
        contenido = _componer(origen, cadena, entrega, secciones, enlaces, historial, avisos + av)
    _escribir(raiz, contenido)
    return contenido


# --- Corregir, agregar, revisar, firmar (US2, FR-007, FR-008) -------------------

def _nombres(contenido: Dict[str, Any]) -> List[str]:
    return [s["nombre"] for s in contenido["secciones"]]


def corregir(raiz, seccion: str, valor: str, motivo: str, autor: str,
             fecha: Optional[str] = None) -> Dict[str, Any]:
    """Corrige la redacción de una sección (también reordenar el desarrollo o ajustar las
    acciones). Se rechaza si contradice su origen o si inventa responsables o fechas."""
    motivo = _texto_libre(motivo, "el motivo")
    autor = alcance.limpiar(_exigir(autor, "el autor"))
    nuevo_valor = texto_seccion(valor)
    contenido = _cargar_vigente(raiz)
    if seccion not in _nombres(contenido):
        raise BorradorError(f"sección no válida: {seccion} (use {', '.join(_nombres(contenido))})")
    entrega, enc, _, cadena, _ = _entorno(raiz)
    _, _, propuestos, extra, _ = _derivar(raiz, contenido["historial"], entrega, enc, cadena)
    actual = next(s for s in contenido["secciones"] if s["nombre"] == seccion)
    huella = (actual["origenes"][0]["sha256"] if actual["origenes"] else contenido["origen"]["sha256"]) or ""
    problemas = contradicciones(propuestos[seccion], nuevo_valor, huella, extra.get(seccion, ()))
    if problemas:
        raise BorradorError("la corrección contradice su entrega de origen: " + "; ".join(problemas))
    inventados = _inventados(propuestos[seccion], nuevo_valor)
    if inventados:
        raise BorradorError("el borrador no admite " + " ni ".join(inventados) + " inventados: las "
                            "acciones se proponen sin responsables ni fechas (FR-006)")
    ev = {"tipo": "correccion", "autor": autor, "fecha": fecha or now_iso(), "seccion": seccion,
          "anterior": actual["contenido"], "nuevo": nuevo_valor, "motivo": motivo}
    return next(s for s in _guardar(raiz, contenido, ev)["secciones"] if s["nombre"] == seccion)


def agregar(raiz, titulo: str, valor: str, motivo: str, autor: str,
            fecha: Optional[str] = None) -> Dict[str, Any]:
    """Añade una sección escrita a mano por el auditor (su aporte). Pasa por el mismo filtro y
    no puede introducir conteos que no consten en las entregas."""
    titulo = _texto_libre(titulo, "el título")
    motivo = _texto_libre(motivo, "el motivo")
    autor = alcance.limpiar(_exigir(autor, "el autor"))
    nuevo_valor = texto_seccion(valor)
    contenido = _cargar_vigente(raiz)
    nombre = PREFIJO_APORTE + alcance._slug(titulo)
    if nombre in _nombres(contenido):
        raise BorradorError(f"ya existe la sección {nombre}: corríjala con «borrador corregir»")
    base = "\n".join(s["contenido"] for s in contenido["secciones"])
    problemas = contradicciones(base, nuevo_valor, contenido["origen"]["sha256"])
    problemas = [p for p in problemas if "introduce" in p]
    if problemas:
        raise BorradorError("el aporte contradice las entregas: " + "; ".join(problemas))
    inventados = _inventados("", nuevo_valor)
    if inventados:
        raise BorradorError("el borrador no admite " + " ni ".join(inventados) + " inventados (FR-006)")
    ev = {"tipo": "aporte", "autor": autor, "fecha": fecha or now_iso(), "seccion": nombre,
          "titulo": titulo, "anterior": None, "nuevo": nuevo_valor, "motivo": motivo}
    return next(s for s in _guardar(raiz, contenido, ev)["secciones"] if s["nombre"] == nombre)


def revisar(raiz, autor: str, motivo: str, fecha: Optional[str] = None) -> Dict[str, Any]:
    motivo = _texto_libre(motivo, "el motivo")
    autor = alcance.limpiar(_exigir(autor, "el autor"))
    contenido = _cargar_vigente(raiz)
    return _guardar(raiz, contenido, {"tipo": "revision", "autor": autor,
                                      "fecha": fecha or now_iso(), "motivo": motivo})


def firmar(raiz, firmante: str, motivo: str, fecha: Optional[str] = None) -> Dict[str, Any]:
    """Única vía a «firmado» (FR-008). Exige «revisado», todas las secciones completas y
    consistentes con sus entregas, y el anexo sin enlaces rotos."""
    firmante = alcance.limpiar(_exigir(firmante, "el nombre del firmante"))
    motivo = _texto_libre(motivo, "la justificación de la firma")
    contenido = _cargar_vigente(raiz)
    if contenido["estado_aprobacion"] != "revisado":
        raise BorradorError("solo se firma un borrador «revisado»: registre una corrección o una revisión")
    faltan = [n for n in SECCIONES if n not in _nombres(contenido)]
    vacias = [s["nombre"] for s in contenido["secciones"] if not s["contenido"].strip()]
    if faltan or vacias:
        raise BorradorError("no se puede firmar: secciones incompletas en " + ", ".join(faltan + vacias))
    marcadas = [s["nombre"] for s in contenido["secciones"] if s.get("marcas")]
    v = verificar(raiz)
    problemas = []
    if marcadas:
        problemas.append("secciones que contradicen su origen: " + ", ".join(marcadas))
    if v["secciones_alteradas"]:
        problemas.append("secciones con origen alterado: " + ", ".join(v["secciones_alteradas"]))
    if v["enlaces_rotos"]:
        problemas.append("enlaces del anexo que no verifican: "
                         + ", ".join(e["ficha"] for e in v["enlaces_rotos"]))
    if problemas:
        raise BorradorError("no se puede firmar: " + "; ".join(problemas))
    p = _rutas(raiz)
    firma = {"archivo": ARCHIVO_JSON, "sha256": sha256_file(p["json"]), "firmante": firmante,
             "fecha": fecha or now_iso(), "motivo": motivo,
             "secciones_al_firmar": len(contenido["secciones"]),
             "enlaces_al_firmar": len(contenido["enlaces"]),
             "partes_no_consta_al_firmar": contenido["conteos"]["partes_no_consta"],
             "nota": NOTA_FIRMA}
    p["firma"].write_bytes(alcance.serializar(firma))
    escribir_vista(raiz)
    return firma


# --- Verificar y entregar (US4, FR-009, FR-013) --------------------------------

def comprobar_enlace(raiz, e: Dict[str, Any]) -> Optional[str]:
    """Causa por la que un enlace no verifica, o None. Una referencia sin copia cuyo original no
    está a la vista no se puede verificar aquí: no se cuenta como rota (se declara en el anexo)."""
    r = Path(raiz)
    ruta = r / e["ficha"]
    if e.get("sin_copia") and not ruta.is_file():
        return None
    if not ruta.is_file():
        return f"no existe {e['ficha']}"
    try:
        h = sha256_file(ruta)
    except OSError:
        return f"no se puede leer {e['ficha']}"
    if h != e.get("huella_ficha"):
        return f"la huella de {e['ficha']} no corresponde (esperada {e.get('huella_ficha')})"
    if e.get("origen") and _sha(r, e["origen"]) != e.get("huella_origen"):
        return f"origen alterado: la huella de {e['origen']} no corresponde (esperada {e.get('huella_origen')})"
    return None


def verificar(raiz) -> Dict[str, Any]:
    """Recalcula, sin regenerar nada: la huella del producto contra la firma; la entrega de S08
    contra la registrada; cada entrega de la cadena; el origen de cada sección («origen
    alterado») y cada enlace del anexo, con la referencia exacta del que no verifica."""
    p = _rutas(raiz)
    if not p["json"].exists():
        raise BorradorError(f"no existe {ARCHIVO_JSON}", 2)
    actual = sha256_file(p["json"])
    ilegible = False
    try:
        contenido = cargar(raiz)
    except ValueError:
        contenido = {"secciones": [], "origen": {}, "enlaces": [], "cadena": {}}
        ilegible = True
    r = Path(raiz)
    entrega_ok = True
    if contenido.get("origen"):
        entrega_ok = not _origen_cambio(raiz, contenido)
    cadena_alteradas = [] if ilegible else _cadena_alterada(raiz, contenido)
    secciones_alteradas = [s["nombre"] for s in contenido["secciones"]
                           if any(_sha(r, o["archivo"]) != o["sha256"] for o in s.get("origenes", []))]
    enlaces_rotos = []
    for e in contenido.get("enlaces", []):
        causa = comprobar_enlace(raiz, e)
        if causa:
            enlaces_rotos.append({"id": e["id"], "seccion": e["seccion"], "ficha": e["ficha"],
                                  "huella_esperada": e.get("huella_ficha"), "causa": causa})
    v: Dict[str, Any] = {"sha256_actual": actual, "sha256_firmado": None, "huella_ok": None,
                         "entrega_ok": entrega_ok, "cadena_alteradas": cadena_alteradas,
                         "secciones_alteradas": secciones_alteradas, "enlaces_rotos": enlaces_rotos,
                         "anexo_rotos": sorted({e["ficha"] for e in enlaces_rotos})}
    if not p["firma"].exists():
        v["estado"] = "sin firma"
    else:
        firma = json.loads(p["firma"].read_bytes().decode("utf-8"))
        v["sha256_firmado"] = firma.get("sha256")
        v["huella_ok"] = firma.get("sha256") == actual
        if v["huella_ok"]:
            v.update(estado="firmado", firmante=firma.get("firmante"), fecha=firma.get("fecha"),
                     motivo=firma.get("motivo"))
        else:
            v["estado"] = "revisado (firma no aplica)"
    if ilegible:
        v.update(estado="revisado (json ilegible)", estado_informado="revisado (json ilegible)",
                 integro=False, codigo=3)
        return v
    origen_mal = (not entrega_ok) or bool(cadena_alteradas) or bool(secciones_alteradas)
    partes = []
    if origen_mal:
        partes.append("origen alterado")
    if enlaces_rotos:
        partes.append("enlaces rotos en el anexo")
    v["estado_informado"] = v["estado"] + (" con " + " y con ".join(partes) if partes else "")
    if v["huella_ok"] is False:
        v["codigo"] = 3
    elif origen_mal:
        v["codigo"] = 4
    elif enlaces_rotos:
        v["codigo"] = 3
    else:
        v["codigo"] = 0
    v["integro"] = v["codigo"] == 0
    return v


def estado_efectivo(raiz) -> str:
    v = verificar(raiz)
    if v["estado"] == "firmado":
        return "firmado"
    if v["estado"].startswith("revisado"):
        return "revisado"
    return cargar(raiz)["estado_aprobacion"]


def entregar(raiz) -> Dict[str, Any]:
    """Lo que recibe S10 (FR-013): el borrador completo —secciones, enlaces del anexo, cadena
    S01–S08 con huellas y estado de firma, conteos— y sus inconsistencias abiertas."""
    contenido = cargar(raiz)
    faltan = [k for k in ("cadena", "enlaces", "conteos") if k not in contenido]
    if faltan:
        raise BorradorError(f"{ARCHIVO_JSON} es de un esquema anterior (falta {', '.join(faltan)}): "
                            "ejecute «borrador abrir» para regenerarlo", 4)
    v = verificar(raiz)
    inconsistencias = ([f"entrega {s} alterada" for s in v["cadena_alteradas"]]
                       + [f"sección {s}: origen alterado" for s in v["secciones_alteradas"]]
                       + [f"enlace {e['id']} ({e['ficha']}): {e['causa']}" for e in v["enlaces_rotos"]]
                       + ([] if v["entrega_ok"] else ["las frases de origen (S08) cambiaron"]))
    return {"producto": PRODUCTO, "firmado": v["estado"] == "firmado", "estado": v["estado_informado"],
            "huella": v["sha256_actual"], "cliente": contenido["cliente"], "origen": contenido["origen"],
            "cadena": contenido["cadena"], "secciones": contenido["secciones"],
            "enlaces": contenido["enlaces"], "conteos": contenido["conteos"],
            "inconsistencias": inconsistencias, "anexo_rotos": v["anexo_rotos"]}


# --- Vista legible (FR-012, principio VIII) -------------------------------------

def _celda(t: Any) -> str:
    return str(t if t not in (None, "") else "—").replace("|", "\\|").replace("\n", " ")


def vista(raiz) -> str:
    contenido = cargar(raiz)
    v = verificar(raiz)
    estado = estado_efectivo(raiz)
    origen = contenido["origen"]
    c = contenido["conteos"]
    L: List[str] = [f"# Borrador del informe de cierre — {contenido['cliente']}", "",
                    "> Producto de la herramienta C4A: propone; el auditor corrige y firma.",
                    f"> {NOTA_BORRADOR}", f"> {NOTA_NO_CONSTA}", "",
                    f"- Estado: {estado} · huella `{v['sha256_actual']}`",
                    f"- Verificación: {v['estado_informado']}",
                    f"- Origen: `{origen['archivo']}` (huella `{origen['sha256']}`; "
                    f"S08 {'firmada' if origen['firmado'] else 'sin firmar'})",
                    f"- Secciones: {c['secciones']} ({c['secciones_con_material']} con material, "
                    f"{c['secciones_no_consta']} «no consta») · partes «no consta»: {c['partes_no_consta']} · "
                    f"enlaces: {c['enlaces']} ({c['evidencias']} evidencias, "
                    f"{c['referencias_sin_copia']} referencias sin copia)", ""]
    for a in contenido["avisos"]:
        L.append(f"- Aviso: {a}")
    L += ["", "## Estado de la cadena S01–S08", "", "| Sprint | Entrega | Estado | Huella |",
          "|---|---|---|---|"]
    for s, x in contenido["cadena"].items():
        L.append(f"| {s} | `{x['archivo']}` | {_celda(x['estado'])} | `{x['sha256']}` |")
    for i, s in enumerate(contenido["secciones"], 1):
        L += ["", f"## {i}. {s['titulo']}", "",
              f"_Origen: {s['origen']}"
              + "".join(f" · `{o['archivo']}` (`{o['sha256']}`)" for o in s["origenes"])
              + f" · estado: {s['estado_aprobacion']}"
              + (f" · correcciones: {len(s['correcciones'])}" if s["correcciones"] else "")
              + (f" · marcas: {', '.join(s['marcas'])}" if s.get("marcas") else "") + "_", "",
              s["contenido"]]
        if s["nombre"] == "anexo":
            L += ["", "### Enlaces de trazabilidad (afirmación → ficha → huella)", "",
                  "| Enlace | Sección | Afirmación | Ficha o evidencia | Huella esperada | Entrega | Nota |",
                  "|---|---|---|---|---|---|---|"]
            for e in contenido["enlaces"]:
                L.append(f"| `{e['id']}` | {e['seccion']} | {_celda(e['afirmacion'])} | `{_celda(e['ficha'])}` | "
                         f"`{_celda(e['huella_ficha'])}` | `{_celda(e['origen'])}` | {_celda(e['nota'])} |")
            if v["enlaces_rotos"]:
                L += ["", "Enlaces que no verifican:"]
                L += [f"- `{e['id']}` · `{e['ficha']}`: {e['causa']}" for e in v["enlaces_rotos"]]
    L += ["", "## Historial", "", "| Tipo | Autor | Fecha | Sección | Motivo |", "|---|---|---|---|---|"]
    for ev in contenido["historial"]:
        L.append(f"| {ev['tipo']} | {_celda(ev['autor'])} | {_celda(ev['fecha'])} | "
                 f"{_celda(ev.get('seccion'))} | {_celda(ev.get('motivo'))} |")
    return "\n".join(L) + "\n"


def escribir_vista(raiz) -> Path:
    p = _rutas(raiz)
    p["md"].write_bytes(vista(raiz).encode("utf-8"))
    return p["md"]
