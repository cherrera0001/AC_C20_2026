"""S06 — La lista: los CIS Controls que aplican, partiendo por el inventario.

La herramienta ABRE la lista a partir de la entrega de S05 (`perfil.entregar`) y del
inventario que la sostiene —los hechos vigentes del registro de S02, que llegan como hecho
de origen de cada riesgo citado del perfil— y PROPONE los CIS Controls v8.1 aplicables como
sugerencia explicada: cada fila cita al menos un hecho ancla con su sección del perfil. Los
vacíos («no consta») no anclan aplicabilidad: se declaran, y los controles que solo ellos
sugerirían quedan como «candidatos desde el alcance», fuera de la selección. Los controles
que requieren políticas, personas o procesos quedan «pendiente-documental» hasta que un hecho
de un dominio documental, con evidencia documental, los respalde. El auditor CORRIGE
justificaciones, DESCARTA y RECUPERA, AÑADE controles a mano con fuente, REVISA y FIRMA
(principio I). Una lista no dictamina: seleccionar un control no es prueba de incumplimiento
ni de cobertura (FR-006). Nada de este módulo abre la compuerta ni escribe fuera de
`03_hallazgos/`.

Archivos que produce:
  - 03_hallazgos/lista_s06.json        contenido canónico (lo que se firma)
  - 03_hallazgos/lista_s06.firma.json  firma: firmante, fecha, justificación y huella
  - 03_hallazgos/lista_s06.md          vista legible para un tercero
  - 03_hallazgos/lista-<id>.md         una ficha legible por fila (FR-012)

Reglas de diseño (misma forma que S03–S05): el historial es la fuente, ninguna fila decidida
por el auditor se borra (FR-007), el resultado es determinista (FR-010) y firmar exige
justificación completa en cada fila seleccionada (FR-008). Contrato:
`specs/006-lista-cis/contracts/`.
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from . import alcance
from . import perfil
from . import registro
from .util import now_iso, sha256_bytes, sha256_file, short_id

PRODUCTO = "S06 — La lista"
VERSION_ESQUEMA = "1"
MARCO = "CIS Controls"
VERSION = "v8.1"
VERSION_RESPALDO = "v8"
FUENTE_CATALOGO = "platform/c4a/knowledge/controls_cis.json"

APROBACION = ("borrador", "revisado")  # «firmado» se deriva de una firma válida
CAMPOS_CORREGIBLES = ("justificacion",)
EVENTOS = ("propuesta", "actualizacion", "correccion", "alta", "descarte", "recuperacion", "revision",
           "firma_anulada")

EST_APLICABILIDAD = ("propuesto", "seleccionado", "descartado")
CONF_CONFIRMADO = "confirmado"
CONF_PENDIENTE = "pendiente-confirmar"
CONF_DOCUMENTAL = "pendiente-documental"
ESTADOS_CONFIRMACION = (CONF_CONFIRMADO, CONF_PENDIENTE, CONF_DOCUMENTAL)
POR_HERRAMIENTA = "herramienta"
POR_AUDITOR = "auditor"

MARCA_DESCARTADO = "descartado"
MARCA_ALTERADA = "evidencia alterada"           # calculada en verificar; no se persiste
MARCA_ANCLA_NO_VIGENTE = "ancla no vigente"     # persistida si se conserva una fila sin anclas vigentes
MARCAS = (MARCA_ALTERADA, MARCA_ANCLA_NO_VIGENTE)

CLAVES_CANONICAS = ("producto", "version_esquema", "origen", "catalogo", "filas", "vacios",
                    "candidatos_alcance", "estado_aprobacion", "historial", "avisos")

NOTA_FIRMA = "Firmar la lista no abre la compuerta de autorización ni dictamina cumplimiento."
NOTA_LISTA = ("La aplicabilidad de un control se propone como sugerencia explicada anclada en "
              "el inventario: no es prueba de incumplimiento ni de cobertura.")
NOTA_DOCUMENTAL = ("Requiere solicitud documental: su aplicabilidad se confirma con políticas, personas o "
                   "procesos, no con una prueba de red.")
NOTA_VACIOS = ("Los vacíos del perfil no anclan aplicabilidad: se declaran como trabajo pendiente, no como "
               "resultado favorable.")
NOTA_CANDIDATOS = ("Controles que solo sugiere el alcance (vacíos sin hecho): no entran a la selección; el "
                   "auditor puede añadirlos a mano con justificación y fuente.")

ARCHIVO_JSON = "03_hallazgos/lista_s06.json"
ARCHIVO_MD = "03_hallazgos/lista_s06.md"
ARCHIVO_FIRMA = "03_hallazgos/lista_s06.firma.json"
PREFIJO_FICHA = "03_hallazgos/lista-"
_RE_FICHA = re.compile(r"^lista-L-[0-9a-f]{10}\.md$")
RESPONSABLE_HERRAMIENTA = "C4A (propuesta de la herramienta)"

_KNOWLEDGE = Path(__file__).resolve().parent / "knowledge"
# Palabras que aparecen en muchos títulos o términos y no distinguen un control (research D3).
_STOPWORDS = frozenset(("gestion", "control", "controles", "seguridad", "los", "las", "del", "para", "con"))


class ListaError(Exception):
    """Operación rechazada. `codigo` sigue `contracts/cli-lista.md`."""

    def __init__(self, mensaje: str, codigo: int = 1):
        super().__init__(mensaje)
        self.codigo = codigo


# --- Catálogo CIS (FR-005, principio IV) ------------------------------------

def _leer_catalogo() -> Dict[str, Any]:
    try:
        data = json.loads((_KNOWLEDGE / "controls_cis.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def _catalogo() -> Dict[str, Dict[str, Any]]:
    return {k: v for k, v in _leer_catalogo().items() if not k.startswith("_") and isinstance(v, dict)}


def _bloque_catalogo() -> Dict[str, Any]:
    data = _leer_catalogo()
    version = data.get("_version") or VERSION_RESPALDO
    return {"archivo": FUENTE_CATALOGO, "marco": MARCO, "version": version,
            "fuente": data.get("_fuente"), "controles": len(_catalogo())}


# --- Rutas, lectura y escritura (FR-011) ------------------------------------

def _rutas(raiz) -> Dict[str, Path]:
    r = Path(raiz)
    return {"raiz": r, "json": r / ARCHIVO_JSON, "md": r / ARCHIVO_MD, "firma": r / ARCHIVO_FIRMA,
            "perfil": r / perfil.ARCHIVO_JSON}


def ruta_ficha(fila_id: str) -> str:
    return f"{PREFIJO_FICHA}{fila_id}.md"


def cargar(raiz) -> Dict[str, Any]:
    ruta = _rutas(raiz)["json"]
    if not ruta.exists():
        raise ListaError(f"no existe {ARCHIVO_JSON}: ejecute primero «lista abrir»", 2)
    return json.loads(ruta.read_bytes().decode("utf-8"))


def _validar_forma(contenido: Dict[str, Any]) -> None:
    if sorted(contenido.keys()) != sorted(CLAVES_CANONICAS):
        faltan = sorted(set(CLAVES_CANONICAS) - set(contenido))
        sobran = sorted(set(contenido) - set(CLAVES_CANONICAS))
        raise ListaError(f"contenido no canónico (faltan {faltan or 'ninguna'}, sobran {sobran or 'ninguna'})")


def _exigir(valor: Optional[str], nombre: str) -> str:
    v = (valor or "").strip()
    if not v:
        raise ListaError(f"falta {nombre}: es obligatorio")
    return v


def _texto_libre(valor: Optional[str], nombre: str, obligatorio: bool = True) -> str:
    v = _exigir(valor, nombre) if obligatorio else (valor or "").strip()
    for clase, patron in registro._PROHIBIDOS:
        if patron.search(v):
            raise ListaError(f"{nombre} contiene {clase}: la lista no lo admite (FR-016)")
    return alcance.limpiar(v)


def id_fila(control: str, identificador: str) -> str:
    """`L-` + 10 hex. Para el catálogo: `id_fila(numero, titulo)`; para un alta: `id_fila(control, id)`."""
    return short_id("L", MARCO, VERSION, control, identificador)


# --- Contexto de origen (FR-001, FR-002, FR-014, FR-015) --------------------

def _entrega_actual(raiz) -> Dict[str, Any]:
    return perfil.entregar(raiz)


def _contexto(raiz) -> Tuple[Dict[str, Any], Dict[str, Any]]:
    """Exige la entrega de S05. Devuelve (bloque `origen` del producto, entrega de S05)."""
    p = _rutas(raiz)
    if not p["perfil"].exists():
        raise ListaError(f"no existe {perfil.ARCHIVO_JSON}: falta el producto anterior de S05; "
                         "ejecute primero «perfil abrir»", 2)
    entrega = _entrega_actual(raiz)
    return ({"archivo": perfil.ARCHIVO_JSON,
             "sha256": sha256_file(p["perfil"]),
             "entrega_sha256": sha256_bytes(alcance.serializar(entrega)),
             "firmado": bool(entrega["firmado"]),
             "estado": entrega["estado"]}, entrega)


def _origen_cambio(raiz, contenido: Dict[str, Any]) -> bool:
    p = _rutas(raiz)
    ctx = contenido["origen"]
    if not p["perfil"].exists():
        return True
    if sha256_file(p["perfil"]) != ctx["sha256"]:
        return True
    return sha256_bytes(alcance.serializar(_entrega_actual(raiz))) != ctx["entrega_sha256"]


def _cargar_vigente(raiz) -> Dict[str, Any]:
    contenido = cargar(raiz)
    if _origen_cambio(raiz, contenido):
        raise ListaError("el perfil de origen (S05) cambió desde que se abrió la lista: "
                         "ejecute «lista abrir» y revise antes de cambiar nada", 4)
    return contenido


def _dominios_documentales(raiz) -> set:
    """Filas de dominio del alcance que requieren políticas, personas o procesos (S01/S02)."""
    try:
        filas = alcance.cargar(raiz)["filas"]
    except Exception:  # sin alcance legible: ningún dominio confirma lo documental (conservador)
        return set()
    return {f["id"] for f in filas if registro._OBS_DOCUMENTAL in (f.get("observacion") or "")}


# --- Derivación: entrega + historial → filas (FR-003 a FR-005) --------------

def _terminos(texto: str) -> set:
    return {t for t in alcance._norm(texto).split() if len(t) >= 3} - _STOPWORDS


def _anclas(entrega: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Hechos del inventario que llegan por los riesgos citados del perfil, con su sección (FR-003)."""
    out: Dict[Tuple[str, str], Dict[str, Any]] = {}
    grupos = [(s["funcion"], s["riesgos"], s["evidencias"]) for s in entrega["secciones"]]
    grupos.append((None, [dict(x, cita=x["id"]) for x in entrega.get("sin_asignar", [])], None))
    for funcion, riesgos, evidencias in grupos:
        for x in riesgos:
            hecho = x.get("hecho") or {}
            dominio = x.get("dominio") or {}
            evs = evidencias if evidencias is not None else x.get("evidencias", [])
            ids = x["evidencias"] if evidencias is not None else [e["id"] for e in evs]
            ancla = {"tipo": "hecho" if hecho.get("id") else "riesgo",
                     "id": hecho.get("id") or x["cita"], "funcion": funcion, "cita": x["cita"],
                     "riesgo": x["riesgo"]["id"], "dominio": dominio.get("valor"),
                     "dominio_fila": dominio.get("fila"),
                     "texto": (x["riesgo"].get("condicion") or "")[:200],
                     "evidencias": [e for e in evs if e["id"] in set(ids)]}
            out.setdefault((ancla["id"], funcion or ""), ancla)
    return [out[k] for k in sorted(out)]


