"""S05 — El perfil: el mismo activo leído con las seis funciones del NIST CSF 2.0.

La herramienta ABRE el perfil a partir de la entrega de S04 (`cita.entregar`), PROPONE la
asignación riesgo citado ↔ función a partir del dominio, el resultado técnico del hecho de
origen y el fundamento de la cita, y PROPONE una síntesis por función (borrador que el
auditor completa). El auditor CORRIGE síntesis, REASIGNA riesgos entre funciones (o les
AGREGA una función adicional, o los deja «no asignado»), REVISA y FIRMA (principio I). Un
perfil no dictamina: una función sin material queda «no consta» con su motivo, nunca
«sin hallazgos» ni «cumple» (FR-006). Nada de este módulo abre la compuerta ni escribe
fuera de `03_hallazgos/`.

Archivos que produce:
  - 03_hallazgos/perfil_s05.json        contenido canónico (lo que se firma)
  - 03_hallazgos/perfil_s05.firma.json  firma: firmante, fecha, justificación y huella
  - 03_hallazgos/perfil_s05.md          vista legible para un tercero
  - 03_hallazgos/perfil-<funcion>.md    una ficha legible por función (FR-012)

Reglas de diseño (misma forma que S03 y S04): el historial es la fuente, nada se borra
(FR-007), el resultado es determinista (FR-010) y firmar exige que el auditor haya
completado las seis síntesis (FR-008). La granularidad es la función, la de la fila S05.
Contrato: `specs/005-perfil-nist/contracts/`.
"""
from __future__ import annotations

import json
import re
import unicodedata
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from . import alcance
from . import cita
from . import enunciado
from . import registro
from .util import now_iso, sha256_bytes, sha256_file, short_id

PRODUCTO = "S05 — El perfil"
VERSION_ESQUEMA = "1"

FUNCIONES = ("Gobernar", "Identificar", "Proteger", "Detectar", "Responder", "Recuperar")
# Funciones cuya lectura requiere políticas, personas o procesos: una prueba de red no las
# acredita (constitución, «Marcos, estados y evidencia»; research D5).
FUNCIONES_DOCUMENTALES = ("Gobernar", "Responder", "Recuperar")
# Prefijos y nombres del núcleo de NIST CSF 2.0 → función en castellano (constitución, IV).
_NIST_FUNCION = {"GV": "Gobernar", "ID": "Identificar", "PR": "Proteger", "DE": "Detectar",
                 "RS": "Responder", "RC": "Recuperar", "GOVERN": "Gobernar", "IDENTIFY": "Identificar",
                 "PROTECT": "Proteger", "DETECT": "Detectar", "RESPOND": "Responder", "RECOVER": "Recuperar"}

APROBACION = ("borrador", "revisado")  # «firmado» se deriva de una firma válida
CAMPOS_CORREGIBLES = ("sintesis",)
EVENTOS = ("propuesta", "correccion", "reasignacion", "funcion_adicional", "revision", "firma_anulada")
POR_HERRAMIENTA = "herramienta"
POR_AUDITOR = "auditor"
NO_ASIGNADO = "no asignado"

MARCA_ALTERADA = "evidencia alterada"
MARCA_RIESGO_NO_VIGENTE = "riesgo no vigente"
MARCAS = (MARCA_ALTERADA, MARCA_RIESGO_NO_VIGENTE)  # calculadas en verificar; no se persisten

CLAVES_CANONICAS = ("producto", "version_esquema", "origen", "secciones", "sin_asignar", "vacios_comunes",
                    "citas_excluidas", "estado_aprobacion", "historial", "avisos")

NOTA_FIRMA = "Firmar el perfil no abre la compuerta de autorización ni dictamina cumplimiento."
NOTA_VACIO = ("«No consta» en una función quiere decir que no hay material registrado para "
              "ella: no es una evaluación del control ni una ausencia de hallazgos.")
NOTA_DOCUMENTAL = "función que requiere políticas, personas o procesos: una prueba de red no la acredita"
MOTIVO_SIN_MATERIAL = "sin riesgos citados ni vacíos con esta función en la entrega de S04"
FUNDAMENTO_SIN_FUNCION = ("Ningún término del dominio, la condición ni el fundamento de la cita coincide con "
                          "una función: lo decide el auditor.")

ARCHIVO_JSON = "03_hallazgos/perfil_s05.json"
ARCHIVO_MD = "03_hallazgos/perfil_s05.md"
ARCHIVO_FIRMA = "03_hallazgos/perfil_s05.firma.json"
PREFIJO_FICHA = "03_hallazgos/perfil-"
RESPONSABLE_HERRAMIENTA = "C4A (propuesta de la herramienta)"

# Propuesta de asignación riesgo ↔ función: términos de contenido por función (castellano,
# normalizados sin tildes). Sin palabras de plantilla («riesgo», «cumplimiento», «auditoria»)
# que aparecen en todo fundamento de S04 y sesgarían la propuesta (research D2).
_TERMINOS_FUNCION = {
    "Gobernar": ("politica", "politicas", "gobierno", "gobernanza", "roles", "responsabilidad",
                 "responsabilidades", "proveedor", "proveedores", "supervision", "organizacional",
                 "organizacionales", "estrategia", "terceros"),
    "Identificar": ("inventario", "activos", "superficie", "exposicion", "vulnerabilidad",
                    "vulnerabilidades", "evaluacion", "servicios", "expuestos"),
    "Proteger": ("cifrado", "criptografia", "acceso", "accesos", "autenticacion", "configuracion",
                 "segmentacion", "parche", "parches", "tls", "ssh", "proteccion", "privilegiado",
                 "codigo", "desarrollo", "entornos", "transito", "datos", "credenciales", "cuentas",
                 "capacitacion", "concienciacion"),
    "Detectar": ("monitoreo", "registro", "registros", "logs", "deteccion", "anomalia", "alerta",
                 "alertas", "eventos", "seguimiento"),
    "Responder": ("incidente", "incidentes", "respuesta", "reporte", "manejo", "contencion", "mitigacion"),
    "Recuperar": ("recuperacion", "copia", "copias", "respaldo", "respaldos", "restauracion",
                  "continuidad", "contingencia", "contingencias"),
}


