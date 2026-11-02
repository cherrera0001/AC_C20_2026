"""S07 — El encargo: el mismo trabajo escrito para que una herramienta lo repita.

La herramienta ABRE el encargo a partir de la cadena completa de entregas S01–S06 y
PROPONE el trabajo como pasos repetibles: fijar el alcance, verificar cada dominio con el
tipo de evidencia esperada, enunciar, citar, perfilar y listar. Los vacíos heredados de S03
se escriben como CONDICIONES de la repetición, con su motivo (FR-004). El encargo no lleva
firma de aprobación (la guía S07 es «sin firmar»): lleva AUTORÍA registrada, historial y una
HUELLA DE INTEGRIDAD de los bytes guardados (JSON, vista y fichas). El encargo MUST NOT
contener comandos, direcciones de red, puertos, credenciales ni procedimientos de explotación
(principio V): nombra el tipo de evidencia y el dominio. Y no abre la compuerta ni la
transporta: la corrida que repite verifica `scope/autorizacion.md` por sí misma (FR-014).

Archivos que produce (FR-010), todos en `01_plan/`:
  - encargo_s07.json              contenido canónico
  - encargo_s07.integridad.json   huellas SHA-256 de los bytes guardados + autoría (no es firma)
  - encargo_s07.md                vista legible para una herramienta ajena y un tercero
  - encargo-<id>.md               una ficha legible por paso (FR-011)

Contrato: specs/007-encargo/contracts/cli-encargo.md y data-model.md. Reglas de diseño (misma
forma que S03–S06): el historial es la fuente, ningún paso se borra (FR-007) y el resultado
es determinista (FR-009).
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from . import alcance
from . import cita
from . import enunciado
from . import lista
from . import perfil
from . import registro
from .util import now_iso, sha256_file, short_id

PRODUCTO = "S07 — El encargo"
VERSION_ESQUEMA = "1"

APROBACION = ("borrador", "revisado")  # no hay «firmado»: el encargo es trabajo, no dictamen
CAMPOS_CORREGIBLES = ("descripcion", "entrada", "salida_esperada")
EVENTOS = ("propuesta", "correccion", "alta", "condicion", "exclusion", "inclusion", "revision",
           "actualizacion_origen")

REPETIBLE = "inmediata"
CONDICIONADA = "condicionada"
NO_REPETIBLE = "no repetible"

MARCA_RETIRADO = "origen retirado"    # persistida: el origen del paso ya no consta
MARCA_ALTERADO = "origen alterado"    # calculada al verificar; solo en la entrega

EVIDENCIA_DOCUMENTAL = "documental"
EVIDENCIA_TECNICA = "técnica, solo con la compuerta vigente"
MOTIVO_ALCANCE_PENDIENTE = registro.MARCA_PENDIENTE  # «alcance pendiente»

NOTA_COMPUERTA = ("Este encargo no abre ni transporta la autorización: la corrida que repite "
                  "verifica scope/autorizacion.md firmada y con ventana vigente antes de "
                  "cualquier paso técnico.")
NOTA_ENCARGO = ("El encargo describe trabajo para repetir, sin firmar: no es una evaluación "
                "hecha ni un dictamen.")
NOTA_CONDICION = ("Una condición es trabajo pendiente para la corrida que repite: no es una "
                  "verificación hecha.")

ARCHIVO_JSON = "01_plan/encargo_s07.json"
ARCHIVO_MD = "01_plan/encargo_s07.md"
ARCHIVO_INTEGRIDAD = "01_plan/encargo_s07.integridad.json"
PREFIJO_FICHA = "01_plan/encargo-"
RESPONSABLE_HERRAMIENTA = "C4A (propuesta de la herramienta)"

_MODULOS = (("S01", alcance, alcance.ARCHIVO_JSON), ("S02", registro, registro.ARCHIVO_JSON),
            ("S03", enunciado, enunciado.ARCHIVO_JSON), ("S04", cita, cita.ARCHIVO_JSON),
            ("S05", perfil, perfil.ARCHIVO_JSON), ("S06", lista, lista.ARCHIVO_JSON))

# Texto de la condición según el motivo heredado (research D3). Nombra el trabajo pendiente,
# nunca un procedimiento; no presenta la condición como verificación hecha.
_TEXTO_CONDICION = {
    registro.MOTIVO_COMPUERTA: ("Verificar este dominio cuando la autorización esté firmada y "
                                "vigente en la corrida que repite"),
    registro.MOTIVO_DOCUMENTAL: ("Solicitar la evidencia documental del dominio, con origen "
                                 "declarado; no se acredita con una prueba técnica"),
    registro.MOTIVO_SIN_EVIDENCIA: "Verificar cuando conste evidencia admisible para este dominio",
    MOTIVO_ALCANCE_PENDIENTE: "Confirmar el dominio en el alcance antes de verificarlo",
}


class EncargoError(Exception):
    """Operación rechazada. `codigo`: 1 regla, 2 falta un producto, 3 integridad, 4 origen cambió."""

    def __init__(self, mensaje: str, codigo: int = 1):
        super().__init__(mensaje)
        self.codigo = codigo


# --- Rutas, lectura y filtros ------------------------------------------------

def _rutas(raiz) -> Dict[str, Path]:
    r = Path(raiz)
    return {"raiz": r, "json": r / ARCHIVO_JSON, "md": r / ARCHIVO_MD,
            "integridad": r / ARCHIVO_INTEGRIDAD}


def cargar(raiz) -> Dict[str, Any]:
    ruta = _rutas(raiz)["json"]
    if not ruta.exists():
        raise EncargoError(f"no existe {ARCHIVO_JSON}: ejecute primero «encargo abrir»", 2)
    return json.loads(ruta.read_bytes().decode("utf-8"))


def _exigir(valor: Optional[str], nombre: str) -> str:
    v = (valor or "").strip()
    if not v:
        raise EncargoError(f"falta {nombre}: es obligatorio")
    return v


def _texto_libre(valor: Optional[str], nombre: str, obligatorio: bool = True) -> str:
    """Mismo filtro que S02 (FR-005): rechaza estados de cumplimiento, puertos, formas de
    comando y de credencial; las direcciones de red se reemplazan con la remisión fija."""
    v = _exigir(valor, nombre) if obligatorio else (valor or "").strip()
    for clase, patron in registro._PROHIBIDOS:
        if patron.search(v):
            raise EncargoError(f"{nombre} contiene {clase}: el encargo no lo admite (FR-005)")
    return alcance.limpiar(v)


# --- Cadena de entregas S01–S06 (FR-001, FR-002) ----------------------------

def _cadena(raiz) -> Dict[str, Any]:
    """Archivo, huella y estado de firma de cada entrega. Si falta alguna: código 2."""
    r = Path(raiz)
    cadena: Dict[str, Any] = {}
    faltan: List[str] = []
    for sprint, modulo, archivo in _MODULOS:
        ruta = r / archivo
        if not ruta.exists():
            faltan.append(archivo)
            continue
        try:
            estado = modulo.estado_efectivo(raiz)
        except Exception:  # un sprint ilegible no impide declarar su huella
            estado = "desconocido"
        cadena[sprint] = {"archivo": archivo, "sha256": sha256_file(ruta), "estado": estado,
                          "firmado": estado == "firmado"}
    if faltan:
        raise EncargoError("falta el producto anterior de la cadena S01–S06: "
                           + ", ".join(faltan), 2)
    return cadena


def _entregas() -> Dict[str, Any]:
    """Funciones de entrega de cada sprint, para derivar los pasos."""
    return {"S02": registro.entregar, "S03": enunciado.entregar, "S04": cita.entregar,
            "S05": perfil.entregar, "S06": lista.entregar}


def _sprints_cambiados(cadena: Dict[str, Any], contenido: Dict[str, Any]) -> List[str]:
    return [s for s in sorted(cadena)
            if (contenido.get("cadena", {}).get(s) or {}).get("sha256") != cadena[s]["sha256"]]


def _cargar_vigente(raiz) -> Dict[str, Any]:
    """Toda acción del auditor exige que la cadena de origen no haya cambiado (código 4)."""
    contenido = cargar(raiz)
    cambiados = _sprints_cambiados(_cadena(raiz), contenido)
    if cambiados:
        raise EncargoError("la cadena de origen cambió desde que se abrió el encargo "
                           f"({', '.join(cambiados)}): ejecute «encargo abrir --autor --motivo» "
                           "para decidir antes de cambiar nada", 4)
    return contenido


# --- Derivación: cadena + historial → pasos (FR-003, FR-004) ----------------

def _paso(sprint: str, slug: str, descripcion: str, entrada: str, salida: str,
          huella_origen: str, *, dominio: Optional[Dict[str, Any]] = None,
          tipo_evidencia: Optional[str] = None) -> Dict[str, Any]:
    return {"id": short_id("E", sprint, slug), "sprint": sprint, "descripcion": descripcion,
            "entrada": entrada, "salida_esperada": salida, "huella_origen": huella_origen,
            "dominio": dominio, "tipo_evidencia": tipo_evidencia, "repetibilidad": REPETIBLE,
            "condicion": None, "condiciones": [], "marcas": [],
            "estado_aprobacion": "borrador", "correcciones": []}


def _condicion(origen: str, clave: str, motivo: str, marcas: List[str] = (),
               vacio: Optional[str] = None, texto: Optional[str] = None) -> Dict[str, Any]:
    if texto is None:
        texto = _TEXTO_CONDICION.get(motivo, "Verificar cuando se resuelva la causa heredada")
        if MOTIVO_ALCANCE_PENDIENTE in marcas and motivo != MOTIVO_ALCANCE_PENDIENTE:
            texto += "; confirmar antes el dominio en el alcance"
        texto += f" (motivo heredado: {motivo})."
    return {"id": short_id("K", origen, clave, texto), "origen": origen, "vacio": vacio,
            "motivo": motivo, "texto": texto}


def _sincronizar(p: Dict[str, Any]) -> None:
    """`condicion` (texto unido) y `repetibilidad` se recalculan desde `condiciones`."""
    p["condicion"] = " · ".join(c["texto"] for c in p["condiciones"]) or None
    if p["repetibilidad"] != NO_REPETIBLE:
        p["repetibilidad"] = CONDICIONADA if p["condiciones"] else REPETIBLE


def _proponer(raiz, cadena: Dict[str, Any]) -> Tuple[List[Dict[str, Any]], List[str], Dict[str, Any]]:
    avisos: List[str] = []
    entregas = {s: f(raiz) for s, f in _entregas().items()}
    reg = alcance.cargar(raiz)
    activos = [f for f in reg["filas"] if f["tipo"] == "activo" and not alcance.es_pendiente(f)
               and f["decision"] != "excluido"]
    dominios = [f for f in reg["filas"] if f["tipo"] == "dominio" and f["decision"] != "excluido"]
    nombre_activo = alcance.limpiar(activos[0]["valor"].split(" (")[0]) if activos \
        else "el activo del alcance"
    dentro = [f for f in dominios if not alcance.es_pendiente(f)]
    pendientes = [f for f in dominios if alcance.es_pendiente(f)]
    pasos: List[Dict[str, Any]] = [_paso(
        "S01", "alcance",
        f"Fijar el alcance del ejercicio: activo «{nombre_activo}», {len(dentro)} dominios dentro y "
        f"{len(pendientes)} pendientes de confirmar. La corrida que repite verifica la compuerta por "
        "sí misma; este encargo no la abre ni la transporta.",
        "scope/alcance.md y scope/autorizacion.md", "alcance firmado o en borrador",
        cadena["S01"]["sha256"])]

    # S02: un paso por dominio, con el tipo de evidencia y las condiciones heredadas.
    entradas = entregas["S02"]["entradas"]
    vacios = sorted(entregas["S03"].get("vacios", []), key=lambda v: v["id"])
    hechos_por_fila: Dict[Optional[str], int] = {}
    for e in entradas:
        if e["clase"] == registro.HECHO:
            fila = e["dominio"].get("fila")
            hechos_por_fila[fila] = hechos_por_fila.get(fila, 0) + 1
    filas = {f["id"]: f for f in dominios}
    orden: List[Optional[str]] = [f["id"] for f in dominios]
    valores: Dict[Optional[str], str] = {f["id"]: f["valor"] for f in dominios}
    for d in [e["dominio"] for e in entradas] + [v["dominio"] for v in vacios]:
        fila = d.get("fila")
        if fila not in valores:  # el activo como un todo, o una fila que el alcance ya no lista
            valores[fila] = d.get("valor") or registro.DOMINIO_ACTIVO
            orden.append(fila)
    vacios_por_fila: Dict[Optional[str], List[Dict[str, Any]]] = {}
    for v in vacios:
        vacios_por_fila.setdefault(v["dominio"].get("fila"), []).append(v)
    for fila in orden:
        valor = alcance.limpiar(valores[fila])
        propios = vacios_por_fila.get(fila, [])
        f = filas.get(fila)
        documental = (f is not None and registro._OBS_DOCUMENTAL in (f.get("observacion") or "")) \
            or any(v["motivo"] == registro.MOTIVO_DOCUMENTAL for v in propios)
        tipo = EVIDENCIA_DOCUMENTAL if documental else EVIDENCIA_TECNICA
        h = hechos_por_fila.get(fila, 0)
        p = _paso("S02", fila or "activo",
                  f"Verificar el dominio «{valor}» con evidencia {tipo}, del activo y del alcance "
                  "vigentes." + (f" Ya constan {h} hechos: verificar lo que falta." if h else ""),
                  f"evidencia {tipo} del dominio", "hechos del dominio en el registro",
                  cadena["S02"]["sha256"], dominio={"fila": fila, "valor": valor}, tipo_evidencia=tipo)
        for v in propios:
            p["condiciones"].append(_condicion("S03", v["id"], v["motivo"], v.get("marcas") or [],
                                               vacio=v["id"]))
        if not propios and f is not None and alcance.es_pendiente(f):
            p["condiciones"].append(_condicion("S01", fila, MOTIVO_ALCANCE_PENDIENTE))
        elif not propios and h == 0:
            p["condiciones"].append(_condicion("S02", fila or "activo", registro.MOTIVO_SIN_EVIDENCIA))
        _sincronizar(p)
        pasos.append(p)

    n_hechos = sum(1 for e in entradas if e["clase"] == registro.HECHO)
    n_riesgos = len(entregas["S03"]["enunciados"])
    pasos.append(_paso("S03", "enunciado",
                       f"Enunciar el riesgo de cada hecho vigente ({n_hechos} hechos hoy); los "
                       f"{len(vacios)} vacíos quedan como condición, no se rellenan.",
                       "entrega de S02", "enunciados de riesgo con criterio, impacto y lo que falta",
                       cadena["S03"]["sha256"]))
    pasos.append(_paso("S04", "cita",
                       f"Citar cada riesgo en un marco con nombre y versión ({n_riesgos} riesgos hoy); "
                       "los identificadores que no consten quedan pendientes de confirmar.",
                       "entrega de S03", "citas con marco, versión e identificador o su pendiente",
                       cadena["S04"]["sha256"]))
    pasos.append(_paso("S05", "perfil",
                       "Perfilar el activo con las seis funciones del NIST CSF 2.0 (Gobernar, "
                       "Identificar, Proteger, Detectar, Responder, Recuperar).",
                       "entrega de S04", "perfil por función con síntesis del auditor",
                       cadena["S05"]["sha256"]))
    seleccionados = entregas["S06"]["controles"]
    pend_sel = entregas["S06"]["contados"]["pendientes"]
    pasos.append(_paso("S06", "lista",
                       f"Listar los CIS Controls que aplican partiendo por el inventario "
                       f"({len(seleccionados)} seleccionados hoy, {pend_sel} pendientes de confirmar).",
                       "entrega de S05", "lista de controles aplicables con justificación",
                       cadena["S06"]["sha256"]))

    for sprint in sorted(cadena):
        if not cadena[sprint]["firmado"]:
            avisos.append(f"La entrega {sprint} no está firmada ({cadena[sprint]['estado']}): el "
                          "encargo deriva de un producto que el auditor aún no aprueba.")
    por_causa: Dict[str, int] = {}
    for v in vacios:
        por_causa[v["motivo"]] = por_causa.get(v["motivo"], 0) + 1
    resumen = {"activo": nombre_activo, "dominios": len(dominios),
               "hechos": n_hechos, "vacios": len(vacios),
               "vacios_causas": sorted(por_causa), "vacios_por_causa": por_causa,
               "riesgos": n_riesgos,
               "citas": len(entregas["S04"]["citas"]),
               "funciones_con_material": sum(1 for s in entregas["S05"]["secciones"] if s["riesgos"]),
               "controles_seleccionados": len(seleccionados),
               "controles_pendientes": pend_sel}
    return pasos, avisos, resumen


def _anotar(p: Dict[str, Any], ev: Dict[str, Any], campo: str, anterior: str, nuevo: str) -> None:
    p["correcciones"].append({"autor": ev["autor"], "fecha": ev["fecha"], "campo": campo,
                              "anterior": anterior, "nuevo": nuevo, "motivo": ev["motivo"]})
    p["estado_aprobacion"] = "revisado"


def _derivar(raiz, cadena: Dict[str, Any], historial: List[Dict[str, Any]]) -> Tuple[List[Dict[str, Any]], List[str], Dict[str, Any]]:
    pasos, avisos, resumen = _proponer(raiz, cadena)
    por_id = {p["id"]: p for p in pasos}
    for ev in historial:
        tipo = ev["tipo"]
        if tipo == "actualizacion_origen":
            for r in ev.get("retirados", []):
                if r["id"] in por_id:
                    continue
                p = json.loads(json.dumps(r))
                p["repetibilidad"] = NO_REPETIBLE
                p["marcas"] = sorted(set(p.get("marcas", [])) | {MARCA_RETIRADO})
                por_id[p["id"]] = p
            continue
        if tipo == "alta":
            p = json.loads(json.dumps(ev["paso_nuevo"]))
            _anotar(p, ev, "alta", "", p["descripcion"])
            por_id[p["id"]] = p
            continue
        p = por_id.get(ev.get("paso"))
        if p is None:
            continue
        if tipo == "correccion":
            campo = ev.get("campo", "descripcion")
            p[campo] = ev["nuevo"]
            _anotar(p, ev, campo, ev["anterior"], ev["nuevo"])
        elif tipo == "condicion":
            c = _condicion("auditor", p["id"], "condición del auditor", texto=ev["condicion"])
            if all(x["id"] != c["id"] for x in p["condiciones"]):
                p["condiciones"].append(c)
            _sincronizar(p)
            _anotar(p, ev, "condicion", "", ev["condicion"])
        elif tipo in ("exclusion", "inclusion"):
            p["repetibilidad"] = NO_REPETIBLE if tipo == "exclusion" else REPETIBLE
            _sincronizar(p)
            _anotar(p, ev, "repetibilidad", ev["anterior"], p["repetibilidad"])
    final = sorted(por_id.values(), key=lambda p: (p["sprint"], p["id"]))
    condiciones = [c for p in final for c in p["condiciones"]]
    resumen["condiciones"] = len(condiciones)
    resumen["condiciones_heredadas"] = sum(1 for c in condiciones if c["origen"] == "S03")
    resumen["dominios_condicionados"] = sum(1 for p in final if p["sprint"] == "S02" and p["condiciones"])
    retirados = [p["id"] for p in final if MARCA_RETIRADO in p["marcas"]]
    if retirados:
        avisos.append(f"{len(retirados)} paso(s) con origen retirado se conservan como «no repetible»: "
                      + ", ".join(retirados))
    return final, avisos, resumen


def _estado(historial: List[Dict[str, Any]]) -> str:
    return "revisado" if any(ev["tipo"] != "propuesta" for ev in historial) else "borrador"


def _componer(cadena, pasos, resumen, historial, avisos) -> Dict[str, Any]:
    def n(r):
        return sum(1 for p in pasos if p["repetibilidad"] == r)
    return {"producto": PRODUCTO, "version_esquema": VERSION_ESQUEMA, "cadena": cadena,
            "pasos": pasos, "resumen": resumen,
            "contados": {"pasos": len(pasos), "repetibles": n(REPETIBLE), "condicionados": n(CONDICIONADA),
                         "no_repetibles": n(NO_REPETIBLE), "condiciones": resumen["condiciones"],
                         "condiciones_heredadas": resumen["condiciones_heredadas"]},
            "estado_aprobacion": _estado(historial), "historial": historial, "avisos": avisos,
            "nota": NOTA_COMPUERTA}


# --- Escritura e integridad (FR-007, FR-010) --------------------------------

def _ruta_ficha(paso_id: str) -> str:
    return f"{PREFIJO_FICHA}{paso_id}.md"


def _escribir(raiz, contenido: Dict[str, Any]) -> None:
    """JSON → vista y fichas → integridad. Autor y fecha de la integridad = los del último
    evento del historial (determinista, FR-009)."""
    p = _rutas(raiz)
    p["json"].parent.mkdir(parents=True, exist_ok=True)
    p["json"].write_bytes(alcance.serializar(contenido))
    escritos = escribir_vista(raiz)
    ultimo = contenido["historial"][-1]
    integridad = {"archivo": Path(ARCHIVO_JSON).name, "sha256": sha256_file(p["json"]),
                  "archivos": {rel: sha256_file(p["raiz"] / rel) for rel in escritos},
                  "autor": ultimo["autor"], "fecha": ultimo["fecha"], "nota": NOTA_ENCARGO}
    p["integridad"].write_bytes(alcance.serializar(integridad))


def _guardar(raiz, contenido: Dict[str, Any], evento: Dict[str, Any]) -> Dict[str, Any]:
    historial = contenido["historial"] + [evento]
    cadena = _cadena(raiz)
    pasos, avisos, resumen = _derivar(raiz, cadena, historial)
    nuevo = _componer(cadena, pasos, resumen, historial, avisos)
    _escribir(raiz, nuevo)
    return nuevo


# --- Abrir (US1, FR-001, FR-013) --------------------------------------------

def abrir(raiz, fecha: Optional[str] = None, autor: Optional[str] = None,
          motivo: Optional[str] = None) -> Dict[str, Any]:
    """Propone el encargo. Si la cadena cambió desde la versión anterior, no escribe (código 4)
    hasta que el auditor decida con `autor` y `motivo` (evento `actualizacion_origen`)."""
    p = _rutas(raiz)
    previo = cargar(raiz) if p["json"].exists() else None
    cadena = _cadena(raiz)
    if previo is None:
        historial: List[Dict[str, Any]] = [{
            "tipo": "propuesta", "autor": RESPONSABLE_HERRAMIENTA, "fecha": fecha or now_iso(),
            "motivo": "Propuesta del encargo a partir de la cadena vigente S01–S06."}]
    else:
        historial = list(previo["historial"])
        cambiados = _sprints_cambiados(cadena, previo)
        nuevos, _, _ = _derivar(raiz, cadena, historial)
        ids_nuevos = {x["id"] for x in nuevos}
        retirados = [x for x in previo["pasos"] if x["id"] not in ids_nuevos]
        if cambiados or retirados:
            causa = ("cambió la cadena de origen (" + ", ".join(cambiados) + ")") if cambiados                 else f"{len(retirados)} paso(s) ya no constan en la derivación"
            if not (autor or "").strip() or not (motivo or "").strip():
                raise EncargoError(
                    f"{causa} desde la versión anterior del encargo: no se escribe hasta que el "
                    "auditor decida («encargo abrir --autor … --motivo …»)", 4)
            motivo_l = _texto_libre(motivo, "el motivo")
            autor_l = alcance.limpiar(_exigir(autor, "el autor"))
            cond_nuevas = {c["id"] for x in nuevos for c in x["condiciones"]}
            resueltas = [{"paso": x["id"], "id": c["id"], "motivo": c["motivo"], "texto": c["texto"]}
                         for x in previo["pasos"] for c in x.get("condiciones", [])
                         if c["id"] not in cond_nuevas]
            historial.append({
                "tipo": "actualizacion_origen", "autor": autor_l, "fecha": fecha or now_iso(),
                "motivo": motivo_l,
                "anterior": {s: (previo["cadena"].get(s) or {}).get("sha256") for s in cambiados},
                "nuevo": {s: cadena[s]["sha256"] for s in cambiados},
                "retirados": retirados, "condiciones_resueltas": resueltas})
    pasos, avisos, resumen = _derivar(raiz, cadena, historial)
    contenido = _componer(cadena, pasos, resumen, historial, avisos)
    _escribir(raiz, contenido)
    return contenido


# --- Acciones del auditor (US2, FR-007) -------------------------------------

def _paso_existe(contenido: Dict[str, Any], paso: str) -> Dict[str, Any]:
    x = next((p for p in contenido["pasos"] if p["id"] == paso), None)
    if x is None:
        raise EncargoError(f"no existe el paso {paso}")
    return x


def _autoria(motivo: str, autor: str) -> Tuple[str, str]:
    return _texto_libre(motivo, "el motivo"), alcance.limpiar(_exigir(autor, "el autor"))


def corregir(raiz, paso: str, campo: str, valor: str, motivo: str, autor: str,
             fecha: Optional[str] = None) -> Dict[str, Any]:
    motivo, autor = _autoria(motivo, autor)
    if campo not in CAMPOS_CORREGIBLES:
        raise EncargoError(f"campo no corregible: {campo} (use {', '.join(CAMPOS_CORREGIBLES)})")
    nuevo_valor = _texto_libre(valor, "el valor nuevo")
    contenido = _cargar_vigente(raiz)
    x = _paso_existe(contenido, paso)
    if x[campo] == nuevo_valor:
        raise EncargoError(f"el valor nuevo de {campo} es igual al vigente: no hay nada que corregir")
    ev = {"tipo": "correccion", "autor": autor, "fecha": fecha or now_iso(), "paso": paso,
          "campo": campo, "anterior": x[campo], "nuevo": nuevo_valor, "motivo": motivo}
    return _paso_existe(_guardar(raiz, contenido, ev), paso)


def anadir(raiz, descripcion: str, entrada: str, salida: str, motivo: str, autor: str,
           fecha: Optional[str] = None) -> Dict[str, Any]:
    """Paso a mano del auditor: su aporte, con motivo y el mismo filtro (caso borde de la spec)."""
    motivo, autor = _autoria(motivo, autor)
    desc = _texto_libre(descripcion, "la descripción")
    entrada_l = _texto_libre(entrada, "la entrada")
    salida_l = _texto_libre(salida, "la salida esperada")
    contenido = _cargar_vigente(raiz)
    paso_nuevo = _paso("MAN", desc, desc, entrada_l, salida_l, sha256_file(_rutas(raiz)["json"]))
    if any(p["id"] == paso_nuevo["id"] for p in contenido["pasos"]):
        raise EncargoError(f"ya existe un paso con esa descripción ({paso_nuevo['id']})")
    ev = {"tipo": "alta", "autor": autor, "fecha": fecha or now_iso(), "paso_nuevo": paso_nuevo,
          "motivo": motivo}
    return _paso_existe(_guardar(raiz, contenido, ev), paso_nuevo["id"])


def condicionar(raiz, paso: str, condicion: str, motivo: str, autor: str,
                fecha: Optional[str] = None) -> Dict[str, Any]:
    """Añade una condición del auditor al paso: queda «condicionada» (US2)."""
    motivo, autor = _autoria(motivo, autor)
    texto = _texto_libre(condicion, "la condición")
    contenido = _cargar_vigente(raiz)
    x = _paso_existe(contenido, paso)
    if any(c["texto"] == texto for c in x["condiciones"]):
        raise EncargoError(f"el paso {paso} ya tiene esa condición")
    ev = {"tipo": "condicion", "autor": autor, "fecha": fecha or now_iso(), "paso": paso,
          "condicion": texto, "motivo": motivo}
    return _paso_existe(_guardar(raiz, contenido, ev), paso)


def _marcar(raiz, tipo: str, paso: str, motivo: str, autor: str, fecha: Optional[str]) -> Dict[str, Any]:
    motivo, autor = _autoria(motivo, autor)
    contenido = _cargar_vigente(raiz)
    x = _paso_existe(contenido, paso)
    if MARCA_RETIRADO in x.get("marcas", []):
        raise EncargoError(f"el paso {paso} tiene el origen retirado: se conserva como «no repetible»")
    if tipo == "exclusion" and x["repetibilidad"] == NO_REPETIBLE:
        raise EncargoError(f"el paso {paso} ya está excluido de la repetición")
    if tipo == "inclusion" and x["repetibilidad"] != NO_REPETIBLE:
        raise EncargoError(f"el paso {paso} no está excluido: no hay nada que incluir")
    ev = {"tipo": tipo, "autor": autor, "fecha": fecha or now_iso(), "paso": paso,
          "anterior": x["repetibilidad"],
          "nuevo": NO_REPETIBLE if tipo == "exclusion" else (CONDICIONADA if x["condiciones"] else REPETIBLE),
          "motivo": motivo}
    return _paso_existe(_guardar(raiz, contenido, ev), paso)


def excluir(raiz, paso: str, motivo: str, autor: str, fecha: Optional[str] = None) -> Dict[str, Any]:
    return _marcar(raiz, "exclusion", paso, motivo, autor, fecha)


def incluir(raiz, paso: str, motivo: str, autor: str, fecha: Optional[str] = None) -> Dict[str, Any]:
    return _marcar(raiz, "inclusion", paso, motivo, autor, fecha)


def revisar(raiz, autor: str, motivo: str, fecha: Optional[str] = None) -> Dict[str, Any]:
    motivo, autor = _autoria(motivo, autor)
    contenido = _cargar_vigente(raiz)
    return _guardar(raiz, contenido, {"tipo": "revision", "autor": autor,
                                      "fecha": fecha or now_iso(), "motivo": motivo})


# --- Verificar (integridad + cadena) y entregar (FR-008, FR-012) -------------

def _pasos_por_evidencia_alterada(raiz, pasos: List[Dict[str, Any]]) -> List[str]:
    """Pasos S02 cuyo dominio tiene una entrada del registro con evidencia alterada."""
    try:
        alteradas = set(registro.verificar(raiz)["entradas_alteradas"])
        if not alteradas:
            return []
        filas = {e["dominio"].get("fila") for e in registro.cargar(raiz)["entradas"] if e["id"] in alteradas}
    except Exception:
        return []
    return [p["id"] for p in pasos if p["sprint"] == "S02" and p.get("dominio")
            and p["dominio"].get("fila") in filas]


def verificar(raiz) -> Dict[str, Any]:
    p = _rutas(raiz)
    if not p["json"].exists():
        raise EncargoError(f"no existe {ARCHIVO_JSON}", 2)
    actual = sha256_file(p["json"])
    r: Dict[str, Any] = {"sha256_actual": actual, "sha256_integridad": None, "integridad_ok": None,
                         "archivos_alterados": [], "cadena_ok": True, "sprints_alterados": [],
                         "pasos_alterados": [], "autor": None, "fecha": None}
    try:
        contenido = cargar(raiz)
    except ValueError:
        r.update(estado="json ilegible", integro=False, integridad_ok=False, codigo=3)
        return r
    if p["integridad"].exists():
        reg_i = json.loads(p["integridad"].read_bytes().decode("utf-8"))
        r["sha256_integridad"] = reg_i.get("sha256")
        r["autor"], r["fecha"] = reg_i.get("autor"), reg_i.get("fecha")
        esperados = dict(reg_i.get("archivos") or {})
        for paso in contenido.get("pasos", []):
            esperados.setdefault(_ruta_ficha(paso["id"]), None)
        for rel, sha in sorted(esperados.items()):
            ruta = p["raiz"] / rel
            if sha is None or not ruta.exists() or sha256_file(ruta) != sha:
                r["archivos_alterados"].append(rel)
        r["integridad_ok"] = reg_i.get("sha256") == actual and not r["archivos_alterados"]
    try:
        cadena = _cadena(raiz)
        r["sprints_alterados"] = _sprints_cambiados(cadena, contenido)
    except EncargoError:
        r["sprints_alterados"] = sorted(contenido.get("cadena", {}))
    alterados = {x["id"] for x in contenido.get("pasos", []) if x["sprint"] in r["sprints_alterados"]}
    alterados |= set(_pasos_por_evidencia_alterada(raiz, contenido.get("pasos", [])))
    r["pasos_alterados"] = sorted(alterados)
    r["cadena_ok"] = not r["sprints_alterados"] and not r["pasos_alterados"]
    if r["integridad_ok"] is None:
        r["estado"], r["codigo"] = "sin integridad", 3
    elif not r["integridad_ok"]:
        r["estado"], r["codigo"] = "integridad rota", 3
    elif not r["cadena_ok"]:
        r["estado"], r["codigo"] = MARCA_ALTERADO, 4
    else:
        r["estado"], r["codigo"] = "integro", 0
    r["integro"] = r["codigo"] == 0
    return r


def estado_efectivo(raiz) -> str:
    """`borrador` o `revisado`. Un encargo cuya integridad no corresponde se informa «revisado»:
    alguien escribió fuera de la herramienta. Nunca «firmado» (spec, clarificaciones)."""
    v = verificar(raiz)
    if v["codigo"] == 3:
        return "revisado"
    return cargar(raiz)["estado_aprobacion"]


def entregar(raiz) -> Dict[str, Any]:
    """Lo que recibe S08: el encargo completo, con pasos, condiciones, exclusiones y huellas."""
    contenido = cargar(raiz)
    ver = verificar(raiz)
    alterados = set(ver["pasos_alterados"])
    pasos = []
    for x in contenido["pasos"]:
        y = dict(x)
        y["marcas"] = sorted(set(x.get("marcas", [])) | ({MARCA_ALTERADO} if x["id"] in alterados else set()))
        pasos.append(y)
    contados = dict(contenido["contados"])
    contados["origen_alterado"] = len(alterados)
    contados["repetibles"] = sum(1 for x in pasos if x["repetibilidad"] == REPETIBLE
                                 and MARCA_ALTERADO not in x["marcas"])
    condiciones = [{"paso": x["id"], "sprint": x["sprint"], "dominio": x.get("dominio"), **c}
                   for x in contenido["pasos"] for c in x.get("condiciones", [])]
    exclusiones = []
    for x in contenido["pasos"]:
        if x["repetibilidad"] != NO_REPETIBLE:
            continue
        ultima = next((c for c in reversed(x["correcciones"]) if c["campo"] == "repetibilidad"), None)
        if ultima is not None:
            exclusiones.append({"paso": x["id"], "motivo": ultima["motivo"], "autor": ultima["autor"],
                                "fecha": ultima["fecha"]})
        else:
            exclusiones.append({"paso": x["id"], "motivo": MARCA_RETIRADO, "autor": None, "fecha": None})
    return {"producto": PRODUCTO, "integro": ver["integro"], "estado": contenido["estado_aprobacion"],
            "cadena": contenido["cadena"], "pasos": pasos, "resumen": contenido.get("resumen", {}),
            "contados": contados, "nota": NOTA_COMPUERTA, "condiciones": condiciones,
            "exclusiones": exclusiones, "pasos_alterados": sorted(alterados),
            "codigo_verificacion": ver["codigo"]}


# --- Vista legible y fichas (FR-011, principio VIII) -------------------------

def _celda(t: Any) -> str:
    return str(t if t not in (None, "") else "—").replace("|", "\\|").replace("\n", " ")


def _ficha(paso: Dict[str, Any]) -> str:
    correcciones = "\n".join(f"- {x['fecha']} · {x['autor']} · {x['campo']}: «{x['anterior']}» → "
                             f"«{x['nuevo']}» · {x['motivo']}" for x in paso["correcciones"]) or "Sin correcciones."
    condiciones = "\n".join(f"- `{c['id']}` · origen {c['origen']}"
                            + (f" (vacío `{c['vacio']}`)" if c["vacio"] else "")
                            + f" · motivo: {c['motivo']} · {c['texto']}"
                            for c in paso["condiciones"]) or "Ninguna: el paso se repite de inmediato."
    dominio = f"\n- **Dominio**: {paso['dominio']['valor']}" if paso.get("dominio") else ""
    tipo = f"\n- **Tipo de evidencia esperada**: {paso['tipo_evidencia']}" if paso.get("tipo_evidencia") else ""
    return f"""# Encargo — paso {paso['id']}

