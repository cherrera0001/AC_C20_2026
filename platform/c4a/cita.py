"""S04 — La cita: cada riesgo vigente de S03 ubicado en un marco, con su identificador.

La herramienta ABRE la cita a partir de la entrega de S03 (`enunciado.entregar`) y PROPONE una
correspondencia riesgo ↔ control como sugerencia explicada: el fundamento son los términos del
riesgo (dominio, criterio e impacto) que coinciden con los de un control del catálogo de la
herramienta. El identificador de un control solo se propone si consta en ese catálogo; si no,
queda «pendiente-confirmar» (principio IV). El auditor CORRIGE, AGREGA correspondencias,
DESCARTA, RESTABLECE, REVISA y FIRMA (principio I). Una cita no dictamina cumplimiento ni prueba
incumplimiento, y un marco mencionado no acredita cobertura (principio II, FR-006). Nada de este
módulo abre la compuerta de autorización, ejecuta pruebas, toca la red ni escribe fuera de
`03_hallazgos/`.

Archivos que produce (specs/004-cita-marco/data-model.md):
  - 03_hallazgos/citas_s04.json        contenido canónico (lo que se firma)
  - 03_hallazgos/citas_s04.firma.json  firma: firmante, fecha, justificación y huella
  - 03_hallazgos/citas_s04.md          vista legible para un tercero
  - 03_hallazgos/cita-<id>.md          una ficha legible por cita (FR-012)

Reglas de diseño (mismas que S02 y S03):
  - El historial es la fuente: las citas se derivan de la entrega de S03 más el historial
    reaplicado en orden. Nada se borra (FR-007) y el resultado es determinista (FR-010).
  - El identificador de la cita deriva del riesgo, no del texto: corregir no lo cambia.
  - Marcos citables: ISO/IEC 27001:2022, NIST CSF 2.0 y CIS Controls v8.1 (constitución, IV);
    cualquier otro es «aporte del auditor», con su fuente declarada y «pendiente-confirmar».

Reescritura decidida en T002 (specs/004-cita-marco/tasks.md → Notes).
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from . import alcance
from . import enunciado
from . import registro
from .util import now_iso, sha256_bytes, sha256_file, short_id

PRODUCTO = "S04 — La cita"
VERSION_ESQUEMA = "1"

ARCHIVO_ENTREGA = enunciado.ARCHIVO_JSON  # 03_hallazgos/enunciados_s03.json
ARCHIVO_JSON = "03_hallazgos/citas_s04.json"
ARCHIVO_FIRMA = "03_hallazgos/citas_s04.firma.json"
ARCHIVO_MD = "03_hallazgos/citas_s04.md"
PREFIJO_FICHA = "03_hallazgos/cita-"

# Marcos de la constitución (principio IV). Ningún otro se propone.
MARCO_ISO = "ISO-27001:2022"
MARCO_NIST = "NIST-CSF:2.0"
MARCO_CIS = "CIS-v8.1"
MARCO_APORTE = "aporte del auditor"
MARCOS = (MARCO_ISO, MARCO_NIST, MARCO_CIS, MARCO_APORTE)
MARCOS_CONSTITUCION = (MARCO_ISO, MARCO_NIST, MARCO_CIS)

CONFIRMADO = "confirmado"
PENDIENTE = "pendiente-confirmar"
ESTADOS_IDENTIFICADOR = (CONFIRMADO, PENDIENTE)
APROBACION = ("borrador", "revisado")  # «firmado» se deriva de una firma válida
CAMPOS_CORREGIBLES = ("marco", "control", "fundamento", "fuente")

MARCA_DESCARTADO = "descartado"                 # persistida
MARCA_RIESGO_NO_VIGENTE = "riesgo no vigente"   # persistida si la cita se conserva sin su riesgo
MARCA_ALTERADA = "evidencia alterada"           # calculada en verificar; no se persiste
MARCAS = (MARCA_DESCARTADO, MARCA_RIESGO_NO_VIGENTE, MARCA_ALTERADA)
EVENTOS = ("propuesta", "correccion", "correspondencia", "descarte", "restablecimiento",
           "revision", "firma_anulada")

# Claves exactas del contenido canónico (contracts/citas_s04.schema.json, additionalProperties: false).
CLAVES_CANONICAS = ("producto", "version_esquema", "entrega", "citas", "vacios",
                    "estado_aprobacion", "historial", "avisos")

NOTA_FIRMA = "Firmar la cita no abre la compuerta de autorización ni dictamina cumplimiento."
NOTA_CITA = ("Una correspondencia es una sugerencia explicada, no un dictamen de cumplimiento: no "
             "prueba incumplimiento y un marco mencionado no acredita cobertura.")
NOTA_VACIOS = ("Los vacíos heredados vienen de S03 como contexto: no generan cita ni acreditan "
               "cumplimiento.")
FUNDAMENTO_SIN_CANDIDATO = ("Ningún control del catálogo coincide con los términos del riesgo: el marco "
                            "y el identificador quedan para el auditor («pendiente-confirmar»).")
RESPONSABLE_HERRAMIENTA = "C4A (propuesta de la herramienta)"

_KNOWLEDGE = Path(__file__).resolve().parent / "knowledge"
_FUENTE_ISO = "platform/c4a/knowledge/iso27001_2022_anexo_a.json"
_FUENTE_ISO_SUBCONJUNTO = "platform/c4a/knowledge/controls_iso27001.json"
_FUENTE_NIST = "platform/c4a/knowledge/nist_csf_2_0.json"
_FUENTE_NIST_FUNCIONES = "platform/c4a/knowledge/normativas.json (NIST-CSF, funciones)"
_FUENTE_CIS = "platform/c4a/knowledge/controls_cis.json"


class CitaError(Exception):
    """Operación rechazada. `codigo` sigue contracts/cli-cita.md.

    1 regla de edición · 2 falta el producto anterior o un argumento · 3 huella que no
    corresponde · 4 la entrega de S03 cambió.
    """

    def __init__(self, mensaje: str, codigo: int = 1):
        super().__init__(mensaje)
        self.codigo = codigo


# --- Catálogos de la herramienta (principio IV: identificadores que constan) ---

# Palabras que aparecen en todo riesgo (el texto fijo del criterio de S03, los tipos y
# resultados de evidencia) y en muchos títulos de control: no deben decidir una correspondencia.
_STOPWORDS = frozenset((
    "ante bajo como contra desde durante entre hacia hasta para segun sobre tras "
    "unas unos este esta estos estas todo toda todos todas otro otra "
    "riesgo riesgos cita citas marco marcos control controles seguridad informacion gestion "
    "evidencia evidencias resultado resultados condicion consecuencia criterio cualitativo "
    "impacto falta origen herramienta propuesta enuncia corresponde activo activos "
    "documental tecnica tecnico observacion entrevista positivo negativo inconcluso"
).split())


def _terminos(texto: str) -> set:
    return {t for t in alcance._norm(texto or "").split() if len(t) >= 4 and t not in _STOPWORDS}


def _leer_knowledge(nombre: str) -> Dict[str, Any]:
    try:
        datos = json.loads((_KNOWLEDGE / nombre).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return datos if isinstance(datos, dict) else {}


def _controles(datos: Dict[str, Any]) -> List[Tuple[str, str, frozenset]]:
    """[(identificador, título, términos)] en el orden del catálogo, sin claves de nota. Los términos
    salen de `terminos` si existe; si no, del título en castellano (`titulo_es`) o del objetivo."""
    out = []
    for ident, v in datos.items():
        if str(ident).startswith("_") or not isinstance(v, dict):
            continue
        titulo = str(v.get("titulo_es") or v.get("titulo") or v.get("objetivo") or "")
        terminos = v.get("terminos")
        if isinstance(terminos, list):
            terminos = " ".join(str(t) for t in terminos)
        out.append((str(ident), titulo, frozenset(_terminos(terminos or titulo))))
    return out


def _controles_nist(datos: Dict[str, Any]) -> List[Tuple[str, str, frozenset]]:
    """Funciones (código y nombre), categorías y subcategorías del núcleo de NIST CSF 2.0 del
    catálogo de la plataforma. Sin términos en castellano: son confirmables, no se proponen solos."""
    out: List[Tuple[str, str, frozenset]] = []
    for cod, f in (datos.get("funciones") or {}).items():
        if not isinstance(f, dict):
            continue
        out.append((str(cod), str(f.get("nombre_es") or f.get("nombre") or cod), frozenset()))
        if f.get("nombre"):
            out.append((str(f["nombre"]), str(f.get("nombre_es") or f["nombre"]), frozenset()))
        for cat, c in (f.get("categorias") or {}).items():
            out.append((str(cat), str((c or {}).get("nombre") or cat), frozenset()))
            for sub in (c or {}).get("subcategorias") or []:
                out.append((str(sub), str(sub), frozenset()))
    return out


def _catalogos() -> List[Dict[str, Any]]:
    """Un catálogo por marco de la constitución, en el orden de MARCOS (desempate de FR-005).

    Reutiliza los catálogos de `platform/c4a/knowledge/` (sin red, principio V): Anexo A completo
    de ISO/IEC 27001:2022 (o el subconjunto anterior si falta), núcleo de NIST CSF 2.0 (o solo sus
    seis funciones si falta) y CIS Controls v8.1. Lo que no consta en ellos no se propone ni se confirma.
    """
    cats: List[Dict[str, Any]] = []
    iso = _leer_knowledge("iso27001_2022_anexo_a.json")
    if iso:
        cats.append({"marco": MARCO_ISO, "fuente": _FUENTE_ISO, "controles": _controles(iso), "aviso": None})
    else:
        cats.append({"marco": MARCO_ISO, "fuente": _FUENTE_ISO_SUBCONJUNTO,
                     "controles": _controles(_leer_knowledge("controls_iso27001.json")), "aviso": None})
    nist = _leer_knowledge("nist_csf_2_0.json")
    if nist.get("funciones"):
        cats.append({"marco": MARCO_NIST, "fuente": _FUENTE_NIST, "controles": _controles_nist(nist),
                     "aviso": None})
    else:
        funciones = (_leer_knowledge("normativas.json").get("NIST-CSF") or {}).get("funciones") or []
        cats.append({"marco": MARCO_NIST, "fuente": _FUENTE_NIST_FUNCIONES,
                     "controles": [(str(f), str(f), frozenset()) for f in funciones], "aviso": None})
    cis = _leer_knowledge("controls_cis.json")
    version = cis.get("_version")
    if version and version != "v8.1":
        cats.append({"marco": MARCO_CIS, "fuente": _FUENTE_CIS, "controles": [],
                     "aviso": (f"El catálogo CIS de la herramienta declara la versión {version}, no la v8.1: "
                               "sus identificadores no se proponen ni se confirman.")})
    else:
        cats.append({"marco": MARCO_CIS, "fuente": _FUENTE_CIS, "controles": _controles(cis), "aviso": None})
    return cats


def _estado_identificador(marco: Optional[str], control: Optional[str],
                          catalogos: List[Dict[str, Any]]) -> Tuple[str, Optional[str]]:
    """(estado, fuente del catálogo). Confirmado solo si el control consta en el catálogo de su marco."""
    if marco in MARCOS_CONSTITUCION and control:
        for cat in catalogos:
            if cat["marco"] == marco and any(c[0] == control for c in cat["controles"]):
                return CONFIRMADO, cat["fuente"]
    return PENDIENTE, None


# --- Rutas, lectura y escritura (FR-011) ------------------------------------

def _rutas(raiz) -> Dict[str, Path]:
    r = Path(raiz)
    return {"raiz": r, "json": r / ARCHIVO_JSON, "firma": r / ARCHIVO_FIRMA, "md": r / ARCHIVO_MD,
            "entrega": r / ARCHIVO_ENTREGA}


def cargar(raiz) -> Dict[str, Any]:
    """Lee el contenido canónico. Sin el producto, código 2."""
    ruta = _rutas(raiz)["json"]
    if not ruta.exists():
        raise CitaError(f"no existe {ARCHIVO_JSON}: ejecute primero «cita abrir»", 2)
    return json.loads(ruta.read_bytes().decode("utf-8"))


def _exigir(valor: Optional[str], nombre: str) -> str:
    v = (valor or "").strip()
    if not v:
        raise CitaError(f"falta {nombre}: es obligatorio")
    return v


def _texto_libre(valor: Optional[str], nombre: str, obligatorio: bool = True,
                 excluir: Tuple[str, ...] = ()) -> str:
    """Texto escrito por el auditor (FR-016): sin estados de cumplimiento, puertos, comandos ni
    credenciales; las direcciones de red se reemplazan con la remisión fija (`limpiar`)."""
    v = _exigir(valor, nombre) if obligatorio else (valor or "").strip()
    for clase, patron in registro._PROHIBIDOS:
        if clase not in excluir and patron.search(v):
            raise CitaError(f"{nombre} contiene {clase}: la cita no lo admite (FR-016)")
    return alcance.limpiar(v)


def id_cita(riesgo_id: str) -> str:
    """`C-` + 10 hex, derivado del riesgo (research D3): corregir no cambia el id."""
    return short_id("C", riesgo_id)


def _validar_forma(contenido: Dict[str, Any]) -> None:
    if sorted(contenido.keys()) != sorted(CLAVES_CANONICAS):
        faltan = sorted(set(CLAVES_CANONICAS) - set(contenido))
        sobran = sorted(set(contenido) - set(CLAVES_CANONICAS))
        raise CitaError(f"contenido no canónico (faltan {faltan or 'ninguna'}, sobran {sobran or 'ninguna'})")


def _escribir(raiz, contenido: Dict[str, Any]) -> None:
    _validar_forma(contenido)
    p = _rutas(raiz)
    p["json"].parent.mkdir(parents=True, exist_ok=True)
    p["json"].write_bytes(alcance.serializar(contenido))
    escribir_vista(raiz)


# --- Contexto de origen (FR-001, FR-002, FR-014, FR-015) --------------------

def _contexto(raiz) -> Tuple[Dict[str, Any], Dict[str, Any]]:
    """Exige la entrega de S03. Devuelve (bloque `entrega` del producto, entrega de S03)."""
    p = _rutas(raiz)
    if not p["entrega"].exists():
        raise CitaError(f"no existe {ARCHIVO_ENTREGA}: falta el producto anterior de S03; "
                        "ejecute primero «enunciado abrir»", 2)
    try:
        entrega = enunciado.entregar(raiz)
    except (enunciado.EnunciadoError, registro.RegistroError, ValueError, KeyError) as e:
        raise CitaError(f"no se puede leer la entrega de S03: {e}", 2)
    bloque = {"archivo": ARCHIVO_ENTREGA,
              "sha256": sha256_file(p["entrega"]),
              "entrega_sha256": sha256_bytes(alcance.serializar(entrega)),
              "firmado": bool(entrega["firmado"])}
    return bloque, entrega


def _entrega_cambio(raiz, contenido: Dict[str, Any]) -> bool:
    try:
        bloque, _ = _contexto(raiz)
    except CitaError:
        return True
    previo = contenido.get("entrega") or {}
    return (bloque["sha256"] != previo.get("sha256")
            or bloque["entrega_sha256"] != previo.get("entrega_sha256"))


def _cargar_vigente(raiz) -> Dict[str, Any]:
    contenido = cargar(raiz)
    if _entrega_cambio(raiz, contenido):
        raise CitaError("el enunciado de origen (S03) cambió desde que se abrió la cita: ejecute "
                        "«cita abrir» y revise antes de cambiar nada", 4)
    return contenido


# --- Propuesta y derivación (FR-003 a FR-005) -------------------------------

def _proponer(riesgo: Dict[str, Any], catalogos: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Una cita por riesgo (data-model → «Propuesta»): mayor número de términos coincidentes
    entre dominio + criterio + impacto y los términos de cada control; empate → orden del catálogo."""
    texto = " ".join([(riesgo.get("dominio") or {}).get("valor", ""), riesgo.get("criterio", ""),
                      riesgo.get("impacto", "")])
    terminos = _terminos(texto)
    mejor: Optional[Tuple[Dict[str, Any], Tuple[str, str, frozenset], set]] = None
    for cat in catalogos:
        for ctrl in cat["controles"]:
            comunes = terminos & ctrl[2]
            if comunes and (mejor is None or len(comunes) > len(mejor[2])):
                mejor = (cat, ctrl, comunes)
    if mejor is None:
        marco, control, fundamento = None, None, FUNDAMENTO_SIN_CANDIDATO
    else:
        cat, ctrl, comunes = mejor
        marco, control = cat["marco"], ctrl[0]
        fundamento = (f"Sugerencia explicada: los términos del riesgo «{', '.join(sorted(comunes))}» "
                      f"coinciden con el control {ctrl[0]} «{ctrl[1]}» de {cat['marco']} "
                      f"(fuente: {cat['fuente']}). No es un dictamen de cumplimiento.")
    estado, fuente = _estado_identificador(marco, control, catalogos)
    return {
        "id": id_cita(riesgo["id"]),
        "riesgo": {"id": riesgo["id"], "condicion": riesgo.get("condicion", "")},
        "marco": marco,
        "control": control,
        "identificador": {"estado": estado, "fuente": fuente},
        "fundamento": fundamento,
        "correspondencias_adicionales": [],
        "evidencias": [{k: x.get(k) for k in ("id", "tipo", "ubicacion_original", "copia",
                                              "sha256_original", "sha256_guardado")}
                       for x in riesgo.get("evidencias", [])],
        "estado_aprobacion": "borrador",
        "marcas": [],
        "correcciones": [],
    }