def _vacios(entrega: Dict[str, Any]) -> List[Dict[str, Any]]:
    out = [{"id": v["id"], "funcion": s["funcion"], "dominio": (v.get("dominio") or {}).get("valor"),
            "motivo": v.get("motivo")} for s in entrega["secciones"] for v in s["vacios"]]
    out += [{"id": v["id"], "funcion": None, "dominio": (v.get("dominio") or {}).get("valor"),
             "motivo": v.get("motivo")} for v in entrega.get("vacios_comunes", [])]
    return sorted(out, key=lambda v: (v["id"], v["funcion"] or ""))


def _confirmacion(ctrl: Dict[str, Any], anclas: List[Dict[str, Any]], documentales: set) -> Tuple[str, Optional[str]]:
    if not ctrl.get("documental"):
        return CONF_CONFIRMADO, None
    respaldo = any(a["dominio_fila"] in documentales and any(e.get("tipo") == "documental" for e in a["evidencias"])
                   for a in anclas)
    return (CONF_CONFIRMADO, None) if respaldo else (CONF_DOCUMENTAL, NOTA_DOCUMENTAL)


def _proponer(entrega: Dict[str, Any], documentales: set, version: str) -> Tuple[List[Dict], List[Dict]]:
    """(filas propuestas, candidatos desde el alcance)."""
    anclas = _anclas(entrega)
    vacios = _vacios(entrega)
    filas, candidatos = [], []
    for numero, ctrl in sorted(_catalogo().items(), key=lambda kv: int(kv[0]) if kv[0].isdigit() else 999):
        claves = _terminos(ctrl.get("terminos", ""))
        propias = [a for a in anclas if claves & _terminos(" ".join([a["dominio"] or "", a["texto"]]))]
        if not propias:
            por_vacio = [v["id"] for v in vacios
                         if claves & _terminos(" ".join([v["dominio"] or "", v["motivo"] or ""]))]
            if por_vacio:
                candidatos.append({"identificador": numero, "control": f"Control {numero}: {ctrl['titulo']}",
                                   "vacios": sorted(set(por_vacio)), "documental": bool(ctrl.get("documental"))})
            continue
        comunes = sorted({t for a in propias for t in claves & _terminos(" ".join([a["dominio"] or "", a["texto"]]))})
        estado, nota = _confirmacion(ctrl, propias, documentales)
        evidencias = sorted({e["id"]: e for a in propias for e in a["evidencias"]}.values(), key=lambda e: e["id"])
        funciones = sorted({a["funcion"] or "no asignado" for a in propias})
        filas.append({
            "id": id_fila(numero, ctrl["titulo"]),
            "control": f"Control {numero}: {ctrl['titulo']}",
            "identificador": numero,
            "marco": MARCO,
            "version": version,
            "fuente": f"{FUENTE_CATALOGO} ({_bloque_catalogo()['fuente'] or 'fuente no declarada'})",
            "por": POR_HERRAMIENTA,
            "justificacion": (f"Sugerencia explicada: los términos «{', '.join(comunes)}» del inventario coinciden "
                              f"con el control; anclas: " + "; ".join(f"hecho {a['id']} ({a['funcion'] or 'no asignado'})"
                                                                     for a in propias[:3])
                              + (f" y {len(propias) - 3} más" if len(propias) > 3 else "")
                              + f". Secciones del perfil: {', '.join(funciones)}. No es un dictamen."),
            "anclajes": [{k: a[k] for k in ("tipo", "id", "funcion", "cita", "riesgo", "dominio", "texto")}
                         for a in propias],
            "estado_aplicabilidad": "propuesto",
            "estado_confirmacion": estado,
            "nota_documental": nota,
            "evidencias": evidencias,
            "estado_aprobacion": "borrador",
            "marcas": [],
            "correcciones": [],
        })
    return filas, candidatos