> Producto de la herramienta C4A (S07 — El encargo). Trabajo escrito para repetir, sin firmar.
> {NOTA_ENCARGO}
> {NOTA_COMPUERTA}

- **Sprint**: {paso['sprint']}{dominio}{tipo}
- **Repetibilidad**: {paso['repetibilidad']}
- **Marcas**: {', '.join(paso['marcas']) or 'ninguna'}
- **Estado**: {paso['estado_aprobacion']} (sin firma de aprobación)
- **Entrada**: {paso['entrada']}
- **Salida esperada**: {paso['salida_esperada']}
- **Huella de la entrega de origen**: `{paso['huella_origen']}`

## Descripción

{paso['descripcion']}

## Condiciones de la repetición ({len(paso['condiciones'])})

> {NOTA_CONDICION}

{condiciones}

## Correcciones ({len(paso['correcciones'])})

{correcciones}
"""


def _evento_nuevo(e: Dict[str, Any]) -> str:
    if e["tipo"] == "actualizacion_origen":
        return (f"cadena: {', '.join(sorted(e.get('nuevo') or {}))}; {len(e.get('retirados', []))} retirados; "
                f"{len(e.get('condiciones_resueltas', []))} condiciones resueltas")
    if e["tipo"] == "alta":
        return e["paso_nuevo"]["id"]
    if e["tipo"] == "condicion":
        return e["condicion"][:60]
    return str(e.get("nuevo") or "")[:60]


def vista(raiz) -> str:
    """Vista determinista: no incluye el resultado de `verificar` (la integridad registra los
    bytes de esta vista; incluirlo la haría depender de sí misma)."""
    contenido = cargar(raiz)
    p = _rutas(raiz)
    estado = contenido["estado_aprobacion"]
    k = contenido["contados"]
    ultimo = contenido["historial"][-1]
    L = [f"# El encargo (S07) — {estado}", "",
         "> Producto de la herramienta C4A. Trabajo escrito para que una herramienta lo repita.",
         f"> {NOTA_ENCARGO}", f"> {NOTA_COMPUERTA}", "",
         f"- **Estado**: {estado} (sin firma de aprobación, por diseño de la guía S07)",
         f"- **Huella SHA-256 de `{ARCHIVO_JSON}`**: `{sha256_file(p['json'])}`",
         f"- **Autoría de la última escritura**: {ultimo['autor']}, {ultimo['fecha']}",
         f"- **Integridad**: registrada en `{ARCHIVO_INTEGRIDAD}` (JSON, esta vista y cada ficha); "
         "se comprueba con «encargo verificar».", "",
         "## Resumen", "",
         f"- {k['pasos']} pasos: {k['repetibles']} repetibles de inmediato · {k['condicionados']} "
         f"condicionados · {k['no_repetibles']} no repetibles.",
         f"- {k['condiciones']} condiciones de la repetición, {k['condiciones_heredadas']} heredadas de "
         f"los vacíos de S03 ({contenido['resumen'].get('vacios', 0)} vacíos en la entrega).", "",
         "## Cadena de origen (S01–S06)", "",
         "| Sprint | Archivo | SHA-256 | Estado | Firmado |", "|---|---|---|---|---|"]
    for sprint, c in sorted(contenido["cadena"].items()):
        L.append(f"| {sprint} | `{c['archivo']}` | `{c['sha256']}` | {c['estado']} | "
                 f"{'sí' if c.get('firmado') else 'no'} |")
    L += ["", f"## Pasos ({len(contenido['pasos'])})", ""]
    L += ["| Id | Sprint | Dominio | Tipo de evidencia | Repetibilidad | Descripción |",
          "|---|---|---|---|---|---|"]
    for x in contenido["pasos"]:
        L.append(f"| `{x['id']}` | {x['sprint']} | {_celda((x.get('dominio') or {}).get('valor'))} | "
                 f"{_celda(x.get('tipo_evidencia'))} | {x['repetibilidad']} | {_celda(x['descripcion'][:90])} |")
    condiciones = [(x, c) for x in contenido["pasos"] for c in x["condiciones"]]
    L += ["", f"## Condiciones de la repetición ({len(condiciones)})", "", f"> {NOTA_CONDICION}", ""]
    if condiciones:
        L += ["| Paso | Origen | Motivo | Condición |", "|---|---|---|---|"]
        for x, c in condiciones:
            L.append(f"| `{x['id']}` | {c['origen']} | {_celda(c['motivo'])} | {_celda(c['texto'])} |")
    else:
        L.append("Ninguna.")
    excluidos = [x for x in contenido["pasos"] if x["repetibilidad"] == NO_REPETIBLE]
    L += ["", f"## Pasos no repetibles ({len(excluidos)})", ""]
    if excluidos:
        for x in excluidos:
            motivo = next((c["motivo"] for c in reversed(x["correcciones"]) if c["campo"] == "repetibilidad"),
                          MARCA_RETIRADO)
            L.append(f"- `{x['id']}` · {motivo}")
    else:
        L.append("Ninguno.")
    L += ["", f"## Historial ({len(contenido['historial'])})", "",
          "| Fecha | Tipo | Autor | Paso | Nuevo | Motivo |", "|---|---|---|---|---|---|"]
    for e in contenido["historial"]:
        L.append(f"| {e['fecha']} | {e['tipo']} | {_celda(e['autor'])} | {_celda(e.get('paso'))} | "
                 f"{_celda(_evento_nuevo(e))} | {_celda(e.get('motivo'))} |")
    if contenido["avisos"]:
        L += ["", "## Avisos", ""] + [f"- {a}" for a in contenido["avisos"]]
    L += ["", NOTA_COMPUERTA]
    return "\n".join(L) + "\n"


def escribir_vista(raiz) -> List[str]:
    """Escribe la vista y una ficha por paso. Devuelve las rutas relativas escritas."""
    p = _rutas(raiz)
    p["md"].write_bytes(vista(raiz).encode("utf-8"))
    escritos = [ARCHIVO_MD]
    for paso in cargar(raiz)["pasos"]:
        rel = _ruta_ficha(paso["id"])
        (p["raiz"] / rel).write_bytes(_ficha(paso).encode("utf-8"))
        escritos.append(rel)
    return escritos