def _derivar(entrega: Dict[str, Any], historial: List[Dict[str, Any]], catalogos: List[Dict[str, Any]],
             previas: Optional[List[Dict[str, Any]]] = None) -> Tuple[List[Dict], List[Dict], List[str]]:
    """Una cita por riesgo vigente, con el historial reaplicado en orden. Las citas previas cuyo
    riesgo ya no está en la entrega se conservan con la marca «riesgo no vigente» (FR-007)."""
    avisos: List[str] = []
    citas: Dict[str, Dict[str, Any]] = {}
    for riesgo in entrega.get("enunciados", []):
        cid = id_cita(riesgo["id"])
        if cid in citas:  # entrega externa que repitió un riesgo: se toma el primero
            avisos.append(f"La entrega repite el riesgo {riesgo['id']}: se usa el primero.")
            continue
        citas[cid] = _proponer(riesgo, catalogos)
    fuente_auditor: Dict[str, str] = {}
    for ev in historial:
        c = citas.get(ev.get("cita"))
        if c is None:
            continue
        if ev["tipo"] == "correccion":
            if ev["campo"] == "fuente":
                fuente_auditor[c["id"]] = ev["nuevo"]
            else:
                c[ev["campo"]] = ev["nuevo"]
            c["correcciones"].append({"autor": ev["autor"], "fecha": ev["fecha"], "campo": ev["campo"],
                                      "anterior": ev["anterior"], "nuevo": ev["nuevo"], "motivo": ev["motivo"]})
        elif ev["tipo"] == "correspondencia":
            estado, fuente = _estado_identificador(ev["marco"], ev["control"], catalogos)
            c["correspondencias_adicionales"].append({
                "marco": ev["marco"], "marco_declarado": ev.get("marco_declarado"), "control": ev["control"],
                "identificador": {"estado": estado, "fuente": ev.get("fuente") or fuente},
                "fundamento": ev["fundamento"], "motivo": ev["motivo"], "autor": ev["autor"],
                "fecha": ev["fecha"]})
        elif ev["tipo"] == "descarte":
            if MARCA_DESCARTADO not in c["marcas"]:
                c["marcas"].append(MARCA_DESCARTADO)
        elif ev["tipo"] == "restablecimiento":
            c["marcas"] = [m for m in c["marcas"] if m != MARCA_DESCARTADO]
        else:
            continue
        c["estado_aprobacion"] = "revisado"
    for c in citas.values():
        estado, fuente = _estado_identificador(c["marco"], c["control"], catalogos)
        c["identificador"] = {"estado": estado, "fuente": fuente_auditor.get(c["id"]) or fuente}
    for p in previas or []:
        if p["id"] not in citas:
            conservada = json.loads(json.dumps(p))
            if MARCA_RIESGO_NO_VIGENTE not in conservada["marcas"]:
                conservada["marcas"].append(MARCA_RIESGO_NO_VIGENTE)
            citas[p["id"]] = conservada
    vacios = [{"id": v["id"], "activo": v.get("activo"), "dominio": v.get("dominio"), "motivo": v.get("motivo"),
               "resultado": v.get("resultado"), "marcas": list(v.get("marcas") or [])}
              for v in entrega.get("vacios", [])]
    return sorted(citas.values(), key=lambda c: (c["riesgo"]["id"], c["id"])), vacios, avisos