def _derivar(entrega: Dict[str, Any], historial: List[Dict[str, Any]], documentales: set, version: str,
             previas: Optional[List[Dict[str, Any]]] = None) -> Tuple[List[Dict], List[Dict], List[Dict], List[str]]:
    propuestas, candidatos = _proponer(entrega, documentales, version)
    filas = {f["id"]: f for f in propuestas}
    tocadas = {ev.get("fila") for ev in historial if ev.get("fila")}
    for p in previas or []:  # FR-007: una fila que el auditor tocó no se borra aunque su ancla caiga
        if p["id"] not in filas and p["id"] in tocadas and p.get("por") != POR_AUDITOR:
            conservada = json.loads(json.dumps(p))
            conservada.update(correcciones=[], estado_aprobacion="borrador", estado_aplicabilidad="propuesto",
                              justificacion=p["correcciones"][0]["anterior"] if p.get("correcciones")
                              and p["correcciones"][0]["campo"] == "justificacion" else p["justificacion"])
            if MARCA_ANCLA_NO_VIGENTE not in conservada["marcas"]:
                conservada["marcas"].append(MARCA_ANCLA_NO_VIGENTE)
            filas[p["id"]] = conservada
    avisos: List[str] = []
    for ev in historial:
        if ev["tipo"] == "alta":
            f = json.loads(json.dumps(ev["fila_nueva"]))
            f["correcciones"] = [{"autor": ev["autor"], "fecha": ev["fecha"], "campo": "alta", "anterior": "",
                                  "nuevo": f["control"], "motivo": ev["motivo"]}]
            filas[f["id"]] = f
            continue
        f = filas.get(ev.get("fila"))
        if f is None:
            continue
        if ev["tipo"] == "correccion":
            f[ev["campo"]] = ev["nuevo"]
            f["correcciones"].append({"autor": ev["autor"], "fecha": ev["fecha"], "campo": ev["campo"],
                                      "anterior": ev["anterior"], "nuevo": ev["nuevo"], "motivo": ev["motivo"]})
        elif ev["tipo"] in ("descarte", "recuperacion"):
            f["estado_aplicabilidad"] = "descartado" if ev["tipo"] == "descarte" else "seleccionado"
            f["correcciones"].append({"autor": ev["autor"], "fecha": ev["fecha"], "campo": "aplicabilidad",
                                      "anterior": ev["anterior"], "nuevo": f["estado_aplicabilidad"],
                                      "motivo": ev["motivo"]})
        else:
            continue  # «actualizacion» es de la herramienta: informa, no revisa
        f["estado_aprobacion"] = "revisado"
    if not propuestas:
        avisos.append("Sin hechos ancla en el perfil: la herramienta no propone controles. Los candidatos desde "
                      "el alcance quedan declarados y el auditor puede añadirlos a mano con fuente.")
    return sorted(filas.values(), key=lambda f: f["id"]), candidatos, _vacios(entrega), avisos