class PerfilError(Exception):
    """Operación rechazada. `codigo` sigue `contracts/cli-perfil.md`."""

    def __init__(self, mensaje: str, codigo: int = 1):
        super().__init__(mensaje)
        self.codigo = codigo


def _slug(texto: str, largo: int = 24) -> str:
    t = unicodedata.normalize("NFKD", texto.lower())
    t = "".join(c for c in t if not unicodedata.combining(c))
    t = re.sub(r"[^a-z0-9]+", "-", t).strip("-")
    return t[:largo].strip("-")


# --- Rutas, lectura y escritura (FR-011) ------------------------------------

def _rutas(raiz) -> Dict[str, Path]:
    r = Path(raiz)
    return {"raiz": r, "json": r / ARCHIVO_JSON, "md": r / ARCHIVO_MD, "firma": r / ARCHIVO_FIRMA,
            "cita": r / cita.ARCHIVO_JSON}


def ruta_ficha(funcion: str) -> str:
    return f"{PREFIJO_FICHA}{_slug(funcion)}.md"


def cargar(raiz) -> Dict[str, Any]:
    ruta = _rutas(raiz)["json"]
    if not ruta.exists():
        raise PerfilError(f"no existe {ARCHIVO_JSON}: ejecute primero «perfil abrir»", 2)
    return json.loads(ruta.read_bytes().decode("utf-8"))


def _validar_forma(contenido: Dict[str, Any]) -> None:
    if sorted(contenido.keys()) != sorted(CLAVES_CANONICAS):
        faltan = sorted(set(CLAVES_CANONICAS) - set(contenido))
        sobran = sorted(set(contenido) - set(CLAVES_CANONICAS))
        raise PerfilError(f"contenido no canónico (faltan {faltan or 'ninguna'}, sobran {sobran or 'ninguna'})")


def _exigir(valor: Optional[str], nombre: str) -> str:
    v = (valor or "").strip()
    if not v:
        raise PerfilError(f"falta {nombre}: es obligatorio")
    return v


def _texto_libre(valor: Optional[str], nombre: str, obligatorio: bool = True) -> str:
    v = _exigir(valor, nombre) if obligatorio else (valor or "").strip()
    for clase, patron in registro._PROHIBIDOS:
        if patron.search(v):
            raise PerfilError(f"{nombre} contiene {clase}: el perfil no lo admite (FR-016)")
    return alcance.limpiar(v)


# --- Contexto de origen (FR-001, FR-002, FR-014, FR-015) --------------------

def _entrega_actual(raiz) -> Dict[str, Any]:
    return cita.entregar(raiz)


def _contexto(raiz) -> Tuple[Dict[str, Any], Dict[str, Any]]:
    """Exige la entrega de S04. Devuelve (bloque `origen` del producto, entrega de S04)."""
    p = _rutas(raiz)
    if not p["cita"].exists():
        raise PerfilError(f"no existe {cita.ARCHIVO_JSON}: falta el producto anterior de S04; "
                          "ejecute primero «cita abrir»", 2)
    entrega = _entrega_actual(raiz)
    return ({"archivo": cita.ARCHIVO_JSON,
             "sha256": sha256_file(p["cita"]),
             "entrega_sha256": sha256_bytes(alcance.serializar(entrega)),
             "firmado": bool(entrega["firmado"]),
             "estado": entrega["estado"]}, entrega)


def _origen_cambio(raiz, contenido: Dict[str, Any]) -> bool:
    p = _rutas(raiz)
    ctx = contenido["origen"]
    if not p["cita"].exists():
        return True
    if sha256_file(p["cita"]) != ctx["sha256"]:
        return True
    return sha256_bytes(alcance.serializar(_entrega_actual(raiz))) != ctx["entrega_sha256"]


def _cargar_vigente(raiz) -> Dict[str, Any]:
    contenido = cargar(raiz)
    if _origen_cambio(raiz, contenido):
        raise PerfilError("la cita de origen (S04) cambió desde que se abrió el perfil: "
                          "ejecute «perfil abrir» y revise antes de cambiar nada", 4)
    return contenido


def _riesgos_s03(raiz) -> Dict[str, Dict[str, Any]]:
    """Dominio y hecho de origen de cada riesgo (entrega de S03), para proponer la función y para
    que S06 ancle en el inventario. Sin entrega legible, el perfil sigue solo con la cita."""
    try:
        entrega = enunciado.entregar(raiz)
    except (enunciado.EnunciadoError, registro.RegistroError, ValueError, KeyError, OSError):
        return {}
    out: Dict[str, Dict[str, Any]] = {}
    for e in entrega.get("enunciados", []):
        h = e.get("hecho") or {}
        out[e["id"]] = {"dominio": e.get("dominio"),
                        "hecho": {"id": h.get("id"), "resultado": h.get("resultado")}}
    return out