def _avisos_origen(raiz, entrega: Dict[str, Any], catalogos: List[Dict[str, Any]]) -> List[str]:
    """Avisos que no bloquean (T013): firmas de origen, catálogos y riesgos marcados en S03 (FR-003)."""
    avisos: List[str] = []
    if not entrega.get("firmado"):
        avisos.append("La cita se basa en un enunciado no firmado.")
    if not (entrega.get("origen") or {}).get("firmado", True):
        avisos.append("El enunciado de origen se basa en un registro no firmado.")
    avisos.extend(c["aviso"] for c in catalogos if c["aviso"])
    if not any(c["marco"] == MARCO_ISO and c["controles"] for c in catalogos):
        avisos.append("La herramienta no tiene catálogo ISO/IEC 27001:2022: sus identificadores quedan "
                      "«pendiente-confirmar».")
    try:
        todos = enunciado.cargar(raiz)["enunciados"]
        v = enunciado.verificar(raiz)
    except (enunciado.EnunciadoError, registro.RegistroError, ValueError, KeyError):
        return avisos
    vigentes = {r["id"] for r in entrega.get("enunciados", [])}
    for e in sorted(todos, key=lambda x: x["id"]):
        if e["id"] in vigentes:
            continue
        marcas = ([enunciado.MARCA_DESCARTADO] if enunciado.MARCA_DESCARTADO in e.get("marcas", []) else []) \
            + ([enunciado.MARCA_ALTERADA] if e["id"] in v.get("evidencias_alteradas", []) else []) \
            + ([enunciado.MARCA_HECHO_NO_VIGENTE] if e["id"] in v.get("hechos_no_vigentes", []) else [])
        avisos.append(f"El riesgo {e['id']} no genera cita vigente (S03: "
                      f"{', '.join(marcas) or 'fuera de la entrega'}).")
    return avisos