def _estado(historial: List[Dict[str, Any]]) -> str:
    estado = "borrador"
    for ev in historial:
        if ev["tipo"] in ("correccion", "alta", "descarte", "recuperacion", "revision"):
            estado = "revisado"
    return estado


def _componer(origen, catalogo, filas, vacios, candidatos, historial, avisos) -> Dict[str, Any]:
    return {"producto": PRODUCTO, "version_esquema": VERSION_ESQUEMA, "origen": origen, "catalogo": catalogo,
            "filas": filas, "vacios": vacios, "candidatos_alcance": candidatos,
            "estado_aprobacion": _estado(historial), "historial": historial, "avisos": avisos}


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


def _construir(raiz, historial: List[Dict[str, Any]], avisos_previos: List[str],
               previas: Optional[List[Dict[str, Any]]]) -> Dict[str, Any]:
    origen, entrega = _contexto(raiz)
    catalogo = _bloque_catalogo()
    filas, candidatos, vacios, avisos = _derivar(entrega, historial, _dominios_documentales(raiz),
                                                 catalogo["version"], previas)
    pre = list(avisos_previos)
    if not origen["firmado"]:
        pre.append("La lista se basa en un perfil no firmado.")
    if catalogo["version"] != VERSION:
        pre.append(f"El catálogo CIS de la herramienta declara la versión {catalogo['version']}, no la {VERSION}: "
                   "se usa esa versión y se declara (FR-005).")
    if not catalogo["controles"]:
        pre.append("La herramienta no tiene catálogo CIS: no propone controles.")
    return _componer(origen, catalogo, filas, vacios, candidatos, historial, pre + avisos)


def _guardar(raiz, contenido: Dict[str, Any], evento: Dict[str, Any]) -> Dict[str, Any]:
    historial = contenido["historial"] + [evento]
    _anular_firma(raiz, historial, evento["autor"], evento["fecha"])
    nuevo = _construir(raiz, historial, [], contenido["filas"])
    _escribir(raiz, nuevo)
    return nuevo


def abrir(raiz, fecha: Optional[str] = None) -> Dict[str, Any]:
    p = _rutas(raiz)
    _contexto(raiz)  # FR-001: sin entrega de S05, código 2 antes de leer o escribir nada
    previo = cargar(raiz) if p["json"].exists() else None
    avisos: List[str] = []
    if previo is None:
        historial: List[Dict[str, Any]] = [{
            "tipo": "propuesta", "autor": RESPONSABLE_HERRAMIENTA, "fecha": fecha or now_iso(),
            "motivo": "Propuesta de controles CIS aplicables a partir del inventario y el perfil."}]
    else:
        historial = list(previo["historial"])
        if _origen_cambio(raiz, previo):
            avisos.append("Cambió el perfil de origen (S05) desde la versión anterior de la lista.")
    contenido = _construir(raiz, historial, avisos, previo["filas"] if previo else None)
    if previo is not None:  # US3 escenario 2: un cambio de confirmación queda anotado en el historial
        antes = {f["id"]: f["estado_confirmacion"] for f in previo["filas"]}
        cambios = [{"tipo": "actualizacion", "autor": RESPONSABLE_HERRAMIENTA, "fecha": fecha or now_iso(),
                    "fila": f["id"], "campo": "estado_confirmacion", "anterior": antes[f["id"]],
                    "nuevo": f["estado_confirmacion"],
                    "motivo": "El inventario cambió: la confirmación se recalcula desde los hechos vigentes."}
                   for f in contenido["filas"] if f["id"] in antes and antes[f["id"]] != f["estado_confirmacion"]]
        if cambios:
            contenido = _construir(raiz, historial + cambios, avisos, previo["filas"])
    nuevos = alcance.serializar(contenido)
    if previo is not None and estado_efectivo(raiz) == "firmado" and nuevos != p["json"].read_bytes():
        raise ListaError("La lista está firmada y el perfil de origen cambió. No se actualiza sola: "
                         "revise y vuelva a firmar a partir de un cambio explícito.", 4)
    _escribir(raiz, contenido)
    return contenido


