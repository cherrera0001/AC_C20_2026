"""S08 — Las dos frases: el mismo resultado para la gerencia y para quien corrige.

La herramienta ABRE las dos frases a partir de la entrega de S07 (`encargo.entregar`, que
consolida hechos, riesgos, citas, perfil, lista y condiciones con sus huellas) y PROPONE ambas
redacciones: la frase de gerencia en lenguaje de negocio, sin identificadores de controles
ni rutas, y la frase de quien corrige con remisión a fichas, huellas y condiciones. Ambas
MUST decir el mismo resultado: mismos conteos por dimensión (riesgos, vacíos, causas,
dominios, controles, pendientes) y mismos vacíos con la misma causa (FR-003, FR-005). El
auditor CORRIGE con motivo —una corrección que rompa la consistencia entre registros se
rechaza con el detalle por dimensión (FR-007)—, REVISA y FIRMA (principio I). Las frases no
dictaminan: comunican lo registrado, sin estados de cumplimiento (FR-006). Nada de este
módulo abre la compuerta ni escribe fuera de `04_informe/`.

Archivos que produce (FR-011, FR-012):
  - 04_informe/frases_s08.json        contenido canónico (lo que se firma)
  - 04_informe/frases_s08.firma.json  firma: firmante, fecha, justificación y huella
  - 04_informe/frases_s08.md          vista legible para un tercero
  - 04_informe/frase-gerencia.md      ficha legible de la frase de gerencia
  - 04_informe/frase-tecnica.md       ficha legible de la frase de quien corrige

Contrato: specs/008-dos-frases/contracts/cli-frases.md y data-model.md.
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from . import alcance
from . import encargo
from . import registro
from .util import now_iso, sha256_bytes, sha256_file

PRODUCTO = "S08 — Las dos frases"
VERSION_ESQUEMA = "1"

APROBACION = ("borrador", "revisado")  # «firmado» se deriva de una firma válida
FRASES = ("gerencia", "tecnica")
EVENTOS = ("propuesta", "correccion", "revision", "firma_anulada")
DIMENSIONES = ("riesgos", "vacios", "causas", "dominios", "controles", "pendientes")
MARCA_ALTERADO = encargo.MARCA_ALTERADO  # «origen alterado»

NOTA_FIRMA = "Firmar las frases no abre la compuerta de autorización."
NOTA_PARIDAD = ("Las dos frases dicen el mismo resultado: si difieren en un hecho, la "
                "verificación lo marca como inconsistencia.")
NOTA_VACIO = "Un vacío es trabajo pendiente: no es un resultado favorable ni una ausencia de problemas."

ARCHIVO_JSON = "04_informe/frases_s08.json"
ARCHIVO_MD = "04_informe/frases_s08.md"
ARCHIVO_FIRMA = "04_informe/frases_s08.firma.json"
FICHA_GERENCIA = "04_informe/frase-gerencia.md"
FICHA_TECNICA = "04_informe/frase-tecnica.md"
RESPONSABLE_HERRAMIENTA = "C4A (propuesta de la herramienta)"

# Causa de un vacío en cada registro: la técnica nombra el motivo heredado; la de gerencia lo
# dice en lenguaje de negocio (singular, plural). La misma causa, dos registros (FR-005).
_CAUSA_GERENCIA = {
    registro.MOTIVO_COMPUERTA: ("pendiente de autorización", "pendientes de autorización"),
    registro.MOTIVO_DOCUMENTAL: ("pendiente de documentación", "pendientes de documentación"),
    registro.MOTIVO_SIN_EVIDENCIA: ("sin evidencia aportada", "sin evidencia aportada"),
}
_CERO_RIESGOS = "no se enunciaron riesgos"
_CERO_VACIOS = "no quedan vacíos declarados"

# Identificadores de controles que la frase de gerencia no lleva (FR-004): ISO A.x, NIST CSF
# categoría (GV.OC, PR.AA…), salvaguarda o control CIS numerado.
_RE_ID_CONTROL = re.compile(r"\bA\.\d|\b(?:GV|ID|PR|DE|RS|RC)\.[A-Z]{2}\b|"
                            r"(?i:\b(?:CIS|salvaguarda|control)\s+\d+(?:\.\d+)?\b)")
# Lo que nunca se dice de un vacío ni de «cero riesgos» (FR-006, principio II).
_RE_FAVORABLE = re.compile(r"(?i)\bsin hallazgos\b|\btodo en orden\b")


class FrasesError(Exception):
    """Operación rechazada. `codigo` sigue contracts/cli-frases.md."""

    def __init__(self, mensaje: str, codigo: int = 1):
        super().__init__(mensaje)
        self.codigo = codigo


# --- Rutas, lectura y filtros ------------------------------------------------

def _rutas(raiz) -> Dict[str, Path]:
    r = Path(raiz)
    return {"raiz": r, "json": r / ARCHIVO_JSON, "md": r / ARCHIVO_MD, "firma": r / ARCHIVO_FIRMA,
            "encargo": r / encargo.ARCHIVO_JSON}


def cargar(raiz) -> Dict[str, Any]:
    ruta = _rutas(raiz)["json"]
    if not ruta.exists():
        raise FrasesError(f"no existe {ARCHIVO_JSON}: ejecute primero «frases abrir»", 2)
    return json.loads(ruta.read_bytes().decode("utf-8"))


def _exigir(valor: Optional[str], nombre: str) -> str:
    v = (valor or "").strip()
    if not v:
        raise FrasesError(f"falta {nombre}: es obligatorio")
    return v


def _texto_libre(valor: Optional[str], nombre: str, obligatorio: bool = True) -> str:
    """Filtro de S02 (FR-016): sin estados de cumplimiento, puertos, comandos ni credenciales;
    las direcciones de red se reemplazan con la remisión fija."""
    v = _exigir(valor, nombre) if obligatorio else (valor or "").strip()
    for clase, patron in registro._PROHIBIDOS:
        if patron.search(v):
            raise FrasesError(f"{nombre} contiene {clase}: las frases no lo admiten (FR-016)")
    return alcance.limpiar(v)


def _texto_frase(valor: Optional[str]) -> str:
    """Texto de una frase: filtro de S02 por línea (conserva los saltos) y sin «sin hallazgos»
    ni «todo en orden» (FR-006)."""
    v = _exigir(valor, "el valor nuevo")
    for clase, patron in registro._PROHIBIDOS:
        if patron.search(v):
            raise FrasesError(f"el valor nuevo contiene {clase}: las frases no lo admiten (FR-016)")
    if _RE_FAVORABLE.search(v):
        raise FrasesError("el valor nuevo presenta lo no verificado como resultado favorable "
                          "(«sin hallazgos» o «todo en orden»): las frases no lo admiten (FR-006)")
    lineas = [alcance._RE_IP.sub(alcance.REMISION_RED, x).rstrip() for x in v.replace("\r\n", "\n").split("\n")]
    return "\n".join(lineas).strip()


# --- Contexto de origen (FR-001, FR-002) ------------------------------------

def _entrega_actual(raiz) -> Dict[str, Any]:
    return encargo.entregar(raiz)


def _contexto(raiz, entrega: Dict[str, Any]) -> Dict[str, Any]:
    p = _rutas(raiz)
    return {"archivo": encargo.ARCHIVO_JSON,
            "sha256": sha256_file(p["encargo"]),
            "entrega_sha256": sha256_bytes(alcance.serializar(entrega)),
            "firmado": False,  # el encargo no se firma por diseño (S07)
            "integro": bool(entrega["integro"]),
            "estado": entrega["estado"],
            "cadena": {s: {"firmado": bool(c.get("firmado", c.get("estado") == "firmado")),
                           "estado": c["estado"]} for s, c in sorted(entrega["cadena"].items())}}


def _exigir_encargo(raiz) -> None:
    if not _rutas(raiz)["encargo"].exists():
        raise FrasesError(f"no existe {encargo.ARCHIVO_JSON}: falta el producto anterior de S07; "
                          "ejecute primero «encargo abrir»", 2)


def _origen_cambio(raiz, contenido: Dict[str, Any]) -> bool:
    p = _rutas(raiz)
    ctx = contenido["origen"]
    if not p["encargo"].exists():
        return True
    if sha256_file(p["encargo"]) != ctx["sha256"]:
        return True
    actual = _entrega_actual(raiz)
    return sha256_bytes(alcance.serializar(actual)) != ctx["entrega_sha256"]


def _cargar_vigente(raiz) -> Dict[str, Any]:
    contenido = cargar(raiz)
    if _origen_cambio(raiz, contenido):
        raise FrasesError("el encargo de origen (S07) cambió desde que se abrieron las frases: "
                          "ejecute «frases abrir» y revise antes de cambiar nada", 4)
    return contenido


# --- Conteos esperados y propuestas (FR-003, FR-004, FR-005) -----------------

def _plural(n: int, singular: str, plural: str) -> str:
    return f"{n} {singular if n == 1 else plural}"


def _causa_gerencia(motivo: str, n: int) -> str:
    sing, plur = _CAUSA_GERENCIA.get(motivo, (f"pendiente por {motivo}", f"pendientes por {motivo}"))
    return f"{n} {sing if n == 1 else plur}"


def _conteos(entrega: Dict[str, Any]) -> Dict[str, Any]:
    r = entrega["resumen"]
    heredadas = [c for c in entrega.get("condiciones", []) if c.get("origen") == "S03"]
    por_causa = dict(r.get("vacios_por_causa") or {})
    if not por_causa and r.get("vacios"):  # encargo anterior al conteo por causa
        por_causa = {"sin causa registrada": r["vacios"]}
    return {"riesgos": r.get("riesgos", 0), "vacios": r.get("vacios", 0),
            "controles": r.get("controles_seleccionados", 0),
            "pendientes": r.get("controles_pendientes", 0),
            "causas": {m: por_causa[m] for m in sorted(por_causa)},
            "dominios": len({(c.get("dominio") or {}).get("fila") or "activo" for c in heredadas})}


def _proponer(entrega: Dict[str, Any], huella_encargo: str) -> Dict[str, Any]:
    r = entrega["resumen"]
    c = _conteos(entrega)
    activo = r.get("activo", "el activo")
    R, V, D, C, P = c["riesgos"], c["vacios"], c["dominios"], c["controles"], c["pendientes"]
    # gerencia: un párrafo, lenguaje de negocio, sin identificadores ni rutas
    if R:
        g = [f"La revisión de {activo} dejó {_plural(R, 'riesgo enunciado', 'riesgos enunciados')} "
             "sobre lo verificado."]
    else:
        g = [f"En la revisión de {activo} {_CERO_RIESGOS} sobre lo verificado; eso no significa "
             "ausencia de problemas: solo describe lo que se pudo verificar."]
    if V:
        causas = ", ".join(_causa_gerencia(m, n) for m, n in c["causas"].items())
        g.append(f"Quedan {_plural(V, 'vacío', 'vacíos')} por verificar en "
                 f"{_plural(D, 'área', 'áreas')} ({causas}): es trabajo pendiente, no un resultado favorable.")
    else:
        g.append(f"{_CERO_VACIOS[0].upper()}{_CERO_VACIOS[1:]}.")
    g.append("La lectura se organizó con las seis funciones del NIST CSF 2.0 y se proponen "
             f"{_plural(C, 'medida de protección aplicable', 'medidas de protección aplicables')} "
             f"({_plural(P, 'pendiente de confirmar', 'pendientes de confirmar')}).")
    g.append("El detalle técnico y lo que falta para quien corrige van en la parte técnica del informe.")
    gerencia = " ".join(g)
    # quien corrige: apartados, remisión a fichas, huellas y condiciones
    t = [f"Resultado técnico de la revisión de {activo}. Encargo de origen: {encargo.ARCHIVO_JSON} "
         f"(huella {huella_encargo}).", ""]
    if R:
        t.append(f"Riesgos enunciados: {_plural(R, 'riesgo', 'riesgos')}, con fichas en "
                 "03_hallazgos/enunciado-*.md y su cita en 03_hallazgos/cita-*.md.")
    else:
        t.append(f"Riesgos enunciados: {_CERO_RIESGOS} sobre lo verificado (sin fichas de riesgo).")
    t.append(f"Citas con marco y versión: {r.get('citas', 0)}; funciones del perfil con material: "
             f"{r.get('funciones_con_material', 0)} de 6.")
    t.append(f"Controles CIS propuestos: {_plural(C, 'control', 'controles')} "
             f"({_plural(P, 'pendiente de confirmar', 'pendientes de confirmar')} o documentales), "
             "con fichas en 03_hallazgos/lista-*.md.")
    t.append("")
    if V:
        t.append(f"Vacíos declarados: {_plural(V, 'vacío', 'vacíos')} en {_plural(D, 'dominio', 'dominios')} "
                 "(misma causa en ambos registros):")
        t += [f"- {n} por {m}" for m, n in c["causas"].items()]
        t.append("")
        t.append("Condiciones de la repetición (01_plan/encargo_s07.json):")
        for x in entrega.get("condiciones", []):
            if x.get("origen") != "S03":
                continue
            dominio = (x.get("dominio") or {}).get("valor") or "el activo"
            t.append(f"- paso {x['paso']} · {dominio} · {x['motivo']}: {x['texto']}")
    else:
        t.append(f"Vacíos declarados: {_CERO_VACIOS}.")
    t += ["", "Quien corrige: cada riesgo remite a su ficha y a sus evidencias con huella; lo que falta "
          "por verificar quedó escrito como condición en el encargo."]
    return {"gerencia": gerencia, "tecnica": "\n".join(t), "conteos": c}


def _derivar(entrega: Dict[str, Any], huella_encargo: str, historial: List[Dict[str, Any]]) -> Dict[str, Any]:
    propuesta = _proponer(entrega, huella_encargo)
    frases = {nombre: {"texto": propuesta[nombre], "estado_aprobacion": "borrador", "correcciones": []}
              for nombre in FRASES}
    for ev in historial:
        if ev["tipo"] == "correccion":
            f = frases[ev["frase"]]
            f["texto"] = ev["nuevo"]
            f["estado_aprobacion"] = "revisado"
            f["correcciones"].append({"autor": ev["autor"], "fecha": ev["fecha"],
                                      "anterior": ev["anterior"], "nuevo": ev["nuevo"],
                                      "motivo": ev["motivo"]})
    return {"frases": frases, "conteos": propuesta["conteos"]}


def _estado(historial: List[Dict[str, Any]]) -> str:
    return "revisado" if any(ev["tipo"] in ("correccion", "revision") for ev in historial) else "borrador"


def _componer(origen, derivado, historial, avisos) -> Dict[str, Any]:
    return {"producto": PRODUCTO, "version_esquema": VERSION_ESQUEMA, "origen": origen,
            "frases": derivado["frases"], "conteos": derivado["conteos"],
            "estado_aprobacion": _estado(historial), "historial": historial, "avisos": avisos}


# --- Consistencia entre las dos frases (FR-009) ------------------------------

_PATRONES = {
    "gerencia": {"riesgos": r"(\d+)\s+riesgos?\b", "vacios": r"(\d+)\s+vacíos?\b",
                 "dominios": r"(\d+)\s+áreas?\b", "controles": r"(\d+)\s+medidas? de protección",
                 "pendientes": r"(\d+)\s+pendientes? de confirmar"},
    "tecnica": {"riesgos": r"(\d+)\s+riesgos?\b", "vacios": r"(\d+)\s+vacíos?\b",
                "dominios": r"(\d+)\s+dominios?\b", "controles": r"(\d+)\s+controles?\b",
                "pendientes": r"(\d+)\s+pendientes? de confirmar"},
}
_CERO = {"riesgos": _CERO_RIESGOS, "vacios": _CERO_VACIOS}


def contar(texto: str, frase: str, motivos: Tuple[str, ...] = ()) -> Dict[str, Any]:
    """Lo que dice una frase, por dimensión: números leídos y vacíos por causa. `motivos`
    agrega causas fuera del vocabulario fijo (las que registra la entrega)."""
    leidos: Dict[str, Any] = {}
    for dim, patron in _PATRONES[frase].items():
        nums = sorted({int(n) for n in re.findall(patron, texto, re.IGNORECASE)})
        if not nums and dim in _CERO and _CERO[dim] in texto.lower():
            nums = [0]
        leidos[dim] = nums
    causas: Dict[str, List[int]] = {}
    todos = set(_CAUSA_GERENCIA) | set(motivos)
    if frase == "tecnica":
        todos |= {m.strip() for m in re.findall(r"\d+\s+por\s+([^\n,;)]+)", texto)}
    for m in sorted(todos):
        if frase == "tecnica":
            patron = rf"(\d+)\s+por\s+{re.escape(m)}"
        else:
            sing, plur = _CAUSA_GERENCIA.get(m, (f"pendiente por {m}", f"pendientes por {m}"))
            patron = rf"(\d+)\s+(?:{re.escape(sing)}|{re.escape(plur)})"
        nums = sorted({int(n) for n in re.findall(patron, texto)})
        if nums:
            causas[m] = nums
    leidos["causas"] = causas
    return leidos


def _inconsistencias(contenido: Dict[str, Any]) -> List[str]:
    """Diferencias de contenido factual entre las dos frases y la entrega, por dimensión."""
    problemas: List[str] = []
    c = contenido["conteos"]
    for nombre in FRASES:
        texto = contenido["frases"][nombre]["texto"]
        if not texto.strip():
            problemas.append(f"{nombre}: frase vacía")
            continue
        leidos = contar(texto, nombre, tuple(c.get("causas", {})))
        for dim in ("riesgos", "vacios", "dominios", "controles", "pendientes"):
            esperado = c.get(dim, 0)
            vistos = leidos[dim]
            if vistos and vistos != [esperado]:
                problemas.append(f"{nombre}: {dim} {vistos} distinto del registrado ({esperado})")
            elif not vistos and (esperado or dim in _CERO):
                problemas.append(f"{nombre}: {dim} no declarado (registrado: {esperado})")
        causas_esp = c.get("causas", {})
        for m, n in causas_esp.items():
            visto = leidos["causas"].get(m)
            if visto != [n]:
                problemas.append(f"{nombre}: causas «{m}» {visto or 'no declarada'} distinto del "
                                 f"registrado ({n})")
        for m, visto in leidos["causas"].items():
            if m not in causas_esp:
                problemas.append(f"{nombre}: causas «{m}» {visto} no registrada en la entrega")
        if _RE_FAVORABLE.search(texto):
            problemas.append(f"{nombre}: presenta lo no verificado como resultado favorable (FR-006)")
    g = contenido["frases"]["gerencia"]["texto"]
    if _RE_ID_CONTROL.search(g):
        problemas.append("gerencia: contiene identificadores de controles (FR-004)")
    return problemas


# --- Abrir (US1, FR-001, FR-014) ---------------------------------------------

def _anular_firma(raiz, historial: List[Dict[str, Any]], autor: str, fecha: str) -> None:
    ruta = _rutas(raiz)["firma"]
    if ruta.exists():
        ruta.unlink()
        historial.append({"tipo": "firma_anulada", "autor": autor, "fecha": fecha,
                          "motivo": "Cambio posterior a la firma: se exige una nueva firma."})


def _escribir(raiz, contenido: Dict[str, Any]) -> None:
    p = _rutas(raiz)
    p["json"].parent.mkdir(parents=True, exist_ok=True)
    p["json"].write_bytes(alcance.serializar(contenido))
    escribir_vista(raiz)


def _guardar(raiz, contenido: Dict[str, Any], evento: Dict[str, Any]) -> Dict[str, Any]:
    historial = contenido["historial"] + [evento]
    _anular_firma(raiz, historial, evento["autor"], evento["fecha"])
    entrega = _entrega_actual(raiz)
    origen = _contexto(raiz, entrega)
    nuevo = _componer(origen, _derivar(entrega, origen["sha256"], historial), historial, contenido["avisos"])
    _escribir(raiz, nuevo)
    return nuevo


def abrir(raiz, fecha: Optional[str] = None) -> Dict[str, Any]:
    _exigir_encargo(raiz)
    p = _rutas(raiz)
    previo = cargar(raiz) if p["json"].exists() else None
    entrega = _entrega_actual(raiz)
    origen = _contexto(raiz, entrega)
    avisos: List[str] = []
    if previo is None:
        historial: List[Dict[str, Any]] = [{
            "tipo": "propuesta", "autor": RESPONSABLE_HERRAMIENTA, "fecha": fecha or now_iso(),
            "motivo": "Propuesta de las dos frases a partir de la entrega vigente de S07."}]
    else:
        historial = previo["historial"]
        if _origen_cambio(raiz, previo):
            avisos.append("Cambió el encargo de origen (S07) desde la versión anterior de las frases.")
    if entrega.get("pasos_alterados"):
        avisos.append(f"{len(entrega['pasos_alterados'])} paso(s) del encargo con «origen alterado»: "
                      "las frases quedan marcadas para corrección del auditor.")
    contenido = _componer(origen, _derivar(entrega, origen["sha256"], historial), historial, avisos)
    nuevos = alcance.serializar(contenido)
    if previo is not None and estado_efectivo(raiz) == "firmado" and nuevos != p["json"].read_bytes():
        raise FrasesError("Las frases están firmadas y el encargo de origen cambió. No se actualizan "
                          "solas: revise y vuelva a firmar a partir de un cambio explícito.", 4)
    _escribir(raiz, contenido)
    return contenido


# --- Corregir, revisar, firmar (US2, FR-007, FR-008) --------------------------

def corregir(raiz, frase: str, valor: str, motivo: str, autor: str,
             fecha: Optional[str] = None) -> Dict[str, Any]:
    motivo = _texto_libre(motivo, "el motivo")
    autor = alcance.limpiar(_exigir(autor, "el autor"))
    if frase not in FRASES:
        raise FrasesError(f"frase no válida: {frase} (use {', '.join(FRASES)})")
    nuevo_valor = _texto_frase(valor)
    contenido = _cargar_vigente(raiz)
    if nuevo_valor == contenido["frases"][frase]["texto"]:
        raise FrasesError("el valor nuevo es igual al vigente: no hay nada que corregir")
    propuesto = json.loads(alcance.serializar(contenido))
    propuesto["frases"][frase]["texto"] = nuevo_valor
    problemas = _inconsistencias(propuesto)
    if problemas:
        raise FrasesError("la corrección rompe la consistencia entre registros: " + "; ".join(problemas))
    ev = {"tipo": "correccion", "autor": autor, "fecha": fecha or now_iso(), "frase": frase,
          "anterior": contenido["frases"][frase]["texto"], "nuevo": nuevo_valor, "motivo": motivo}
    return _guardar(raiz, contenido, ev)


def revisar(raiz, autor: str, motivo: str, fecha: Optional[str] = None) -> Dict[str, Any]:
    motivo = _texto_libre(motivo, "el motivo")
    autor = alcance.limpiar(_exigir(autor, "el autor"))
    contenido = _cargar_vigente(raiz)
    return _guardar(raiz, contenido, {"tipo": "revision", "autor": autor,
                                      "fecha": fecha or now_iso(), "motivo": motivo})


def firmar(raiz, firmante: str, motivo: str, fecha: Optional[str] = None) -> Dict[str, Any]:
    """Única vía a «firmado» (FR-008). Exige ambas frases completas y consistentes, y el encargo
    de origen sin cambios ni pasos con origen alterado."""
    firmante = alcance.limpiar(_exigir(firmante, "el nombre del firmante"))
    motivo = _texto_libre(motivo, "la justificación de la firma")
    contenido = _cargar_vigente(raiz)
    if contenido["estado_aprobacion"] != "revisado":
        raise FrasesError("solo se firman frases «revisadas»: registre una corrección o una revisión")
    problemas = _inconsistencias(contenido)
    alterados = _entrega_actual(raiz).get("pasos_alterados") or []
    if alterados:
        problemas.append(f"encargo con {len(alterados)} paso(s) de «origen alterado»")
    if problemas:
        raise FrasesError("no se puede firmar con inconsistencias: " + "; ".join(problemas))
    p = _rutas(raiz)
    firma = {"archivo": Path(ARCHIVO_JSON).name, "sha256": sha256_file(p["json"]), "firmante": firmante,
             "fecha": fecha or now_iso(), "motivo": motivo,
             "conteos_al_firmar": json.loads(json.dumps(contenido["conteos"])), "nota": NOTA_FIRMA}
    p["firma"].write_bytes(alcance.serializar(firma))
    escribir_vista(raiz)
    return firma


# --- Verificar y entregar (US4, FR-009, FR-013) -------------------------------

def verificar(raiz) -> Dict[str, Any]:
    p = _rutas(raiz)
    if not p["json"].exists():
        raise FrasesError(f"no existe {ARCHIVO_JSON}", 2)
    actual = sha256_file(p["json"])
    ilegible = False
    try:
        contenido = cargar(raiz)
    except ValueError:
        contenido = {"frases": {}, "origen": {}, "conteos": {}}
        ilegible = True
    entrega_ok, alterados = True, []
    if contenido.get("origen"):
        try:
            entrega = _entrega_actual(raiz)
            alterados = list(entrega.get("pasos_alterados") or [])
            entrega_ok = (sha256_file(p["encargo"]) == contenido["origen"]["sha256"]
                          and sha256_bytes(alcance.serializar(entrega)) == contenido["origen"]["entrega_sha256"])
        except (encargo.EncargoError, OSError, ValueError):
            entrega_ok = False
    inconsistencias = [] if ilegible else _inconsistencias(contenido)
    r: Dict[str, Any] = {"sha256_actual": actual, "sha256_firmado": None, "huella_ok": None,
                         "entrega_ok": entrega_ok, "inconsistencias": inconsistencias,
                         "pasos_origen_alterado": alterados,
                         "marcas": {f: ([MARCA_ALTERADO] if alterados else []) for f in FRASES}}
    if not p["firma"].exists():
        r["estado"] = "sin firma"
    else:
        firma = json.loads(p["firma"].read_bytes().decode("utf-8"))
        r["sha256_firmado"] = firma.get("sha256")
        r["huella_ok"] = firma.get("sha256") == actual
        if r["huella_ok"]:
            r.update(estado="firmado", firmante=firma.get("firmante"), fecha=firma.get("fecha"),
                     motivo=firma.get("motivo"))
        else:
            r["estado"] = "revisado (firma no aplica)"
    if ilegible:
        r.update(estado="revisado (json ilegible)", estado_informado="revisado (json ilegible)",
                 integro=False, codigo=3)
        return r
    partes = []
    if inconsistencias:
        partes.append("inconsistencia entre frases")
    if not entrega_ok:
        partes.append("origen cambiado")
    if alterados:
        partes.append(MARCA_ALTERADO)
    r["estado_informado"] = (f"{r['estado']} con " + " y con ".join(partes)) if partes else r["estado"]
    r["integro"] = not partes and not r["estado"].startswith("revisado")
    if r["estado"].startswith("revisado") or inconsistencias:
        r["codigo"] = 3
    elif partes:
        r["codigo"] = 4
    else:
        r["codigo"] = 0
    return r


def estado_efectivo(raiz) -> str:
    v = verificar(raiz)
    if v["estado"] == "firmado":
        return "firmado"
    if v["estado"].startswith("revisado"):
        return "revisado"
    return cargar(raiz)["estado_aprobacion"]


def entregar(raiz) -> Dict[str, Any]:
    """Lo que recibe S09: las dos frases con los conteos verificados (FR-013). Con una
    inconsistencia abierta no se entrega (US4 escenario 1): código 3."""
    contenido = cargar(raiz)
    v = verificar(raiz)
    if v["inconsistencias"]:
        raise FrasesError("las dos frases no dicen lo mismo; no se entregan a S09 hasta que el "
                          "auditor corrija: " + "; ".join(v["inconsistencias"]), 3)
    return {"producto": PRODUCTO, "firmado": v["estado"] == "firmado", "estado": v["estado_informado"],
            "origen": contenido["origen"], "gerencia": contenido["frases"]["gerencia"]["texto"],
            "tecnica": contenido["frases"]["tecnica"]["texto"], "conteos": contenido["conteos"],
            "inconsistencias": v["inconsistencias"], "integro": v["integro"], "marcas": v["marcas"],
            "pasos_origen_alterado": v["pasos_origen_alterado"]}


# --- Vista legible y fichas (FR-012, principio VIII) --------------------------

def _celda(t: Any) -> str:
    return str(t if t not in (None, "") else "—").replace("|", "\\|").replace("\n", " ")


def _resumen_vacios(contenido: Dict[str, Any]) -> List[str]:
    c = contenido["conteos"]
    L = ["| Frase | Vacíos | Por causa |", "|---|---|---|"]
    for nombre in FRASES:
        leidos = contar(contenido["frases"][nombre]["texto"], nombre, tuple(c.get("causas", {})))
        causas = "; ".join(f"{m}: {', '.join(map(str, n))}" for m, n in leidos["causas"].items()) or "—"
        L.append(f"| {nombre} | {', '.join(map(str, leidos['vacios'])) or '—'} | {_celda(causas)} |")
    causas = "; ".join(f"{m}: {n}" for m, n in c.get("causas", {}).items()) or "—"
    L.append(f"| registrado en el encargo | {c['vacios']} | {_celda(causas)} |")
    return L


def vista(raiz) -> str:
    contenido = cargar(raiz)
    v = verificar(raiz)
    estado = estado_efectivo(raiz)
    origen = contenido["origen"]
    c = contenido["conteos"]
    L = [f"# Las dos frases (S08) — {v['estado_informado'] if estado == 'firmado' else estado}", "",
         "> Producto de la herramienta C4A. La herramienta propone; el auditor corrige y firma.",
         f"> {NOTA_PARIDAD}", f"> {NOTA_VACIO}", "",
         f"- **Estado de aprobación**: {estado}",
         f"- **Huella SHA-256 de `{ARCHIVO_JSON}`**: `{v['sha256_actual']}`"]
    if v["estado"] == "firmado":
        L.append(f"- **Firma**: {v['firmante']}, {v['fecha']} (verificada contra los bytes guardados). "
                 f"Justificación: {v.get('motivo') or '—'}")
    elif v["sha256_firmado"]:
        L.append("- **Firma**: no aplica: la huella firmada no coincide con el archivo guardado")
    else:
        L.append("- **Firma**: sin firma")
    L += [f"- **Encargo de origen**: `{origen['archivo']}` · huella `{origen['sha256']}` · sin firma "
          "por diseño (S07)",
          f"- **Conteos verificados**: {c['riesgos']} riesgos · {c['vacios']} vacíos · "
          f"{c.get('dominios', 0)} dominios con vacíos · {c['controles']} controles · "
          f"{c['pendientes']} pendientes", "",
          "## Estado de firma de las entregas del encargo", "",
          "| Sprint | Estado | Firmado |", "|---|---|---|"]
    for s, x in sorted(origen.get("cadena", {}).items()):
        L.append(f"| {s} | {x.get('estado', '—')} | {'sí' if x.get('firmado') is True else 'no'} |")
    L += ["", "## Frase para la gerencia", "", contenido["frases"]["gerencia"]["texto"], "",
          "## Frase para quien corrige", "", contenido["frases"]["tecnica"]["texto"], "",
          "## Vacíos declarados por frase", ""] + _resumen_vacios(contenido)
    L += ["", f"## Inconsistencias ({len(v['inconsistencias'])})", ""]
    if v["inconsistencias"]:
        L += [f"- {x}" for x in v["inconsistencias"]]
    else:
        L.append("Ninguna: ambas frases dicen lo mismo.")
    L += ["", f"## Historial ({len(contenido['historial'])})", "",
          "| Fecha | Tipo | Autor | Frase | Motivo |", "|---|---|---|---|---|"]
    for e in contenido["historial"]:
        L.append(f"| {e['fecha']} | {e['tipo']} | {_celda(e['autor'])} | {_celda(e.get('frase'))} | "
                 f"{_celda(e.get('motivo'))} |")
    if contenido["avisos"]:
        L += ["", "## Avisos", ""] + [f"- {a}" for a in contenido["avisos"]]
    L += ["", NOTA_FIRMA]
    return "\n".join(L) + "\n"


def _ficha(nombre: str, f: Dict[str, Any], contenido: Dict[str, Any]) -> str:
    correcciones = "\n".join(f"- {x['fecha']} · {x['autor']} · {x['motivo']}"
                             for x in f["correcciones"]) or "Sin correcciones."
    titulo = "Frase para la gerencia" if nombre == "gerencia" else "Frase para quien corrige"
    return (f"# {titulo} (S08)\n\n> Producto de la herramienta C4A (S08 — Las dos frases). {NOTA_PARIDAD}\n\n"
            f"- **Estado de la frase**: {f.get('estado_aprobacion', 'borrador')}\n"
            f"- **Encargo de origen**: `{contenido['origen']['archivo']}` · huella "
            f"`{contenido['origen']['sha256']}`\n\n{f['texto']}\n\n"
            f"## Correcciones ({len(f['correcciones'])})\n\n{correcciones}\n")


def escribir_vista(raiz) -> Path:
    p = _rutas(raiz)
    p["md"].write_bytes(vista(raiz).encode("utf-8"))
    contenido = cargar(raiz)
    for nombre, rel in (("gerencia", FICHA_GERENCIA), ("tecnica", FICHA_TECNICA)):
        (p["raiz"] / rel).write_bytes(_ficha(nombre, contenido["frases"][nombre], contenido).encode("utf-8"))
    return p["md"]