def _estado(historial: List[Dict[str, Any]]) -> str:
    estado = "borrador"
    for ev in historial:
        if ev["tipo"] in ("correccion", "correspondencia", "descarte", "restablecimiento", "revision"):
            estado = "revisado"
    return estado


def _componer(bloque, citas, vacios, historial, avisos) -> Dict[str, Any]:
    return {"producto": PRODUCTO, "version_esquema": VERSION_ESQUEMA, "entrega": bloque,
            "citas": citas, "vacios": vacios, "estado_aprobacion": _estado(historial),
            "historial": historial, "avisos": avisos}


def _anular_firma(raiz, historial: List[Dict[str, Any]], autor: str, fecha: str) -> None:
    """Si hay firma, la elimina y deja constancia en el historial (FR-008)."""
    ruta = _rutas(raiz)["firma"]
    if ruta.exists():
        ruta.unlink()
        historial.append({"tipo": "firma_anulada", "autor": autor, "fecha": fecha,
                          "motivo": "Cambio posterior a la firma: se exige una nueva firma."})


def _guardar(raiz, contenido: Dict[str, Any], evento: Dict[str, Any]) -> Dict[str, Any]:
    """Único punto de escritura de las acciones del auditor: agrega el evento, anula una firma
    previa, rederiva y escribe."""
    if evento.get("tipo") not in EVENTOS:
        raise CitaError(f"evento no válido: {evento.get('tipo')}")
    historial = list(contenido["historial"]) + [evento]
    _anular_firma(raiz, historial, evento["autor"], evento["fecha"])
    bloque, entrega = _contexto(raiz)
    catalogos = _catalogos()
    citas, vacios, avisos_deriv = _derivar(entrega, historial, catalogos, contenido["citas"])
    avisos = _avisos_origen(raiz, entrega, catalogos) + avisos_deriv
    nuevo = _componer(bloque, citas, vacios, historial, avisos)
    _escribir(raiz, nuevo)
    return nuevo