# --- Corregir, alta, descartar, recuperar, revisar, firmar (US2, FR-007/8) --

def _fila(contenido: Dict[str, Any], fila: str) -> Dict[str, Any]:
    f = next((x for x in contenido["filas"] if x["id"] == fila), None)
    if f is None:
        raise ListaError(f"no existe la fila {fila}")
    return f


def corregir(raiz, fila: str, campo: str, valor: str, motivo: str, autor: str,
             fecha: Optional[str] = None) -> Dict[str, Any]:
    motivo = _texto_libre(motivo, "el motivo")
    autor = alcance.limpiar(_exigir(autor, "el autor"))
    if campo not in CAMPOS_CORREGIBLES:
        raise ListaError(f"campo no corregible: {campo} (use {', '.join(CAMPOS_CORREGIBLES)})")
    nuevo_valor = _texto_libre(valor, "el valor nuevo")
    contenido = _cargar_vigente(raiz)
    f = _fila(contenido, fila)
    ev = {"tipo": "correccion", "autor": autor, "fecha": fecha or now_iso(), "fila": fila,
          "campo": campo, "anterior": f[campo], "nuevo": nuevo_valor, "motivo": motivo}
    return _fila(_guardar(raiz, contenido, ev), fila)


def anadir(raiz, control: str, identificador: str, justificacion: str, fuente: str,
           motivo: str, autor: str, fecha: Optional[str] = None) -> Dict[str, Any]:
    """Alta a mano (FR-007): exige justificación y fuente. «confirmado» solo si el identificador consta en
    el catálogo y no es documental; documental → «pendiente-documental»; fuera del catálogo →
    «pendiente-confirmar» con la fuente que declara el auditor (principio IV)."""
    motivo = _texto_libre(motivo, "el motivo")
    autor = alcance.limpiar(_exigir(autor, "el autor"))
    control_l = _texto_libre(control, "el control")
    ident_l = _texto_libre(identificador, "el identificador")
    just_l = _texto_libre(justificacion, "la justificación")
    fuente_l = _texto_libre(fuente, "la fuente")
    contenido = _cargar_vigente(raiz)
    fid = id_fila(control_l, ident_l)
    if any(x["id"] == fid or (x["identificador"] == ident_l and x["marco"] == MARCO) for x in contenido["filas"]):
        raise ListaError(f"ya existe una fila para el identificador {ident_l}: corrija o recupere esa fila")
    ctrl = _catalogo().get(ident_l)
    if ctrl is None:
        estado, nota = CONF_PENDIENTE, None
    else:
        estado, nota = _confirmacion(ctrl, [], set())
    fila_nueva = {"id": fid, "control": control_l, "identificador": ident_l, "marco": MARCO,
                  "version": contenido["catalogo"]["version"], "fuente": fuente_l, "por": POR_AUDITOR,
                  "justificacion": just_l, "anclajes": [], "estado_aplicabilidad": "seleccionado",
                  "estado_confirmacion": estado, "nota_documental": nota, "evidencias": [],
                  "estado_aprobacion": "revisado", "marcas": [], "correcciones": []}
    ev = {"tipo": "alta", "autor": autor, "fecha": fecha or now_iso(), "fila": fid, "fila_nueva": fila_nueva,
          "motivo": motivo}
    return _fila(_guardar(raiz, contenido, ev), fid)


def _marcar(raiz, tipo: str, fila: str, motivo: str, autor: str, fecha: Optional[str]) -> Dict[str, Any]:
    motivo = _texto_libre(motivo, "el motivo")
    autor = alcance.limpiar(_exigir(autor, "el autor"))
    contenido = _cargar_vigente(raiz)
    f = _fila(contenido, fila)
    descartado = f["estado_aplicabilidad"] == "descartado"
    if tipo == "descarte" and descartado:
        raise ListaError(f"la fila {fila} ya está descartada")
    if tipo == "recuperacion" and not descartado:
        raise ListaError(f"la fila {fila} no está descartada: no hay nada que recuperar")
    ev = {"tipo": tipo, "autor": autor, "fecha": fecha or now_iso(), "fila": fila,
          "anterior": f["estado_aplicabilidad"],
          "nuevo": "seleccionado" if descartado else "descartado", "motivo": motivo}
    return _fila(_guardar(raiz, contenido, ev), fila)


def descartar(raiz, fila: str, motivo: str, autor: str, fecha: Optional[str] = None) -> Dict[str, Any]:
    return _marcar(raiz, "descarte", fila, motivo, autor, fecha)