def _citas_excluidas(raiz, entrega: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Citas de S04 que no entran al perfil, con su marca (US1 escenario 4)."""
    try:
        todas = cita.cargar(raiz)["citas"]
        v = cita.verificar(raiz)
    except (cita.CitaError, ValueError, KeyError):
        return []
    vigentes = {c["id"] for c in entrega["citas"]}
    alteradas = set(v.get("evidencias_alteradas") or [])
    no_vigentes = set(v.get("riesgos_no_vigentes") or [])
    out = []
    for c in sorted(todas, key=lambda x: x["id"]):
        if c["id"] in vigentes:
            continue
        marcas = ([cita.MARCA_DESCARTADO] if cita.MARCA_DESCARTADO in c.get("marcas", []) else []) \
            + ([cita.MARCA_ALTERADA] if c["id"] in alteradas else []) \
            + ([cita.MARCA_RIESGO_NO_VIGENTE] if c["id"] in no_vigentes else [])
        out.append({"cita": c["id"], "riesgo": c["riesgo"]["id"], "marcas": marcas or ["fuera de la entrega"]})
    return out


# --- Propuesta (FR-005) ------------------------------------------------------

def _terminos_funcion(texto: str) -> set:
    return {t for t in alcance._norm(texto).split() if len(t) >= 3}


def _por_terminos(texto: str) -> Tuple[Optional[str], List[str]]:
    """Función con más términos coincidentes; empate → orden de FUNCIONES."""
    terminos = _terminos_funcion(texto)
    mejor, comunes = None, []
    for funcion in FUNCIONES:
        c = sorted(terminos & set(_TERMINOS_FUNCION[funcion]))
        if len(c) > len(comunes):
            mejor, comunes = funcion, c
    return mejor, comunes


def _funcion_nist(control: Optional[str]) -> Optional[str]:
    if not control:
        return None
    c = str(control).strip().upper()
    return _NIST_FUNCION.get(c) or _NIST_FUNCION.get(c.split(".")[0].split("-")[0][:2])


def _proponer_funciones(c: Dict[str, Any], s03: Dict[str, Any]) -> Tuple[List[str], str]:
    """(funciones propuestas, fundamento). Primero la correspondencia NIST CSF 2.0 de la cita (y sus
    adicionales); si no hay, términos del dominio, la condición y el fundamento de la cita."""
    nist = []
    for marco, control in [(c.get("marco"), c.get("control"))] + \
            [(x.get("marco"), x.get("control")) for x in c.get("correspondencias_adicionales") or []]:
        f = _funcion_nist(control) if marco == cita.MARCO_NIST else None
        if f and f not in nist:
            nist.append(f)
    hecho = (s03 or {}).get("hecho") or {}
    resultado = f" Resultado técnico del hecho de origen: {hecho['resultado']}." if hecho.get("resultado") else ""
    if nist:
        nist = [f for f in FUNCIONES if f in nist]
        return nist, (f"Sugerencia explicada: la cita corresponde a NIST CSF 2.0 en "
                      f"{', '.join(nist)}.{resultado} No es un dictamen.")
    dominio = ((s03 or {}).get("dominio") or {}).get("valor") or ""
    citados = " ".join(re.findall(r"«([^»]*)»", c.get("fundamento") or ""))
    funcion, comunes = _por_terminos(" ".join([dominio, c["riesgo"].get("condicion", ""), citados]))
    if funcion is None:
        return [], FUNDAMENTO_SIN_FUNCION + resultado
    return [funcion], (f"Sugerencia explicada: los términos «{', '.join(comunes)}» del dominio, la "
                       f"condición o el fundamento de la cita apuntan a {funcion}.{resultado} No es un dictamen.")


def _funcion_vacio(v: Dict[str, Any]) -> Optional[str]:
    return _por_terminos(" ".join([(v.get("dominio") or {}).get("valor") or "", v.get("motivo") or ""]))[0]


def _sintesis_herramienta(funcion: str, riesgos: List[Dict], vacios: List[Dict]) -> str:
    if riesgos or vacios:
        return (f"Borrador: la función {funcion} recoge {len(riesgos)} riesgo(s) citado(s) y "
                f"{len(vacios)} vacío(s) con motivo. Lo completa el auditor con su lectura.")
    return ""


def _no_consta(funcion: str, riesgos: List[Dict], vacios: List[Dict]) -> Optional[str]:
    if riesgos:
        return None
    motivos = sorted({v.get("motivo") or "sin motivo registrado" for v in vacios})
    texto = "; ".join(motivos) if motivos else MOTIVO_SIN_MATERIAL
    if funcion in FUNCIONES_DOCUMENTALES:
        texto += f"; {NOTA_DOCUMENTAL}"
    return texto


def _falta(funcion: str, sintesis_por: str, riesgos: List[Dict], vacios: List[Dict],
           evidencias: List[Dict], no_consta: Optional[str]) -> List[str]:
    out: List[str] = []
    if sintesis_por != POR_AUDITOR:
        out.append("síntesis del auditor")
    if no_consta:
        out.append(f"no consta: {no_consta}")
    for x in riesgos:
        if not x.get("marco"):
            out.append(f"completar el marco de la cita {x['cita']}")
        if x["identificador"]["estado"] != cita.CONFIRMADO:
            out.append(f"confirmar el identificador de la cita {x['cita']}")
    for v in vacios:
        out.append(f"vacío {v['id']}: {v.get('motivo') or 'sin motivo registrado'}")
    for e in evidencias:
        if not e.get("copia"):
            out.append(f"verificar el original de la evidencia {e['id']} (referencia sin copia)")
    return out


def _derivar(entrega: Dict[str, Any], historial: List[Dict[str, Any]],
             s03: Dict[str, Dict[str, Any]]) -> Tuple[List[Dict], List[Dict], List[Dict]]:
    """Secciones, riesgos sin asignar y vacíos comunes, con el historial reaplicado en orden."""
    citas = {c["id"]: c for c in entrega["citas"]}
    asignadas: Dict[str, List[str]] = {}
    asignacion: Dict[str, Dict[str, str]] = {}
    for cid, c in sorted(citas.items()):
        funciones, fundamento = _proponer_funciones(c, s03.get(c["riesgo"]["id"]))
        asignadas[cid] = funciones
        asignacion[cid] = {"por": POR_HERRAMIENTA, "fundamento": fundamento}
    tocadas: Dict[str, List[Dict[str, Any]]] = {f: [] for f in FUNCIONES}
    sintesis_auditor: Dict[str, str] = {}
    for ev in historial:
        if ev["tipo"] == "correccion" and ev.get("seccion") in tocadas:
            sintesis_auditor[ev["seccion"]] = ev["nuevo"]
            tocadas[ev["seccion"]].append({"autor": ev["autor"], "fecha": ev["fecha"], "campo": ev["campo"],
                                           "cita": None, "anterior": ev["anterior"], "nuevo": ev["nuevo"],
                                           "motivo": ev["motivo"]})
            continue
        if ev["tipo"] not in ("reasignacion", "funcion_adicional") or ev.get("cita") not in citas:
            continue
        antes = list(asignadas[ev["cita"]])
        if ev["tipo"] == "reasignacion":
            asignadas[ev["cita"]] = [ev["funcion"]] if ev.get("funcion") else []
        elif ev["funcion"] not in asignadas[ev["cita"]]:
            asignadas[ev["cita"]] = [f for f in FUNCIONES if f in antes + [ev["funcion"]]]
        asignacion[ev["cita"]] = {"por": POR_AUDITOR, "fundamento": ev["motivo"]}
        corr = {"autor": ev["autor"], "fecha": ev["fecha"], "campo": "asignacion", "cita": ev["cita"],
                "anterior": ", ".join(antes) or NO_ASIGNADO,
                "nuevo": ", ".join(asignadas[ev["cita"]]) or NO_ASIGNADO, "motivo": ev["motivo"]}
        for f in set(antes) | set(asignadas[ev["cita"]]):
            tocadas[f].append(corr)
    vacios_por_funcion: Dict[str, List[Dict]] = {f: [] for f in FUNCIONES}
    comunes: List[Dict] = []
    for v in entrega.get("vacios", []):
        f = _funcion_vacio(v)
        (vacios_por_funcion[f] if f else comunes).append(v)
    secciones: List[Dict[str, Any]] = []
    for funcion in FUNCIONES:
        riesgos_src = [citas[cid] for cid in sorted(citas) if funcion in asignadas[cid]]
        vacios = sorted(vacios_por_funcion[funcion], key=lambda v: v["id"])
        evidencias = sorted({e["id"]: e for x in riesgos_src for e in x.get("evidencias", [])}.values(),
                            key=lambda e: e["id"])
        riesgos = []
        for x in riesgos_src:
            info = s03.get(x["riesgo"]["id"]) or {}
            riesgos.append({"cita": x["id"], "riesgo": x["riesgo"], "marco": x["marco"],
                            "control": x["control"], "identificador": x["identificador"],
                            "dominio": info.get("dominio"), "hecho": info.get("hecho"),
                            "evidencias": sorted(e["id"] for e in x.get("evidencias", [])),
                            "asignacion": asignacion[x["id"]]})
        seccion = {
            "id": short_id("P", funcion),
            "funcion": funcion,
            "sintesis": _sintesis_herramienta(funcion, riesgos, vacios),
            "sintesis_por": POR_HERRAMIENTA,
            "riesgos": riesgos,
            "vacios": vacios,
            "no_consta": _no_consta(funcion, riesgos, vacios),
            "falta": [],
            "evidencias": evidencias,
            "estado_aprobacion": "borrador",
            "marcas": [],
            "correcciones": [],
        }
        if funcion in sintesis_auditor:
            seccion["sintesis"] = sintesis_auditor[funcion]
            seccion["sintesis_por"] = POR_AUDITOR
        seccion["correcciones"] = tocadas[funcion]
        if seccion["correcciones"]:
            seccion["estado_aprobacion"] = "revisado"
        seccion["falta"] = _falta(funcion, seccion["sintesis_por"], riesgos, vacios, evidencias,
                                  seccion["no_consta"])
        secciones.append(seccion)
    sin_asignar = []
    for cid in sorted(citas):
        if asignadas[cid]:
            continue
        x = dict(citas[cid])
        info = s03.get(x["riesgo"]["id"]) or {}
        x.update(asignacion=asignacion[cid], dominio=info.get("dominio"), hecho=info.get("hecho"))
        sin_asignar.append(x)
    return secciones, sin_asignar, sorted(comunes, key=lambda v: v["id"])


def _estado(historial: List[Dict[str, Any]]) -> str:
    estado = "borrador"
    for ev in historial:
        if ev["tipo"] in ("correccion", "reasignacion", "funcion_adicional", "revision"):
            estado = "revisado"
    return estado


def _componer(origen, secciones, sin_asignar, vacios_comunes, excluidas, historial, avisos) -> Dict[str, Any]:
    return {"producto": PRODUCTO, "version_esquema": VERSION_ESQUEMA, "origen": origen,
            "secciones": secciones, "sin_asignar": sin_asignar, "vacios_comunes": vacios_comunes,
            "citas_excluidas": excluidas, "estado_aprobacion": _estado(historial),
            "historial": historial, "avisos": avisos}


# --- Abrir (US1, FR-001 a FR-003, FR-014) -----------------------------------

def _anular_firma(raiz, historial: List[Dict[str, Any]], autor: str, fecha: str) -> None:
    ruta = _rutas(raiz)["firma"]
    if ruta.exists():
        ruta.unlink()
        historial.append({"tipo": "firma_anulada", "autor": autor, "fecha": fecha,
                          "motivo": "Cambio posterior a la firma: se exige una nueva firma."})


def _escribir(raiz, contenido: Dict[str, Any]) -> None:
    _validar_forma(contenido)
    p = _rutas(raiz)
    p["json"].parent.mkdir(parents=True, exist_ok=True)
    p["json"].write_bytes(alcance.serializar(contenido))
    escribir_vista(raiz)


def _avisos(origen: Dict[str, Any], excluidas: List[Dict[str, Any]], s03: Dict[str, Any],
            entrega: Dict[str, Any]) -> List[str]:
    avisos: List[str] = []
    if not origen["firmado"]:
        avisos.append("El perfil se basa en una cita no firmada.")
    for x in excluidas:
        avisos.append(f"La cita {x['cita']} no entra al perfil (S04: {', '.join(x['marcas'])}).")
    if entrega["citas"] and not s03:
        avisos.append("La entrega de S03 no se pudo leer: la propuesta de función usa solo la cita y los "
                      "riesgos quedan sin hecho de origen para S06.")
    return avisos


def _construir(raiz, historial: List[Dict[str, Any]], avisos_previos: List[str]) -> Dict[str, Any]:
    origen, entrega = _contexto(raiz)
    s03 = _riesgos_s03(raiz)
    excluidas = _citas_excluidas(raiz, entrega)
    secciones, sin_asignar, comunes = _derivar(entrega, historial, s03)
    avisos = avisos_previos + _avisos(origen, excluidas, s03, entrega)
    return _componer(origen, secciones, sin_asignar, comunes, excluidas, historial, avisos)


def _guardar(raiz, contenido: Dict[str, Any], evento: Dict[str, Any]) -> Dict[str, Any]:
    historial = contenido["historial"] + [evento]
    _anular_firma(raiz, historial, evento["autor"], evento["fecha"])
    nuevo = _construir(raiz, historial, [])
    _escribir(raiz, nuevo)
    return nuevo


def abrir(raiz, fecha: Optional[str] = None) -> Dict[str, Any]:
    p = _rutas(raiz)
    _contexto(raiz)  # FR-001: sin entrega de S04, código 2 antes de leer o escribir nada
    previo = cargar(raiz) if p["json"].exists() else None
    avisos: List[str] = []
    if previo is None:
        historial: List[Dict[str, Any]] = [{
            "tipo": "propuesta", "autor": RESPONSABLE_HERRAMIENTA, "fecha": fecha or now_iso(),
            "motivo": "Propuesta de perfil a partir de la entrega vigente de S04."}]
    else:
        historial = previo["historial"]
        if _origen_cambio(raiz, previo):
            avisos.append("Cambió la cita de origen (S04) desde la versión anterior del perfil.")
    contenido = _construir(raiz, historial, avisos)
    nuevos = alcance.serializar(contenido)
    if previo is not None and estado_efectivo(raiz) == "firmado" and nuevos != p["json"].read_bytes():
        raise PerfilError("El perfil está firmado y la cita de origen cambió. No se actualiza solo: "
                          "revise y vuelva a firmar a partir de un cambio explícito.", 4)
    _escribir(raiz, contenido)
    return contenido


# --- Corregir, reasignar, revisar, firmar (US2, FR-005, FR-007, FR-008) -----

def _seccion(contenido: Dict[str, Any], funcion: str) -> Dict[str, Any]:
    if funcion not in FUNCIONES:
        raise PerfilError(f"función no válida: {funcion} (use {', '.join(FUNCIONES)})")
    return next(s for s in contenido["secciones"] if s["funcion"] == funcion)


def corregir(raiz, funcion: str, campo: str, valor: str, motivo: str, autor: str,
             fecha: Optional[str] = None) -> Dict[str, Any]:
    motivo = _texto_libre(motivo, "el motivo")
    autor = alcance.limpiar(_exigir(autor, "el autor"))
    if campo not in CAMPOS_CORREGIBLES:
        raise PerfilError(f"campo no corregible: {campo} (use {', '.join(CAMPOS_CORREGIBLES)})")
    nuevo_valor = _texto_libre(valor, "el valor nuevo")
    contenido = _cargar_vigente(raiz)
    s = _seccion(contenido, funcion)
    ev = {"tipo": "correccion", "autor": autor, "fecha": fecha or now_iso(), "seccion": funcion,
          "campo": campo, "anterior": s[campo], "nuevo": nuevo_valor, "motivo": motivo}
    return _seccion(_guardar(raiz, contenido, ev), funcion)


def _funciones_de(contenido: Dict[str, Any], cita_id: str) -> List[str]:
    return [s["funcion"] for s in contenido["secciones"] if any(x["cita"] == cita_id for x in s["riesgos"])]


def _asignar(raiz, tipo: str, cita_id: str, funcion: Optional[str], motivo: str, autor: str,
             fecha: Optional[str]) -> Dict[str, Any]:
    motivo = _texto_libre(motivo, "el motivo")
    autor = alcance.limpiar(_exigir(autor, "el autor"))
    if funcion is not None and funcion not in FUNCIONES:
        raise PerfilError(f"función no válida: {funcion} (use {', '.join(FUNCIONES)} o ninguna)")
    if tipo == "funcion_adicional" and funcion is None:
        raise PerfilError("falta la función adicional: es obligatoria")
    contenido = _cargar_vigente(raiz)
    if not any(x["id"] == cita_id for x in _entrega_actual(raiz)["citas"]):
        raise PerfilError(f"la cita {cita_id} no está en la entrega vigente de S04")
    antes = _funciones_de(contenido, cita_id)
    nuevo = [funcion] if funcion else []
    if tipo == "funcion_adicional":
        if funcion in antes:
            raise PerfilError(f"la cita {cita_id} ya informa la función {funcion}")
        nuevo = [f for f in FUNCIONES if f in antes + [funcion]]
    ev = {"tipo": tipo, "autor": autor, "fecha": fecha or now_iso(), "cita": cita_id, "funcion": funcion,
          "anterior": ", ".join(antes) or NO_ASIGNADO, "nuevo": ", ".join(nuevo) or NO_ASIGNADO,
          "motivo": motivo}
    return _guardar(raiz, contenido, ev)


def reasignar(raiz, cita_id: str, funcion: Optional[str], motivo: str, autor: str,
              fecha: Optional[str] = None) -> Dict[str, Any]:
    """Mueve el riesgo citado a `funcion` (sola) o lo deja «no asignado» (`funcion=None`)."""
    return _asignar(raiz, "reasignacion", cita_id, funcion, motivo, autor, fecha)


def agregar_funcion(raiz, cita_id: str, funcion: str, motivo: str, autor: str,
                    fecha: Optional[str] = None) -> Dict[str, Any]:
    """Asigna una función adicional al riesgo citado: un riesgo puede informar varias (FR-005)."""
    return _asignar(raiz, "funcion_adicional", cita_id, funcion, motivo, autor, fecha)


def revisar(raiz, autor: str, motivo: str, fecha: Optional[str] = None) -> Dict[str, Any]:
    motivo = _texto_libre(motivo, "el motivo")
    autor = alcance.limpiar(_exigir(autor, "el autor"))
    contenido = _cargar_vigente(raiz)
    return _guardar(raiz, contenido, {"tipo": "revision", "autor": autor,
                                      "fecha": fecha or now_iso(), "motivo": motivo})


def firmar(raiz, firmante: str, motivo: str, fecha: Optional[str] = None) -> Dict[str, Any]:
    """Única vía a «firmado» (FR-008). Exige las seis síntesis completadas por el auditor."""
    firmante = alcance.limpiar(_exigir(firmante, "el nombre del firmante"))
    motivo = _texto_libre(motivo, "la justificación de la firma")
    contenido = _cargar_vigente(raiz)
    if contenido["estado_aprobacion"] != "revisado":
        raise PerfilError("solo se firma un perfil «revisado»: registre una corrección o una revisión")
    faltan = [s["funcion"] for s in contenido["secciones"]
              if s.get("sintesis_por") != POR_AUDITOR or not s["sintesis"].strip()]
    if faltan:
        raise PerfilError("no se puede firmar: falta la síntesis del auditor en " + ", ".join(faltan))
    p = _rutas(raiz)
    firma = {"archivo": Path(ARCHIVO_JSON).name, "sha256": sha256_file(p["json"]), "firmante": firmante,
             "fecha": fecha or now_iso(), "motivo": motivo,
             "secciones_al_firmar": len(contenido["secciones"]),
             "con_material_al_firmar": sum(1 for s in contenido["secciones"] if s["riesgos"]),
             "no_consta_al_firmar": sum(1 for s in contenido["secciones"] if s["no_consta"]),
             "sin_asignar_al_firmar": len(contenido["sin_asignar"]),
             "nota": NOTA_FIRMA}
    p["firma"].write_bytes(alcance.serializar(firma))
    escribir_vista(raiz)
    return firma


# --- Verificar y entregar (US4, FR-009, FR-013) ------------------------------

def _alteradas(raiz, contenido: Dict[str, Any]) -> Tuple[List[str], List[str]]:
    """(citas con evidencia alterada, evidencias alteradas), con la regla de S02."""
    entradas = []
    for s in contenido["secciones"]:
        por_id = {e["id"]: e for e in s["evidencias"]}
        for x in s["riesgos"]:
            entradas.append({"id": x["cita"], "evidencias": [por_id[i] for i in x["evidencias"] if i in por_id]})
    for x in contenido.get("sin_asignar", []):
        entradas.append({"id": x["id"], "evidencias": x.get("evidencias", [])})
    citas, evidencias = registro._evidencias_alteradas(raiz, {"entradas": entradas})
    return sorted(set(citas)), evidencias


def verificar(raiz) -> Dict[str, Any]:
    """Recalcula la huella del producto contra la firma, la de la entrega de S04 contra la registrada
    y la de cada evidencia citada. `codigo`: 0 íntegro · 3 huella o evidencia · 4 origen cambiado."""
    p = _rutas(raiz)
    if not p["json"].exists():
        raise PerfilError(f"no existe {ARCHIVO_JSON}", 2)
    actual = sha256_file(p["json"])
    r: Dict[str, Any] = {"sha256_actual": actual, "sha256_firmado": None, "huella_ok": None,
                         "entrega_ok": False, "secciones_alteradas": [], "evidencias_alteradas": [],
                         "riesgos_alterados": [], "riesgos_no_vigentes": [], "secciones_no_vigentes": [],
                         "marcas_por_seccion": {}}
    try:
        contenido = cargar(raiz)
        _validar_forma(contenido)
    except (ValueError, PerfilError):
        r.update(estado="revisado (json ilegible)", estado_informado="revisado (json ilegible)",
                 integro=False, codigo=3)
        return r
    alteradas, evidencias = _alteradas(raiz, contenido)
    r["riesgos_alterados"], r["evidencias_alteradas"] = alteradas, evidencias
    try:
        origen, entrega = _contexto(raiz)
        r["entrega_ok"] = (origen["sha256"] == contenido["origen"].get("sha256")
                           and origen["entrega_sha256"] == contenido["origen"].get("entrega_sha256"))
        vigentes = {x["id"] for x in entrega["citas"]}
    except (PerfilError, cita.CitaError, ValueError, KeyError):
        vigentes = set()
    citados = [x["cita"] for s in contenido["secciones"] for x in s["riesgos"]] + \
              [x["id"] for x in contenido["sin_asignar"]]
    r["riesgos_no_vigentes"] = sorted({c for c in citados if c not in vigentes})
    for s in contenido["secciones"]:
        ids = {x["cita"] for x in s["riesgos"]}
        marcas = []
        if ids & set(alteradas):
            marcas.append(MARCA_ALTERADA)
            r["secciones_alteradas"].append(s["funcion"])
        if ids & set(r["riesgos_no_vigentes"]):
            marcas.append(MARCA_RIESGO_NO_VIGENTE)
            r["secciones_no_vigentes"].append(s["funcion"])
        r["marcas_por_seccion"][s["funcion"]] = marcas
    if not p["firma"].exists():
        r["estado"] = "sin firma"
    else:
        try:
            firma = json.loads(p["firma"].read_bytes().decode("utf-8"))
        except ValueError:
            firma = {}
        r["sha256_firmado"] = firma.get("sha256")
        r["huella_ok"] = firma.get("sha256") == actual
        if r["huella_ok"]:
            r.update(estado="firmado", firmante=firma.get("firmante"), fecha=firma.get("fecha"),
                     motivo=firma.get("motivo"))
        else:
            r["estado"] = "revisado (la firma no corresponde a los bytes guardados)"
    partes = []
    if alteradas:
        partes.append(MARCA_ALTERADA)
    if r["riesgos_no_vigentes"]:
        partes.append(MARCA_RIESGO_NO_VIGENTE)
    if not r["entrega_ok"]:
        partes.append("cita de origen cambiada")
    if r["estado"] == "firmado" and partes:
        r["estado_informado"] = "firmado con " + " y con ".join(partes)
    else:
        r["estado_informado"] = r["estado"]
    r["integro"] = not partes and not r["estado"].startswith("revisado")
    if alteradas or r["huella_ok"] is False:
        r["codigo"] = 3
    elif partes:
        r["codigo"] = 4
    else:
        r["codigo"] = 0
    return r


def estado_efectivo(raiz) -> str:
    """`borrador`, `revisado` o `firmado` (este último solo con una firma válida)."""
    v = verificar(raiz)
    if v["estado"] == "firmado":
        return "firmado"
    if v["estado"].startswith("revisado"):
        return "revisado"
    return cargar(raiz)["estado_aprobacion"]


def entregar(raiz) -> Dict[str, Any]:
    """Lo que recibe S06 (FR-013): las seis secciones con sus riesgos citados vigentes —no descartados,
    con riesgo en la entrega de S04 y sin evidencia alterada—, sus vacíos y si está firmado."""
    contenido = cargar(raiz)
    v = verificar(raiz)
    fuera = set(v["riesgos_no_vigentes"]) | set(v["riesgos_alterados"])
    secciones = []
    for s in contenido["secciones"]:
        riesgos = [x for x in s["riesgos"] if x["cita"] not in fuera]
        usadas = {i for x in riesgos for i in x["evidencias"]}
        secciones.append({"id": s["id"], "funcion": s["funcion"], "sintesis": s["sintesis"],
                          "sintesis_por": s["sintesis_por"], "riesgos": riesgos, "vacios": s["vacios"],
                          "no_consta": s["no_consta"], "falta": s["falta"],
                          "evidencias": [e for e in s["evidencias"] if e["id"] in usadas],
                          "estado_aprobacion": s["estado_aprobacion"],
                          "marcas": v["marcas_por_seccion"].get(s["funcion"], [])})
    sin_asignar = [x for x in contenido["sin_asignar"] if x["id"] not in fuera]
    return {"producto": PRODUCTO, "firmado": v["estado"] == "firmado", "estado": v["estado_informado"],
            "origen": contenido["origen"], "secciones": secciones, "sin_asignar": sin_asignar,
            "vacios_comunes": contenido["vacios_comunes"],
            "contados": {"con_material": sum(1 for s in secciones if s["riesgos"]),
                         "no_consta": sum(1 for s in secciones if not s["riesgos"]),
                         "sin_asignar": len(sin_asignar),
                         "vacios": sum(len(s["vacios"]) for s in secciones) + len(contenido["vacios_comunes"])}}


# --- Vista legible y fichas (FR-002, FR-012, principio VIII) -----------------

def _celda(t: Any) -> str:
    return str(t if t not in (None, "") else "—").replace("|", "\\|").replace("\n", " ")


def _origen_txt(origen: Dict[str, Any]) -> str:
    return (f"`{origen['archivo']}` · huella `{origen['sha256']}` · huella de la entrega "
            f"`{origen['entrega_sha256']}` · " + ("cita firmada" if origen["firmado"] else "**cita no firmada**"))


def _riesgo_txt(x: Dict[str, Any]) -> str:
    dominio = (x.get("dominio") or {}).get("valor") or "—"
    hecho = (x.get("hecho") or {}).get("id") or "—"
    return (f"`{x['cita']}` · riesgo `{x['riesgo']['id']}` · hecho `{hecho}` · dominio {dominio} · "
            f"{x['marco'] or 'sin marco'} · `{x['control'] or cita.PENDIENTE}` ({x['identificador']['estado']}) · "
            f"asignación por {x['asignacion']['por']}: {x['asignacion']['fundamento']}")


def _ficha(s: Dict[str, Any], origen: Dict[str, Any], marcas: List[str]) -> str:
    riesgos = "\n".join(f"- {_riesgo_txt(x)}" for x in s["riesgos"]) or "- —"
    vacios = "\n".join(f"- `{v['id']}` · {(v.get('dominio') or {}).get('valor') or '—'} · "
                       f"{v.get('motivo') or '—'}" for v in s["vacios"]) or "- —"
    falta = "\n".join(f"- {f}" for f in s["falta"]) or "- —"
    evidencias = "\n".join(
        f"- `{e['id']}` · {e['tipo']} · "
        + (e["copia"] if e.get("copia") else f"{e['ubicacion_original']} (referencia sin copia)")
        + f" · `{e.get('sha256_guardado') or e.get('sha256_original')}`" for e in s["evidencias"]) or "- —"
    correcciones = "\n".join(
        f"- {x['fecha']} · {x['autor']} · {x['campo']}" + (f" ({x['cita']})" if x.get("cita") else "")
        + f": «{x['anterior']}» → «{x['nuevo']}» · {x['motivo']}" for x in s["correcciones"]) or "Sin correcciones."
    no_consta = f"\n- **No consta**: {s['no_consta']}" if s["no_consta"] else ""
    return f"""# Perfil — función {s['funcion']}

> Producto de la herramienta C4A (S05 — El perfil). La herramienta propone; el auditor corrige y firma.
> {NOTA_VACIO}

- **Función**: {s['funcion']} (NIST CSF 2.0)
- **Cita de origen (S04)**: {_origen_txt(origen)}
- **Estado de aprobación**: {s['estado_aprobacion']}
- **Marcas**: {', '.join(marcas) or 'ninguna'}{no_consta}

## Síntesis ({'del auditor' if s['sintesis_por'] == POR_AUDITOR else 'borrador de la herramienta; la completa el auditor'})

{s['sintesis'] or '— (pendiente de síntesis del auditor)'}

## Riesgos citados ({len(s['riesgos'])})

{riesgos}

## Vacíos de la función ({len(s['vacios'])})

{vacios}

## Lo que falta ({len(s['falta'])})

{falta}

## Evidencias citadas (tipo · ubicación · huella)

{evidencias}

## Correcciones ({len(s['correcciones'])})

{correcciones}
"""


def vista(raiz) -> str:
    contenido = cargar(raiz)
    v = verificar(raiz)
    estado = estado_efectivo(raiz)
    origen = contenido["origen"]
    no_consta = [s for s in contenido["secciones"] if s["no_consta"]]
    L = [f"# El perfil (S05) — {v['estado_informado'] if estado == 'firmado' else estado}", "",
         "> Producto de la herramienta C4A. La herramienta propone; el auditor corrige y firma.",
         f"> {NOTA_VACIO}", "",
         f"- **Estado de aprobación**: {estado}",
         f"- **Huella SHA-256 de `{ARCHIVO_JSON}`**: `{v['sha256_actual']}`"]
    if v["estado"] == "firmado":
        L.append(f"- **Firma**: {v['firmante']}, {v['fecha']} (verificada contra los bytes guardados). "
                 f"Justificación: {v.get('motivo') or '—'}")
    elif v["sha256_firmado"]:
        L.append("- **Firma**: no aplica: la huella firmada no coincide con el archivo guardado")
    else:
        L.append("- **Firma**: sin firma")
    L += [f"- **Cita de origen (S04)**: {_origen_txt(origen)}",
          f"- **Resumen**: {len(contenido['secciones'])} funciones · "
          f"{len(contenido['secciones']) - len(no_consta)} con material · {len(no_consta)} «no consta» · "
          f"{len(contenido['sin_asignar'])} riesgos sin asignar · {len(contenido['vacios_comunes'])} vacíos "
          f"sin función derivable · {len(contenido['citas_excluidas'])} citas que no entran.",
          "", f"## Funciones «no consta» ({len(no_consta)})", ""]
    if no_consta:
        L += ["| Función | Motivo |", "|---|---|"]
        for s in no_consta:
            L.append(f"| {s['funcion']} | {_celda(s['no_consta'])} |")
    else:
        L.append("Ninguna.")
    for s in contenido["secciones"]:
        marcas = v["marcas_por_seccion"].get(s["funcion"], [])
        L += ["", f"## {s['funcion']} — {len(s['riesgos'])} riesgo(s) citado(s)", "",
              f"Ficha: `{ruta_ficha(s['funcion'])}` · estado {s['estado_aprobacion']}"
              + (f" · marcas: {', '.join(marcas)}" if marcas else ""), "",
              f"Síntesis ({'auditor' if s['sintesis_por'] == POR_AUDITOR else 'borrador'}): {_celda(s['sintesis'])}", ""]
        if s["riesgos"]:
            L += ["| Cita | Riesgo | Marco | Identificador | Asignación |", "|---|---|---|---|---|"]
            for x in s["riesgos"]:
                L.append(f"| `{x['cita']}` | `{x['riesgo']['id']}` | {_celda(x['marco'])} | "
                         f"`{_celda(x['control'] or cita.PENDIENTE)}` ({x['identificador']['estado']}) | "
                         f"{x['asignacion']['por']} |")
        else:
            L.append(f"No consta: {_celda(s['no_consta'])}")
        if s["vacios"]:
            L += ["", "Vacíos:", ""] + [f"- `{x['id']}` · {_celda((x.get('dominio') or {}).get('valor'))} · "
                                        f"{_celda(x.get('motivo'))}" for x in s["vacios"]]
        L += ["", f"Lo que falta ({len(s['falta'])}):", ""] + [f"- {_celda(f)}" for f in s["falta"]]
    L += ["", f"## Riesgos sin asignar ({len(contenido['sin_asignar'])})", ""]
    L += [f"- `{x['id']}` · riesgo `{x['riesgo']['id']}` · {x['asignacion']['por']}: "
          f"{_celda(x['asignacion']['fundamento'])}" for x in contenido["sin_asignar"]] or ["Ninguno."]
    L += ["", f"## Vacíos sin función derivable ({len(contenido['vacios_comunes'])})", ""]
    L += [f"- `{x['id']}` · {_celda((x.get('dominio') or {}).get('valor'))} · {_celda(x.get('motivo'))}"
          for x in contenido["vacios_comunes"]] or ["Ninguno."]
    L += ["", f"## Citas de S04 que no entran al perfil ({len(contenido['citas_excluidas'])})", ""]
    L += [f"- `{x['cita']}` · riesgo `{x['riesgo']}` · {', '.join(x['marcas'])}"
          for x in contenido["citas_excluidas"]] or ["Ninguna."]
    L += ["", f"## Historial ({len(contenido['historial'])})", ""]
    L += ["| Fecha | Tipo | Autor | Sección | Cita | Anterior | Nuevo | Motivo |", "|---|---|---|---|---|---|---|---|"]
    for e in contenido["historial"]:
        L.append(f"| {e['fecha']} | {e['tipo']} | {_celda(e['autor'])} | {_celda(e.get('seccion'))} | "
                 f"{_celda(e.get('cita'))} | {_celda(e.get('anterior'))} | {_celda(e.get('nuevo'))} | "
                 f"{_celda(e.get('motivo'))} |")
    if contenido["avisos"]:
        L += ["", "## Avisos", ""] + [f"- {a}" for a in contenido["avisos"]]
    L += ["", NOTA_FIRMA]
    return "\n".join(L) + "\n"


def escribir_vista(raiz) -> Path:
    p = _rutas(raiz)
    p["md"].write_bytes(vista(raiz).encode("utf-8"))
    contenido = cargar(raiz)
    v = verificar(raiz)
    for s in contenido["secciones"]:
        (p["raiz"] / ruta_ficha(s["funcion"])).write_bytes(
            _ficha(s, contenido["origen"], v["marcas_por_seccion"].get(s["funcion"], [])).encode("utf-8"))
    return p["md"]