# --- Abrir (US1, FR-001 a FR-005, FR-014) -----------------------------------

def abrir(raiz, fecha: Optional[str] = None) -> Dict[str, Any]:
    """Propone una cita por riesgo vigente. `fecha` solo se usa en el historial (determinismo)."""
    p = _rutas(raiz)
    bloque, entrega = _contexto(raiz)
    previo = cargar(raiz) if p["json"].exists() else None
    avisos: List[str] = []
    if previo is None:
        historial: List[Dict[str, Any]] = [{
            "tipo": "propuesta", "autor": RESPONSABLE_HERRAMIENTA, "fecha": fecha or now_iso(),
            "motivo": "Propuesta de citas a partir de la entrega vigente de S03."}]
    else:
        historial = list(previo["historial"])
        anterior = previo.get("entrega") or {}
        if (anterior.get("sha256"), anterior.get("entrega_sha256")) != (bloque["sha256"], bloque["entrega_sha256"]):
            avisos.append("Cambió el enunciado de origen (S03) desde la versión anterior de la cita.")
    catalogos = _catalogos()
    citas, vacios, avisos_deriv = _derivar(entrega, historial, catalogos, previo["citas"] if previo else [])
    if previo is not None:
        antes = {c["id"]: c for c in previo["citas"]}
        for c in citas:
            a = antes.get(c["id"])
            if (a and (a.get("identificador") or {}).get("estado") == CONFIRMADO
                    and c["identificador"]["estado"] == PENDIENTE
                    and _estado_identificador(a.get("marco"), a.get("control"), catalogos)[0] != CONFIRMADO):
                avisos.append(f"El identificador {a.get('control')} ({a.get('marco')}) de la cita {c['id']} dejó "
                              "de constar en el catálogo de la herramienta: la cita queda «pendiente-confirmar».")
                # Edge case de la spec: el cambio queda anotado en el historial, como evento de la
                # herramienta (no cuenta como revisión del auditor).
                historial.append({"tipo": "propuesta", "autor": RESPONSABLE_HERRAMIENTA, "fecha": fecha or now_iso(),
                                  "cita": c["id"], "campo": "identificador",
                                  "anterior": f"{a.get('marco')} {a.get('control')} ({CONFIRMADO})",
                                  "nuevo": PENDIENTE,
                                  "motivo": "El identificador dejó de constar en el catálogo de la herramienta."})
    avisos += _avisos_origen(raiz, entrega, catalogos) + avisos_deriv
    contenido = _componer(bloque, citas, vacios, historial, avisos)
    if previo is not None and estado_efectivo(raiz) == "firmado" \
            and alcance.serializar(contenido) != p["json"].read_bytes():
        raise CitaError("La cita está firmada y el enunciado de origen cambió. No se actualiza sola: "
                        "revise y vuelva a firmar a partir de un cambio explícito.", 4)
    _escribir(raiz, contenido)
    return contenido


# --- Corregir, agregar, descartar, restablecer, revisar, firmar (US2, US3) --

def _cita(contenido: Dict[str, Any], cita: str) -> Dict[str, Any]:
    c = next((x for x in contenido["citas"] if x["id"] == cita), None)
    if c is None:
        raise CitaError(f"no existe la cita {cita}")
    return c


def _cita_editable(contenido: Dict[str, Any], cita: str) -> Dict[str, Any]:
    c = _cita(contenido, cita)
    if MARCA_RIESGO_NO_VIGENTE in c["marcas"]:
        raise CitaError(f"la cita {cita} se conserva sin su riesgo de origen (riesgo no vigente): "
                        "no se edita")
    return c


def corregir(raiz, cita: str, campo: str, valor: str, motivo: str, autor: str,
             fecha: Optional[str] = None) -> Dict[str, Any]:
    """Corrige marco, control, fundamento o fuente con motivo (FR-007, FR-016). `control` con el
    valor «pendiente-confirmar» deja el identificador sin control."""
    motivo = _texto_libre(motivo, "el motivo")
    autor = alcance.limpiar(_exigir(autor, "el autor"))
    if campo not in CAMPOS_CORREGIBLES:
        raise CitaError(f"campo no corregible: {campo} (use {', '.join(CAMPOS_CORREGIBLES)})")
    if campo == "marco":
        nuevo = _exigir(valor, "el valor nuevo")
        if nuevo not in MARCOS:
            raise CitaError(f"marco no válido: {alcance.limpiar(nuevo)} (use {', '.join(MARCOS)}); un marco "
                            f"fuera de la constitución se registra como «{MARCO_APORTE}» con su fuente declarada")
    elif campo == "control":
        nuevo = _texto_libre(valor, "el valor nuevo")
        nuevo = None if nuevo == PENDIENTE else nuevo
    else:
        nuevo = _texto_libre(valor, "el valor nuevo")
    contenido = _cargar_vigente(raiz)
    c = _cita_editable(contenido, cita)
    anterior = c["identificador"]["fuente"] if campo == "fuente" else c[campo]
    ev = {"tipo": "correccion", "autor": autor, "fecha": fecha or now_iso(), "cita": cita,
          "campo": campo, "anterior": anterior, "nuevo": nuevo, "motivo": motivo}
    return _cita(_guardar(raiz, contenido, ev), cita)