def recuperar(raiz, fila: str, motivo: str, autor: str, fecha: Optional[str] = None) -> Dict[str, Any]:
    return _marcar(raiz, "recuperacion", fila, motivo, autor, fecha)


def revisar(raiz, autor: str, motivo: str, fecha: Optional[str] = None) -> Dict[str, Any]:
    motivo = _texto_libre(motivo, "el motivo")
    autor = alcance.limpiar(_exigir(autor, "el autor"))
    contenido = _cargar_vigente(raiz)
    return _guardar(raiz, contenido, {"tipo": "revision", "autor": autor,
                                      "fecha": fecha or now_iso(), "motivo": motivo})


def _seleccionadas(contenido: Dict[str, Any]) -> List[Dict[str, Any]]:
    return [f for f in contenido["filas"] if f["estado_aplicabilidad"] != "descartado"]


def firmar(raiz, firmante: str, motivo: str, fecha: Optional[str] = None) -> Dict[str, Any]:
    """Única vía a «firmado» (FR-008). Exige justificación completa en cada fila seleccionada."""
    firmante = alcance.limpiar(_exigir(firmante, "el nombre del firmante"))
    motivo = _texto_libre(motivo, "la justificación de la firma")
    contenido = _cargar_vigente(raiz)
    if contenido["estado_aprobacion"] != "revisado":
        raise ListaError("solo se firma una lista «revisada»: registre una corrección o una revisión")
    incompletas = [f["id"] for f in _seleccionadas(contenido) if not f["justificacion"].strip()]
    if incompletas:
        raise ListaError("no se puede firmar: justificación incompleta en " + ", ".join(incompletas))
    p = _rutas(raiz)
    seleccionados = _seleccionadas(contenido)
    firma = {"archivo": Path(ARCHIVO_JSON).name, "sha256": sha256_file(p["json"]), "firmante": firmante,
             "fecha": fecha or now_iso(), "motivo": motivo,
             "filas_al_firmar": len(contenido["filas"]),
             "seleccionados_al_firmar": len(seleccionados),
             "pendientes_al_firmar": sum(1 for f in seleccionados if f["estado_confirmacion"] != CONF_CONFIRMADO),
             "nota": NOTA_FIRMA}
    p["firma"].write_bytes(alcance.serializar(firma))
    escribir_vista(raiz)
    return firma


# --- Verificar y entregar (US4, FR-009, FR-013) ------------------------------

def _anclas_vigentes(entrega: Dict[str, Any]) -> set:
    return {a["id"] for a in _anclas(entrega)}


def verificar(raiz) -> Dict[str, Any]:
    """Recalcula la huella del producto contra la firma, la de la entrega de S05 contra la registrada y
    la de cada evidencia ancla. `codigo`: 0 íntegro · 3 huella o evidencia · 4 origen cambiado o ancla
    no vigente."""
    p = _rutas(raiz)
    if not p["json"].exists():
        raise ListaError(f"no existe {ARCHIVO_JSON}", 2)
    actual = sha256_file(p["json"])
    v: Dict[str, Any] = {"sha256_actual": actual, "sha256_firmado": None, "huella_ok": None,
                         "entrega_ok": False, "filas_alteradas": [], "evidencias_alteradas": [],
                         "anclas_no_vigentes": [], "marcas_por_fila": {}}
    try:
        contenido = cargar(raiz)
        _validar_forma(contenido)
    except (ValueError, ListaError):
        v.update(estado="revisado (json ilegible)", estado_informado="revisado (json ilegible)",
                 integro=False, codigo=3)
        return v
    alteradas, evidencias = registro._evidencias_alteradas(raiz, {"entradas": contenido["filas"]})
    v["filas_alteradas"], v["evidencias_alteradas"] = sorted(alteradas), evidencias
    try:
        origen, entrega = _contexto(raiz)
        v["entrega_ok"] = (origen["sha256"] == contenido["origen"].get("sha256")
                           and origen["entrega_sha256"] == contenido["origen"].get("entrega_sha256"))
        vigentes = _anclas_vigentes(entrega)
    except (ListaError, perfil.PerfilError, ValueError, KeyError):
        vigentes = set()
    v["anclas_no_vigentes"] = sorted(f["id"] for f in contenido["filas"]
                                     if MARCA_ANCLA_NO_VIGENTE in f["marcas"]
                                     or any(a["id"] not in vigentes for a in f["anclajes"]))
    for f in contenido["filas"]:
        v["marcas_por_fila"][f["id"]] = ([MARCA_ALTERADA] if f["id"] in alteradas else []) + \
            ([MARCA_ANCLA_NO_VIGENTE] if f["id"] in v["anclas_no_vigentes"] else [])
    if not p["firma"].exists():
        v["estado"] = "sin firma"
    else:
        try:
            firma = json.loads(p["firma"].read_bytes().decode("utf-8"))
        except ValueError:
            firma = {}
        v["sha256_firmado"] = firma.get("sha256")
        v["huella_ok"] = firma.get("sha256") == actual
        if v["huella_ok"]:
            v.update(estado="firmado", firmante=firma.get("firmante"), fecha=firma.get("fecha"),
                     motivo=firma.get("motivo"))
        else:
            v["estado"] = "revisado (la firma no corresponde a los bytes guardados)"
    partes = []
    if alteradas:
        partes.append(MARCA_ALTERADA)
    if v["anclas_no_vigentes"]:
        partes.append(MARCA_ANCLA_NO_VIGENTE)
    if not v["entrega_ok"]:
        partes.append("perfil de origen cambiado")
    if v["estado"] == "firmado" and partes:
        v["estado_informado"] = "firmado con " + " y con ".join(partes)
    else:
        v["estado_informado"] = v["estado"]
    v["integro"] = not partes and not v["estado"].startswith("revisado")
    if alteradas or v["huella_ok"] is False:
        v["codigo"] = 3
    elif partes:
        v["codigo"] = 4
    else:
        v["codigo"] = 0
    return v