def agregar(raiz, cita: str, marco: str, control: str, fundamento: str, motivo: str, autor: str,
            fecha: Optional[str] = None, fuente: Optional[str] = None) -> Dict[str, Any]:
    """Correspondencia adicional del auditor. Un marco fuera de la constitución se registra como
    «aporte del auditor», con el nombre que escribió y estado «pendiente-confirmar»."""
    motivo = _texto_libre(motivo, "el motivo")
    autor = alcance.limpiar(_exigir(autor, "el autor"))
    marco_in = _exigir(marco, "el marco")
    if marco_in in MARCOS:
        marco_v, declarado = marco_in, None
    else:
        marco_v = MARCO_APORTE
        declarado = _texto_libre(marco_in, "el marco", excluir=("un número de puerto",))
    control_v = _texto_libre(control, "el control")
    control_v = None if control_v == PENDIENTE else control_v
    fundamento_v = _texto_libre(fundamento, "el fundamento")
    fuente_v = _texto_libre(fuente, "la fuente", obligatorio=False) or None
    contenido = _cargar_vigente(raiz)
    _cita_editable(contenido, cita)
    ev = {"tipo": "correspondencia", "autor": autor, "fecha": fecha or now_iso(), "cita": cita,
          "marco": marco_v, "marco_declarado": declarado, "control": control_v,
          "fundamento": fundamento_v, "fuente": fuente_v, "motivo": motivo}
    return _cita(_guardar(raiz, contenido, ev), cita)


def _marcar(raiz, tipo: str, cita: str, motivo: str, autor: str, fecha: Optional[str]) -> Dict[str, Any]:
    motivo = _texto_libre(motivo, "el motivo")
    autor = alcance.limpiar(_exigir(autor, "el autor"))
    contenido = _cargar_vigente(raiz)
    c = _cita_editable(contenido, cita)
    descartado = MARCA_DESCARTADO in c["marcas"]
    if tipo == "descarte" and descartado:
        raise CitaError(f"la cita {cita} ya está descartada")
    if tipo == "restablecimiento" and not descartado:
        raise CitaError(f"la cita {cita} no está descartada: no hay nada que restablecer")
    ev = {"tipo": tipo, "autor": autor, "fecha": fecha or now_iso(), "cita": cita,
          "anterior": "descartado" if descartado else "vigente",
          "nuevo": "vigente" if descartado else "descartado", "motivo": motivo}
    return _cita(_guardar(raiz, contenido, ev), cita)


def descartar(raiz, cita: str, motivo: str, autor: str, fecha: Optional[str] = None) -> Dict[str, Any]:
    return _marcar(raiz, "descarte", cita, motivo, autor, fecha)


def restablecer(raiz, cita: str, motivo: str, autor: str, fecha: Optional[str] = None) -> Dict[str, Any]:
    return _marcar(raiz, "restablecimiento", cita, motivo, autor, fecha)


def revisar(raiz, autor: str, motivo: str, fecha: Optional[str] = None) -> Dict[str, Any]:
    motivo = _texto_libre(motivo, "el motivo")
    autor = alcance.limpiar(_exigir(autor, "el autor"))
    contenido = _cargar_vigente(raiz)
    return _guardar(raiz, contenido, {"tipo": "revision", "autor": autor,
                                      "fecha": fecha or now_iso(), "motivo": motivo})


def _vigentes(contenido: Dict[str, Any]) -> List[Dict[str, Any]]:
    return [c for c in contenido["citas"]
            if MARCA_DESCARTADO not in c["marcas"] and MARCA_RIESGO_NO_VIGENTE not in c["marcas"]]


def firmar(raiz, firmante: str, motivo: str, fecha: Optional[str] = None) -> Dict[str, Any]:
    """Única vía a «firmado» (FR-008). Exige producto «revisado», marco en cada cita vigente y
    fuente declarada en cada «aporte del auditor». El identificador puede quedar pendiente."""
    firmante = alcance.limpiar(_exigir(firmante, "el nombre del firmante"))
    motivo = _texto_libre(motivo, "la justificación de la firma")
    contenido = _cargar_vigente(raiz)
    if contenido["estado_aprobacion"] != "revisado":
        raise CitaError("solo se firma una cita «revisada»: registre una corrección o una revisión")
    sin_marco = [c["id"] for c in _vigentes(contenido) if not c["marco"]]
    if sin_marco:
        raise CitaError("no se puede firmar: falta el marco en " + ", ".join(sin_marco))
    sin_fuente = [c["id"] for c in _vigentes(contenido)
                  if c["marco"] == MARCO_APORTE and not c["identificador"]["fuente"]]
    if sin_fuente:
        raise CitaError(f"no se puede firmar: marco «{MARCO_APORTE}» sin fuente declarada en "
                        + ", ".join(sin_fuente))
    p = _rutas(raiz)
    firma = {"archivo": ARCHIVO_JSON, "sha256": sha256_file(p["json"]), "firmante": firmante,
             "fecha": fecha or now_iso(), "motivo": motivo,
             "citas_al_firmar": len(contenido["citas"]),
             "pendientes_al_firmar": sum(1 for c in contenido["citas"] if c["identificador"]["estado"] == PENDIENTE),
             "nota": NOTA_FIRMA}
    p["firma"].write_bytes(alcance.serializar(firma))
    escribir_vista(raiz)
    return firma


# --- Verificar y entregar (US4, FR-009, FR-013) ------------------------------

def verificar(raiz) -> Dict[str, Any]:
    """Recalcula la huella del producto contra la firma, la de la entrega de S03 contra la
    registrada y la de cada evidencia citada contra su copia (o su original si no hay copia).
    `codigo`: 0 íntegro · 3 huella o evidencia que no corresponde · 4 la entrega de S03 cambió."""
    p = _rutas(raiz)
    if not p["json"].exists():
        raise CitaError(f"no existe {ARCHIVO_JSON}", 2)
    actual = sha256_file(p["json"])
    r: Dict[str, Any] = {"sha256_actual": actual, "sha256_firmado": None, "huella_ok": None,
                         "entrega_ok": False, "evidencias_alteradas": [], "evidencias_alteradas_ids": [],
                         "riesgos_no_vigentes": [], "identificadores_sin_base": []}
    try:
        contenido = cargar(raiz)
        _validar_forma(contenido)
    except (ValueError, CitaError):
        r.update(estado="revisado (json ilegible)", estado_informado="revisado (json ilegible)",
                 integro=False, codigo=3)
        return r
    alteradas, ids = registro._evidencias_alteradas(raiz, {"entradas": contenido["citas"]})
    r["evidencias_alteradas"], r["evidencias_alteradas_ids"] = alteradas, ids
    try:
        bloque, entrega = _contexto(raiz)
        r["entrega_ok"] = (bloque["sha256"] == contenido["entrega"].get("sha256")
                           and bloque["entrega_sha256"] == contenido["entrega"].get("entrega_sha256"))
        vigentes = {x["id"] for x in entrega.get("enunciados", [])}
    except CitaError:
        vigentes = set()
    r["riesgos_no_vigentes"] = [c["id"] for c in contenido["citas"]
                                if c["riesgo"]["id"] not in vigentes or MARCA_RIESGO_NO_VIGENTE in c["marcas"]]
    catalogos = _catalogos()
    r["identificadores_sin_base"] = [c["id"] for c in contenido["citas"]
                                     if c["identificador"]["estado"] == CONFIRMADO
                                     and _estado_identificador(c["marco"], c["control"], catalogos)[0] != CONFIRMADO]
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
                     motivo=firma.get("motivo"), citas_al_firmar=firma.get("citas_al_firmar"),
                     pendientes_al_firmar=firma.get("pendientes_al_firmar"))
        else:
            r["estado"] = "revisado (la firma no corresponde a los bytes guardados)"
    partes = []
    if alteradas:
        partes.append(MARCA_ALTERADA)
    if r["riesgos_no_vigentes"]:
        partes.append(MARCA_RIESGO_NO_VIGENTE)
    if not r["entrega_ok"]:
        partes.append("enunciado de origen cambiado")
    if r["estado"] == "firmado" and partes:
        r["estado_informado"] = "firmado con " + " y con ".join(partes)
    else:
        r["estado_informado"] = r["estado"]
    r["integro"] = not partes and not r["estado"].startswith("revisado")
    if alteradas or r["huella_ok"] is False:
        r["codigo"] = 3
    elif not r["entrega_ok"] or r["riesgos_no_vigentes"]:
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


CAMPOS_ENTREGA = ("id", "riesgo", "marco", "control", "identificador", "fundamento",
                  "correspondencias_adicionales", "evidencias", "marcas")


def entregar(raiz) -> Dict[str, Any]:
    """Lo que recibe S05 (FR-013): solo las citas vigentes —no descartadas, con riesgo vigente y
    sin evidencia alterada—, los vacíos heredados y si el producto está firmado."""
    contenido = cargar(raiz)
    v = verificar(raiz)
    excluidas = set(v["evidencias_alteradas"]) | set(v["riesgos_no_vigentes"])
    salida = [{k: c[k] for k in CAMPOS_ENTREGA} for c in contenido["citas"]
              if MARCA_DESCARTADO not in c["marcas"] and c["id"] not in excluidas]
    return {"producto": PRODUCTO, "firmado": v["estado"] == "firmado", "estado": v["estado_informado"],
            "entrega": contenido["entrega"], "citas": salida, "vacios": contenido["vacios"],
            "pendientes": sum(1 for c in salida if c["identificador"]["estado"] == PENDIENTE)}


# --- Vista legible y fichas (FR-002, FR-011, FR-012, principio VIII) --------

def _celda(t: Any) -> str:
    return str(t if t not in (None, "") else "—").replace("|", "\\|").replace("\n", " ")


def _control_txt(c: Dict[str, Any]) -> str:
    return c["control"] or PENDIENTE


def _marco_txt(marco: Optional[str]) -> str:
    return marco or "— (sin marco: lo completa el auditor)"


def _ficha(c: Dict[str, Any]) -> str:
    adicionales = "\n".join(
        f"- {_marco_txt(x['marco'])}" + (f" ({x['marco_declarado']})" if x.get("marco_declarado") else "")
        + f" · `{x['control'] or PENDIENTE}` ({x['identificador']['estado']}; fuente: "
        f"{x['identificador']['fuente'] or '—'}) · {x['fundamento']} · motivo: {x['motivo']} "
        f"({x['autor']}, {x['fecha']})" for x in c["correspondencias_adicionales"]) \
        or "Sin correspondencias adicionales."
    evidencias = "\n".join(
        f"- `{x['id']}` · {x['tipo']} · "
        + (f"{x['copia']}" if x.get("copia") else f"{x['ubicacion_original']} (referencia sin copia: no se usa "
                                                   "como prueba)")
        + f" · `{x.get('sha256_guardado') or x.get('sha256_original')}`" for x in c["evidencias"]) or "- —"
    correcciones = "\n".join(
        f"- {x['fecha']} · {x['autor']} · {x['campo']}: «{x['anterior'] if x['anterior'] is not None else '—'}» → "
        f"«{x['nuevo'] if x['nuevo'] is not None else PENDIENTE}» · {x['motivo']}" for x in c["correcciones"]) \
        or "Sin correcciones."
    return f"""# Cita {c['id']}

> Producto de la herramienta C4A (S04 — La cita). La herramienta propone; el auditor corrige y firma.
> {NOTA_CITA}

- **Riesgo de origen**: `{c['riesgo']['id']}` — {c['riesgo']['condicion']}
- **Marco**: {_marco_txt(c['marco'])}
- **Identificador de control**: `{_control_txt(c)}` ({c['identificador']['estado']})
- **Fuente del identificador**: {c['identificador']['fuente'] or '— (no consta)'}
- **Estado de aprobación**: {c['estado_aprobacion']}
- **Marcas**: {', '.join(c['marcas']) or 'ninguna'}

## Fundamento de la correspondencia

{c['fundamento']}

## Correspondencias adicionales ({len(c['correspondencias_adicionales'])})

{adicionales}

## Evidencias citadas (tipo · ubicación · huella)

{evidencias}

## Correcciones ({len(c['correcciones'])})

{correcciones}
"""