def estado_efectivo(raiz) -> str:
    """`borrador`, `revisado` o `firmado` (este último solo con una firma válida)."""
    v = verificar(raiz)
    if v["estado"] == "firmado":
        return "firmado"
    if v["estado"].startswith("revisado"):
        return "revisado"
    return cargar(raiz)["estado_aprobacion"]


CAMPOS_ENTREGA = ("id", "control", "identificador", "marco", "version", "justificacion", "anclajes",
                  "estado_confirmacion", "estado_aplicabilidad", "evidencias", "fuente", "nota_documental", "por")


def entregar(raiz) -> Dict[str, Any]:
    """Lo que recibe S07 (FR-013): los controles seleccionados —no descartados, con anclas vigentes y sin
    evidencia alterada—, con justificación, estado de confirmación y huellas; y si está firmado."""
    contenido = cargar(raiz)
    v = verificar(raiz)
    fuera = set(v["filas_alteradas"]) | set(v["anclas_no_vigentes"])
    salida = [{k: f[k] for k in CAMPOS_ENTREGA} for f in _seleccionadas(contenido) if f["id"] not in fuera]
    return {"producto": PRODUCTO, "firmado": v["estado"] == "firmado", "estado": v["estado_informado"],
            "origen": contenido["origen"], "catalogo": contenido["catalogo"], "controles": salida,
            "contados": {"seleccionados": len(salida),
                         "pendientes": sum(1 for f in salida if f["estado_confirmacion"] != CONF_CONFIRMADO),
                         "pendiente_documental": sum(1 for f in salida if f["estado_confirmacion"] == CONF_DOCUMENTAL),
                         "pendiente_confirmar": sum(1 for f in salida if f["estado_confirmacion"] == CONF_PENDIENTE),
                         "fuera_de_la_entrega": len(fuera & {f["id"] for f in _seleccionadas(contenido)})}}


# --- Vista legible y fichas (FR-002, FR-012, principio VIII) -----------------

def _celda(t: Any) -> str:
    return str(t if t not in (None, "") else "—").replace("|", "\\|").replace("\n", " ")


def _origen_txt(origen: Dict[str, Any]) -> str:
    return (f"`{origen['archivo']}` · huella `{origen['sha256']}` · huella de la entrega "
            f"`{origen['entrega_sha256']}` · " + ("perfil firmado" if origen["firmado"] else "**perfil no firmado**"))


def _ficha(f: Dict[str, Any], origen: Dict[str, Any], marcas: List[str]) -> str:
    anclas = "\n".join(f"- {a['tipo']} `{a['id']}` · sección del perfil: {a['funcion'] or 'no asignado'} · "
                       f"cita `{a['cita']}` · riesgo `{a['riesgo']}` · dominio {a['dominio'] or '—'} · {a['texto']}"
                       for a in f["anclajes"]) or "- — (control añadido a mano por el auditor, sin ancla)"
    evs = "\n".join(f"- `{x['id']}` · {x['tipo']} · "
                    + (x["copia"] if x.get("copia") else f"{x['ubicacion_original']} (referencia sin copia)")
                    + f" · `{x.get('sha256_guardado') or x.get('sha256_original')}`" for x in f["evidencias"]) or "- —"
    correcciones = "\n".join(f"- {x['fecha']} · {x['autor']} · {x['campo']}: «{x['anterior']}» → "
                             f"«{x['nuevo']}» · {x['motivo']}" for x in f["correcciones"]) or "Sin correcciones."
    nota = f"\n- **Nota**: {f['nota_documental']}" if f.get("nota_documental") else ""
    return f"""# Lista — {f['control']}

> Producto de la herramienta C4A (S06 — La lista). La herramienta propone; el auditor corrige y firma.
> {NOTA_LISTA}

- **Marco**: {f['marco']} · **Versión**: {f['version']} · **Identificador**: `{f['identificador']}`
- **Fuente del identificador**: {f['fuente'] or '—'}
- **Perfil de origen (S05)**: {_origen_txt(origen)}
- **Propuesta por**: {f['por']}
- **Aplicabilidad**: {f['estado_aplicabilidad']} · **Confirmación**: {f['estado_confirmacion']}{nota}
- **Estado de aprobación**: {f['estado_aprobacion']}
- **Marcas**: {', '.join(marcas) or 'ninguna'}

## Justificación de aplicabilidad

{f['justificacion']}

## Anclajes en el inventario y el perfil ({len(f['anclajes'])})

{anclas}

## Evidencias citadas (tipo · ubicación · huella)

{evs}

## Correcciones ({len(f['correcciones'])})

{correcciones}
"""