def vista(raiz) -> str:
    contenido = cargar(raiz)
    v = verificar(raiz)
    estado = ("firmado" if v["estado"] == "firmado" else
              "revisado" if v["estado"].startswith("revisado") else contenido["estado_aprobacion"])
    entrega = contenido["entrega"]
    alteradas = set(v["evidencias_alteradas"])
    no_vigentes = set(v["riesgos_no_vigentes"])
    citas = contenido["citas"]
    pendientes = [c for c in citas if c["identificador"]["estado"] == PENDIENTE]
    descartadas = [c for c in citas if MARCA_DESCARTADO in c["marcas"]]
    L = [f"# La cita (S04) — {v['estado_informado'] if estado == 'firmado' else estado}", "",
         "> Producto de la herramienta C4A. La herramienta propone; el auditor corrige y firma.",
         f"> {NOTA_CITA}", "",
         f"- **Estado de aprobación**: {estado}",
         f"- **Huella SHA-256 de `{ARCHIVO_JSON}`**: `{v['sha256_actual']}`"]
    if v["estado"] == "firmado":
        L.append(f"- **Firma**: {v['firmante']}, {v['fecha']} (verificada contra los bytes guardados). "
                 f"Justificación: {v.get('motivo') or '—'}")
    elif v["sha256_firmado"]:
        L.append("- **Firma**: la huella firmada no corresponde al archivo guardado")
    else:
        L.append("- **Firma**: sin firma")
    L += [f"- **Entrega de origen (S03)**: `{entrega['archivo']}` · huella del archivo `{entrega['sha256']}` · "
          f"huella de la entrega `{entrega['entrega_sha256']}` · "
          + ("enunciado firmado" if entrega["firmado"] else "**enunciado no firmado**"),
          f"- **Resumen**: {len(citas)} citas · {len(pendientes)} citas pendientes de confirmar · "
          f"{len(descartadas)} descartadas · {len(contenido['vacios'])} vacíos heredados.",
          "", NOTA_VACIOS, "",
          f"## Identificadores pendientes de confirmar ({len(pendientes)})", ""]
    if pendientes:
        L += ["| Cita | Riesgo | Marco | Control | Fuente declarada |", "|---|---|---|---|---|"]
        for c in pendientes:
            L.append(f"| `{c['id']}` | `{c['riesgo']['id']}` | {_celda(c['marco'])} | {_celda(c['control'])} | "
                     f"{_celda(c['identificador']['fuente'])} |")
    else:
        L.append("Ninguno.")
    L += ["", f"## Citas ({len(citas)})", ""]
    if citas:
        L += ["| Id | Riesgo | Condición | Marco | Control | Estado id. | Fundamento | Evidencias | Marcas |",
              "|---|---|---|---|---|---|---|---|---|"]
        for c in citas:
            marcas = list(c["marcas"]) + ([MARCA_ALTERADA] if c["id"] in alteradas else []) \
                + ([MARCA_RIESGO_NO_VIGENTE] if c["id"] in no_vigentes and MARCA_RIESGO_NO_VIGENTE not in c["marcas"] else [])
            evs = "<br>".join(f"`{x['id']}` · {x['tipo']}" for x in c["evidencias"])
            L.append(f"| `{c['id']}` | `{c['riesgo']['id']}` | {_celda(c['riesgo']['condicion'])} | "
                     f"{_celda(c['marco'])} | `{_control_txt(c)}` | {c['identificador']['estado']} | "
                     f"{_celda(c['fundamento'])} | {evs or '—'} | {_celda(', '.join(marcas))} |")
    else:
        L.append("Ninguna cita: la entrega de S03 no trae riesgos vigentes. Los vacíos heredados se listan "
                 "abajo como contexto.")
    L += ["", f"## Vacíos heredados de S03 ({len(contenido['vacios'])})", ""]
    if contenido["vacios"]:
        L += ["| Id | Activo | Dominio | Motivo | Marcas |", "|---|---|---|---|---|"]
        for e in contenido["vacios"]:
            L.append(f"| `{e['id']}` | {_celda(e['activo'])} | {_celda((e.get('dominio') or {}).get('valor'))} | "
                     f"{_celda(e['motivo'])} | {_celda(', '.join(e.get('marcas') or []))} |")
    else:
        L.append("Ninguno.")
    L += ["", f"## Historial ({len(contenido['historial'])})", ""]
    L += ["| Fecha | Tipo | Autor | Cita | Campo | Anterior | Nuevo | Motivo |",
          "|---|---|---|---|---|---|---|---|"]
    for e in contenido["historial"]:
        nuevo = e.get("nuevo")
        if e["tipo"] == "correspondencia":
            nuevo = f"{e.get('marco')} · {e.get('control') or PENDIENTE}"
        L.append(f"| {e['fecha']} | {e['tipo']} | {_celda(e['autor'])} | {_celda(e.get('cita'))} | "
                 f"{_celda(e.get('campo'))} | {_celda(e.get('anterior'))} | {_celda(nuevo)} | "
                 f"{_celda(e.get('motivo'))} |")
    if contenido["avisos"]:
        L += ["", "## Avisos", ""] + [f"- {a}" for a in contenido["avisos"]]
    L += ["", NOTA_FIRMA]
    return "\n".join(L) + "\n"


def escribir_vista(raiz) -> Path:
    p = _rutas(raiz)
    p["md"].write_bytes(vista(raiz).encode("utf-8"))
    for c in cargar(raiz)["citas"]:
        (p["raiz"] / f"{PREFIJO_FICHA}{c['id']}.md").write_bytes(_ficha(c).encode("utf-8"))
    return p["md"]