def vista(raiz) -> str:
    contenido = cargar(raiz)
    v = verificar(raiz)
    estado = estado_efectivo(raiz)
    origen = contenido["origen"]
    cat = contenido["catalogo"]
    seleccionados = _seleccionadas(contenido)
    descartados = [f for f in contenido["filas"] if f["estado_aplicabilidad"] == "descartado"]
    pendientes = [f for f in seleccionados if f["estado_confirmacion"] != CONF_CONFIRMADO]
    L = [f"# La lista (S06) — {v['estado_informado'] if estado == 'firmado' else estado}", "",
         "> Producto de la herramienta C4A. La herramienta propone; el auditor corrige y firma.",
         f"> {NOTA_LISTA}", "",
         f"- **Estado de aprobación**: {estado}",
         f"- **Huella SHA-256 de `{ARCHIVO_JSON}`**: `{v['sha256_actual']}`"]
    if v["estado"] == "firmado":
        L.append(f"- **Firma**: {v['firmante']}, {v['fecha']} (verificada contra los bytes guardados). "
                 f"Justificación: {v.get('motivo') or '—'}")
    elif v["sha256_firmado"]:
        L.append("- **Firma**: no aplica: la huella firmada no coincide con el archivo guardado")
    else:
        L.append("- **Firma**: sin firma")
    L += [f"- **Perfil de origen (S05)**: {_origen_txt(origen)}",
          f"- **Catálogo**: {cat['marco']} {cat['version']} · {cat['controles']} controles · fuente: "
          f"{cat['fuente'] or '—'} (`{cat['archivo']}`)",
          f"- **Resumen**: {len(seleccionados)} seleccionados · {len(pendientes)} «pendiente» (confirmar o "
          f"documental) · {len(descartados)} descartados · {len(contenido['candidatos_alcance'])} candidatos "
          f"desde el alcance · {len(contenido['vacios'])} vacíos del perfil.",
          "", f"## Pendientes ({len(pendientes)})", ""]
    if pendientes:
        L += ["| Fila | Control | Estado | Nota |", "|---|---|---|---|"]
        for f in pendientes:
            L.append(f"| `{f['id']}` | {_celda(f['control'])} | {f['estado_confirmacion']} | "
                     f"{_celda(f.get('nota_documental'))} |")
    else:
        L.append("Ninguno.")
    L += ["", f"## Controles seleccionados ({len(seleccionados)})", ""]
    if seleccionados:
        L += ["| Id | Control | Confirmación | Anclas | Secciones del perfil | Marcas |", "|---|---|---|---|---|---|"]
        for f in seleccionados:
            secciones = sorted({a["funcion"] or "no asignado" for a in f["anclajes"]}) or ["a mano"]
            L.append(f"| `{f['id']}` | {_celda(f['control'])} | {f['estado_confirmacion']} | {len(f['anclajes'])} | "
                     f"{', '.join(secciones)} | {_celda(', '.join(v['marcas_por_fila'].get(f['id'], [])))} |")
    else:
        L.append("Ninguno.")
    L += ["", f"## Descartados ({len(descartados)})", ""]
    L += [f"- `{f['id']}` · {_celda(f['control'])} · {_celda((f['correcciones'] or [{}])[-1].get('motivo'))}"
          for f in descartados] or ["Ninguno."]
    L += ["", f"## Vacíos del perfil ({len(contenido['vacios'])})", "", NOTA_VACIOS, ""]
    L += [f"- `{x['id']}` · {x['funcion'] or 'sin función derivable'} · {_celda(x['dominio'])} · "
          f"{_celda(x['motivo'])}" for x in contenido["vacios"]] or ["Ninguno."]
    L += ["", f"## Candidatos desde el alcance ({len(contenido['candidatos_alcance'])})", "", NOTA_CANDIDATOS, ""]
    L += [f"- {_celda(x['control'])} · vacíos: {', '.join(x['vacios'])}"
          + (" · requiere solicitud documental" if x["documental"] else "")
          for x in contenido["candidatos_alcance"]] or ["Ninguno."]
    L += ["", f"## Historial ({len(contenido['historial'])})", "",
          "| Fecha | Tipo | Autor | Fila | Anterior | Nuevo | Motivo |", "|---|---|---|---|---|---|---|"]
    for e in contenido["historial"]:
        L.append(f"| {e['fecha']} | {e['tipo']} | {_celda(e['autor'])} | {_celda(e.get('fila'))} | "
                 f"{_celda(e.get('anterior'))} | {_celda(e.get('nuevo'))} | {_celda(e.get('motivo'))} |")
    if contenido["avisos"]:
        L += ["", "## Avisos", ""] + [f"- {a}" for a in contenido["avisos"]]
    L += ["", NOTA_FIRMA]
    return "\n".join(L) + "\n"


def escribir_vista(raiz) -> Path:
    p = _rutas(raiz)
    p["md"].write_bytes(vista(raiz).encode("utf-8"))
    contenido = cargar(raiz)
    v = verificar(raiz)
    vigentes = set()
    for f in contenido["filas"]:
        nombre = ruta_ficha(f["id"])
        vigentes.add(Path(nombre).name)
        (p["raiz"] / nombre).write_bytes(
            _ficha(f, contenido["origen"], v["marcas_por_fila"].get(f["id"], [])).encode("utf-8"))
    # Fichas de filas que ya no existen (propuestas de la herramienta sin decisión del auditor): son
    # vistas derivadas de este mismo producto; se retiran para que la carpeta no cite filas inexistentes.
    for ruta in (p["raiz"] / "03_hallazgos").glob("lista-L-*.md"):
        if _RE_FICHA.match(ruta.name) and ruta.name not in vigentes:
            ruta.unlink()
    return p["md"]
