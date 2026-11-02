"""S10 — El cierre: un informe que un tercero recorre hasta la evidencia.

La herramienta ABRE el cierre a partir del borrador FIRMADO de S09 (ausente → código 2;
sin firmar → código 5). Reproduce las secciones del borrador y les añade la TABLA DE
RECORRIDO: una entrada por afirmación del informe —cada enlace del anexo del borrador—,
con su sección, su ficha (o evidencia), la huella esperada que el borrador firmó y la
huella de su entrega de origen. Antes de que el tercero recorra, la herramienta recalcula
cada huella (FR-005): lo que no verifica queda «no-verifica», «ilegible» o «pendiente»
con su causa y debe resolverse —corregido o declarado con motivo— antes de firmar.

El auditor CORRIGE la redacción del informe y la agrupación de la tabla (sin contradecir
el borrador firmado), registra sus CONCLUSIONES como texto suyo identificado como tal,
REVISA y FIRMA (principio I). El RECORRIDO lo ejecuta un tercero que no estuvo en la sala;
su resultado se REGISTRA con `cierre registrar` sobre el informe firmado, en un archivo
aparte que no altera la firma (FR-013): la herramienta no simula el recorrido. El cierre no
dictamina (FR-006). Publicar o entregar el informe es decisión del dueño: el cierre lo
deja listo, no lo ejecuta.

Archivos que produce (FR-011, solo archivos nuevos en 04_informe/;
specs/010-cierre/data-model.md):
  - 04_informe/cierre_s10.json            contenido canónico (lo que se firma)
  - 04_informe/cierre_s10.firma.json      firma: firmante, fecha, justificación y huella
  - 04_informe/cierre_s10.recorrido.json  registro del recorrido del tercero (fuera de la firma)
  - 04_informe/informe-cierre.md          informe final legible, con la tabla de recorrido

Reglas de diseño (misma forma que S03–S09): el historial es la fuente, nada se borra
(FR-007), el resultado es determinista (FR-010) y firmar exige el recorrido sin enlaces
sin resolver (FR-008).
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, Dict, List, Optional

from . import alcance
from . import borrador
from .util import now_iso, sha256_bytes, sha256_file, short_id

PRODUCTO = "S10 — El cierre"
VERSION_ESQUEMA = "1"

APROBACION = ("borrador", "revisado")
EVENTOS = ("propuesta", "correccion", "resolucion", "conclusion", "revision", "firma_anulada")
CAMPOS_ENTRADA = ("afirmacion", "seccion")
MODOS_RESOLUCION = ("declarar", "corregir")

ENLACE_VERIFICA = "verifica"
ENLACE_NO_VERIFICA = "no-verifica"
ENLACE_ILEGIBLE = "ilegible"
ENLACE_PENDIENTE = "pendiente"
ENLACE_DECLARADO = "declarado"
ESTADOS_ENLACE = (ENLACE_VERIFICA, ENLACE_NO_VERIFICA, ENLACE_ILEGIBLE, ENLACE_PENDIENTE, ENLACE_DECLARADO)
ENLACES_ABIERTOS = (ENLACE_NO_VERIFICA, ENLACE_ILEGIBLE, ENLACE_PENDIENTE)

NOTA_FIRMA = ("Firmar el cierre no publica ni entrega el informe: eso es decisión del dueño. "
              "Y no abre la compuerta de autorización.")
NOTA_TERCERO = ("El recorrido lo ejecuta un tercero que no estuvo en la sala; este registro "
                "se completa con su identidad, fecha, conteos y observaciones.")
NOTA_CONCLUSION = "Texto del auditor, firmado por él: no lo genera la herramienta."
NOTA_CIERRE = ("El cierre presenta trabajo verificable: no contiene dictamen de cumplimiento "
               "generado por la herramienta.")
CAMPOS_REGISTRO = ("tercero", "fecha", "recorridos", "verificados", "no_verificados",
                   "pendientes", "entendido", "observaciones", "discrepancias")

ARCHIVO_JSON = "04_informe/cierre_s10.json"
ARCHIVO_MD = "04_informe/informe-cierre.md"
ARCHIVO_FIRMA = "04_informe/cierre_s10.firma.json"
ARCHIVO_RECORRIDO = "04_informe/cierre_s10.recorrido.json"
RESPONSABLE_HERRAMIENTA = "C4A (propuesta de la herramienta)"

# Claves de la entrega de S09 que fijan su contenido (sin el estado volátil de verificación).
_CLAVES_ENTREGA = ("producto", "firmado", "huella", "cliente", "origen", "cadena", "secciones",
                   "enlaces", "conteos")


class CierreError(Exception):
    """Operación rechazada. 1 regla · 2 falta S09 · 3 huella · 4 origen cambió · 5 S09 sin firmar."""

    def __init__(self, mensaje: str, codigo: int = 1):
        super().__init__(mensaje)
        self.codigo = codigo


# --- Rutas, lectura, filtros (FR-011, FR-016) ---------------------------------

def _rutas(raiz) -> Dict[str, Path]:
    r = Path(raiz)
    return {"raiz": r, "json": r / ARCHIVO_JSON, "md": r / ARCHIVO_MD, "firma": r / ARCHIVO_FIRMA,
            "recorrido": r / ARCHIVO_RECORRIDO, "borrador": r / borrador.ARCHIVO_JSON}


def cargar(raiz) -> Dict[str, Any]:
    ruta = _rutas(raiz)["json"]
    if not ruta.exists():
        raise CierreError(f"no existe {ARCHIVO_JSON}: ejecute primero «cierre abrir»", 2)
    return json.loads(ruta.read_bytes().decode("utf-8"))


def _exigir(valor: Optional[str], nombre: str) -> str:
    v = (valor or "").strip()
    if not v:
        raise CierreError(f"falta {nombre}: es obligatorio")
    return v


_RE_CORREO = re.compile(r"([A-Za-z0-9._%+-])[A-Za-z0-9._%+-]*(@[A-Za-z0-9.-]+\.[A-Za-z]{2,})")
_RE_TELEFONO = re.compile(r"(?<![\w.])(?:\+?56[\s-]?)?9[\s-]?\d{4}[\s-]?\d{4}(?![\w.])")
_RE_RUT = re.compile(r"(?<![\w.])\d{1,2}\.?\d{3}\.?\d{3}-[\dkK](?![\w.])")


def enmascarar(texto: str) -> str:
    """Datos personales enmascarados (FR-016): correos, teléfonos y RUT."""
    t = _RE_CORREO.sub(r"\1***\2", texto or "")
    t = _RE_TELEFONO.sub("[teléfono enmascarado]", t)
    return _RE_RUT.sub("[RUT enmascarado]", t)


def _texto_libre(valor: Optional[str], nombre: str) -> str:
    try:
        return enmascarar(borrador._texto_libre(valor, nombre))
    except borrador.BorradorError as e:
        raise CierreError(str(e).replace("el borrador", "el cierre"), e.codigo)


def _texto_largo(valor: Optional[str], nombre: str) -> str:
    try:
        return enmascarar(borrador.texto_seccion(valor, nombre))
    except borrador.BorradorError as e:
        raise CierreError(str(e).replace("el borrador", "el cierre"), e.codigo)


def _autor(autor: Optional[str]) -> str:
    return enmascarar(alcance.limpiar(_exigir(autor, "el autor")))


# --- Contexto de origen (FR-001, FR-002, FR-014, FR-015) ------------------------

def _huella_entrega(entrega: Dict[str, Any]) -> str:
    return sha256_bytes(alcance.serializar({k: entrega.get(k) for k in _CLAVES_ENTREGA}))


def _entrega(raiz) -> Dict[str, Any]:
    if not _rutas(raiz)["borrador"].exists():
        raise CierreError(f"no existe {borrador.ARCHIVO_JSON}: falta el producto anterior de S09; "
                          "ejecute primero «borrador abrir»", 2)
    return borrador.entregar(raiz)


def _origen(raiz, entrega: Dict[str, Any]) -> Dict[str, Any]:
    p = _rutas(raiz)
    firma = None
    if (p["raiz"] / borrador.ARCHIVO_FIRMA).is_file():
        firma = json.loads((p["raiz"] / borrador.ARCHIVO_FIRMA).read_bytes().decode("utf-8")).get("sha256")
    return {"archivo": borrador.ARCHIVO_JSON, "sha256": sha256_file(p["borrador"]),
            "entrega_sha256": _huella_entrega(entrega), "firmado": bool(entrega["firmado"]),
            "firma_sha256": firma, "estado": entrega["estado"]}


def _origen_cambio(raiz, contenido: Dict[str, Any]) -> bool:
    p = _rutas(raiz)
    ctx = contenido["origen"]
    if not p["borrador"].exists() or sha256_file(p["borrador"]) != ctx["sha256"]:
        return True
    try:
        return _huella_entrega(borrador.entregar(raiz)) != ctx["entrega_sha256"]
    except Exception:
        return True


def _cargar_vigente(raiz) -> Dict[str, Any]:
    contenido = cargar(raiz)
    if _origen_cambio(raiz, contenido):
        raise CierreError("el borrador de origen (S09) cambió desde que se abrió el cierre: "
                          "ejecute «cierre abrir» y revise antes de cambiar nada", 4)
    return contenido


# --- Tabla de recorrido (FR-004, FR-005) ---------------------------------------

def _legible(ruta: Path) -> bool:
    if ruta.suffix.lower() not in (".md", ".json", ".txt", ".csv"):
        return True
    try:
        ruta.read_bytes().decode("utf-8")
        return True
    except (OSError, UnicodeDecodeError):
        return False


def recalcular(raiz, e: Dict[str, Any]) -> Dict[str, Optional[str]]:
    """Estado del enlace contra sus bytes, sin decisiones del auditor."""
    r = Path(raiz)
    ruta = r / e["ficha"]
    if e.get("sin_copia") and not ruta.is_file():
        return {"estado": ENLACE_PENDIENTE,
                "causa": f"{borrador.NOTA_SIN_COPIA}: el original no está a la vista para verificarlo"}
    causa = borrador.comprobar_enlace(raiz, {"ficha": e["ficha"], "huella_ficha": e["huella_esperada"],
                                             "origen": e["origen"], "huella_origen": e["huella_origen"],
                                             "sin_copia": e.get("sin_copia")})
    if causa and causa.startswith("no se puede leer"):
        return {"estado": ENLACE_ILEGIBLE, "causa": causa}
    if causa:
        return {"estado": ENLACE_NO_VERIFICA, "causa": causa}
    if not _legible(ruta):
        return {"estado": ENLACE_ILEGIBLE, "causa": f"la ficha {e['ficha']} no se puede leer como texto"}
    return {"estado": ENLACE_VERIFICA, "causa": None}


def _tabla(raiz, entrega: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Una entrada por afirmación del informe: cada enlace del anexo del borrador firmado."""
    filas = []
    for e in entrega["enlaces"]:
        fila = {"id": short_id("T", e["id"]), "enlace": e["id"], "afirmacion": e["afirmacion"],
                "seccion": e["seccion"], "tipo": e["tipo"], "ficha": e["ficha"],
                "huella_esperada": e["huella_ficha"], "origen": e["origen"],
                "huella_origen": e["huella_origen"], "sin_copia": bool(e.get("sin_copia")),
                "estado": ENLACE_PENDIENTE, "causa": None, "corregido": False, "motivo": None,
                "correcciones": []}
        fila.update(recalcular(raiz, fila))
        filas.append(fila)
    return filas


def _secciones(entrega: Dict[str, Any]) -> List[Dict[str, Any]]:
    return [{"nombre": s["nombre"], "titulo": s["titulo"], "origen": s["origen"],
             "origenes": s["origenes"], "contenido": s["contenido"], "no_consta": s["no_consta"],
             "aporte": s.get("aporte", False), "estado_aprobacion": "borrador", "correcciones": []}
            for s in entrega["secciones"]]


def _derivar(raiz, entrega: Dict[str, Any], historial: List[Dict[str, Any]]) -> Dict[str, Any]:
    tabla = _tabla(raiz, entrega)
    secciones = _secciones(entrega)
    conclusiones: List[Dict[str, Any]] = []
    por_id = {e["id"]: e for e in tabla}
    por_nombre = {s["nombre"]: s for s in secciones}
    for ev in historial:
        if ev["tipo"] == "correccion" and ev.get("entrada") in por_id:
            e = por_id[ev["entrada"]]
            e[ev["campo"]] = ev["nuevo"]
            e["correcciones"].append({k: ev[k] for k in ("autor", "fecha", "campo", "anterior", "nuevo", "motivo")})
        elif ev["tipo"] == "correccion" and ev.get("seccion") in por_nombre:
            s = por_nombre[ev["seccion"]]
            s["contenido"] = ev["nuevo"]
            s["estado_aprobacion"] = "revisado"
            s["correcciones"].append({k: ev[k] for k in ("autor", "fecha", "anterior", "nuevo", "motivo")})
        elif ev["tipo"] == "resolucion" and ev["entrada"] in por_id:
            e = por_id[ev["entrada"]]
            e["correcciones"].append({"autor": ev["autor"], "fecha": ev["fecha"], "campo": "estado",
                                      "anterior": ev["anterior"], "nuevo": ev["nuevo"], "motivo": ev["motivo"]})
            e["motivo"] = ev["motivo"]
            if ev["modo"] == "corregir":
                e["corregido"] = True
            elif e["estado"] in ENLACES_ABIERTOS:
                e["estado"] = ENLACE_DECLARADO
        elif ev["tipo"] == "conclusion":
            conclusiones.append({"id": short_id("K", ev["texto"]), "texto": ev["texto"], "autor": ev["autor"],
                                 "fecha": ev["fecha"], "motivo": ev["motivo"], "nota": NOTA_CONCLUSION})
    return {"tabla": tabla, "secciones": secciones, "conclusiones": conclusiones}


def _conteos(tabla: List[Dict[str, Any]]) -> Dict[str, int]:
    n = lambda est: sum(1 for e in tabla if e["estado"] == est)  # noqa: E731
    return {"entradas": len(tabla), "verifican": n(ENLACE_VERIFICA), "no_verifican": n(ENLACE_NO_VERIFICA),
            "ilegibles": n(ENLACE_ILEGIBLE), "pendientes": n(ENLACE_PENDIENTE),
            "declarados": n(ENLACE_DECLARADO), "corregidos": sum(1 for e in tabla if e["corregido"])}


def _estado(historial: List[Dict[str, Any]]) -> str:
    return "revisado" if any(ev["tipo"] in ("correccion", "resolucion", "conclusion", "revision")
                             for ev in historial) else "borrador"


def _registro_en_blanco() -> Dict[str, Any]:
    return {"campos": list(CAMPOS_REGISTRO), "archivo": ARCHIVO_RECORRIDO, "nota": NOTA_TERCERO}


def _componer(raiz, entrega, origen, derivado, historial, avisos) -> Dict[str, Any]:
    cadena = dict(entrega["cadena"])
    cadena["S09"] = {"archivo": borrador.ARCHIVO_JSON, "sha256": origen["sha256"], "estado": entrega["estado"]}
    return {"producto": PRODUCTO, "version_esquema": VERSION_ESQUEMA, "cliente": entrega["cliente"],
            "origen": origen, "cadena": cadena, "secciones": derivado["secciones"],
            "tabla": derivado["tabla"], "conclusiones": derivado["conclusiones"],
            "conteos": _conteos(derivado["tabla"]), "registro_tercero": _registro_en_blanco(),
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


def _guardar(raiz, contenido: Dict[str, Any], evento: Dict[str, Any]) -> Dict[str, Any]:
    historial = contenido["historial"] + [evento]
    _anular_firma(raiz, historial, evento["autor"], evento["fecha"])
    entrega = borrador.entregar(raiz)
    origen = _origen(raiz, entrega)
    nuevo = _componer(raiz, entrega, origen, _derivar(raiz, entrega, historial), historial, contenido["avisos"])
    _escribir(raiz, nuevo)
    return nuevo


# --- Abrir (US1, FR-001, FR-003, FR-014) ----------------------------------------

def abrir(raiz, fecha: Optional[str] = None, autor: Optional[str] = None,
          motivo: Optional[str] = None) -> Dict[str, Any]:
    """Informe de cierre desde el borrador firmado. Sin S09 → 2; S09 sin firmar → 5; cierre
    firmado y origen cambiado → 4, salvo que el auditor decida rehacerlo con autor y motivo."""
    p = _rutas(raiz)
    entrega = _entrega(raiz)
    previo = cargar(raiz) if p["json"].exists() else None
    firmado_previo = previo is not None and estado_efectivo(raiz) == "firmado"
    if firmado_previo and _origen_cambio(raiz, previo) and not (autor and motivo):
        raise CierreError("El cierre está firmado y el borrador de origen (S09) cambió. No se "
                          "actualiza solo: para rehacerlo, el auditor lo decide con «--autor» y "
                          "«--motivo».", 4)
    if not entrega["firmado"]:
        raise CierreError("el borrador de S09 no está firmado: el cierre exige un borrador "
                          "aprobado por el auditor", 5)
    origen = _origen(raiz, entrega)
    avisos: List[str] = []
    if previo is None:
        historial: List[Dict[str, Any]] = [{
            "tipo": "propuesta", "autor": RESPONSABLE_HERRAMIENTA, "fecha": fecha or now_iso(),
            "motivo": "Informe de cierre a partir del borrador firmado de S09."}]
    else:
        historial = list(previo["historial"])
        if _origen_cambio(raiz, previo):
            avisos.append("Cambió el borrador de origen (S09) desde la versión anterior del cierre.")
    contenido = _componer(raiz, entrega, origen, _derivar(raiz, entrega, historial), historial, avisos)
    if firmado_previo and alcance.serializar(contenido) != p["json"].read_bytes():
        if not (autor and motivo):
            raise CierreError("El cierre está firmado y el recorrido recalculado cambió (un enlace "
                              "dejó de verificar o el origen cambió). No se actualiza solo: revise "
                              "con «cierre verificar» y, para rehacerlo, decida con «--autor» y «--motivo».", 4)
        _anular_firma(raiz, historial, _autor(autor), fecha or now_iso(), _texto_libre(motivo, "el motivo"))
        contenido = _componer(raiz, entrega, origen, _derivar(raiz, entrega, historial), historial, avisos)
    _escribir(raiz, contenido)
    return contenido


# --- Corregir, resolver, concluir, revisar, firmar (US2, US3, FR-006/7/8) -------

def _entrada(contenido: Dict[str, Any], entrada: str) -> Dict[str, Any]:
    e = next((x for x in contenido["tabla"] if x["id"] == entrada), None)
    if e is None:
        raise CierreError(f"no existe la entrada {entrada}")
    return e


def corregir(raiz, entrada: Optional[str], valor: str, motivo: str, autor: str,
             fecha: Optional[str] = None, campo: str = "afirmacion",
             seccion: Optional[str] = None) -> Dict[str, Any]:
    """Corrige la afirmación o la sección (agrupación) de una entrada de la tabla, o la
    redacción de una sección del informe (`seccion`). Se rechaza si contradice el borrador
    firmado: no puede omitir identificadores, huellas ni rutas, ni introducir conteos."""
    motivo = _texto_libre(motivo, "el motivo")
    autor = _autor(autor)
    contenido = _cargar_vigente(raiz)
    huella = contenido["origen"]["sha256"]
    entrega = borrador.entregar(raiz)
    if seccion:
        nuevo = _texto_largo(valor, "el valor nuevo")
        original = next((s for s in entrega["secciones"] if s["nombre"] == seccion), None)
        if original is None:
            raise CierreError(f"no existe la sección {seccion}")
        problemas = borrador.contradicciones(original["contenido"], nuevo, huella)
        if problemas:
            raise CierreError("la corrección contradice el borrador firmado: " + "; ".join(problemas))
        actual = next(s for s in contenido["secciones"] if s["nombre"] == seccion)
        ev = {"tipo": "correccion", "autor": autor, "fecha": fecha or now_iso(), "seccion": seccion,
              "campo": "contenido", "anterior": actual["contenido"], "nuevo": nuevo, "motivo": motivo}
        return next(s for s in _guardar(raiz, contenido, ev)["secciones"] if s["nombre"] == seccion)
    if campo not in CAMPOS_ENTRADA:
        raise CierreError(f"campo no corregible: {campo} (use {', '.join(CAMPOS_ENTRADA)})")
    e = _entrada(contenido, _exigir(entrada, "la entrada"))
    if campo == "seccion":
        nuevo = _exigir(valor, "el valor nuevo")
        nombres = [s["nombre"] for s in contenido["secciones"]]
        if nuevo not in nombres:
            raise CierreError(f"sección no válida: {nuevo} (use {', '.join(nombres)})")
    else:
        nuevo = _texto_largo(valor, "el valor nuevo")
        original = next(x for x in entrega["enlaces"] if x["id"] == e["enlace"])["afirmacion"]
        problemas = borrador.contradicciones(original, nuevo, e["huella_esperada"] or huella)
        if problemas:
            raise CierreError("la corrección contradice el borrador firmado: " + "; ".join(problemas))
    ev = {"tipo": "correccion", "autor": autor, "fecha": fecha or now_iso(), "entrada": e["id"],
          "campo": campo, "anterior": e[campo], "nuevo": nuevo, "motivo": motivo}
    return _entrada(_guardar(raiz, contenido, ev), e["id"])


def resolver(raiz, entrada: str, motivo: str, autor: str, fecha: Optional[str] = None,
             modo: str = "declarar") -> Dict[str, Any]:
    """Resuelve un enlace abierto: «declarar» lo deja declarado con motivo; «corregir» exige que,
    tras restaurar el auditor los bytes, el enlace vuelva a verificar (queda contado como
    corregido). Ningún pendiente se presenta como verificado."""
    motivo = _texto_libre(motivo, "el motivo")
    autor = _autor(autor)
    if modo not in MODOS_RESOLUCION:
        raise CierreError(f"modo no válido: {modo} (use {', '.join(MODOS_RESOLUCION)})")
    contenido = _cargar_vigente(raiz)
    e = _entrada(contenido, entrada)
    ahora = recalcular(raiz, e)
    if modo == "declarar":
        if ahora["estado"] not in ENLACES_ABIERTOS:
            raise CierreError(f"la entrada {entrada} {ahora['estado']}: no hay nada que declarar")
        anterior, nuevo = ahora["estado"], ENLACE_DECLARADO
    else:
        if e["estado"] not in ENLACES_ABIERTOS:
            raise CierreError(f"la entrada {entrada} está «{e['estado']}» en el cierre guardado: no hay "
                              "enlace abierto que corregir")
        if ahora["estado"] != ENLACE_VERIFICA:
            raise CierreError(f"la entrada {entrada} sigue «{ahora['estado']}» ({ahora['causa']}): "
                              "restaure los bytes antes de darla por corregida, o declárela")
        anterior, nuevo = e["estado"], ENLACE_VERIFICA
    ev = {"tipo": "resolucion", "modo": modo, "autor": autor, "fecha": fecha or now_iso(),
          "entrada": entrada, "anterior": anterior, "nuevo": nuevo, "motivo": motivo}
    return _entrada(_guardar(raiz, contenido, ev), entrada)


def concluir(raiz, texto: str, motivo: str, autor: str, fecha: Optional[str] = None) -> Dict[str, Any]:
    """Conclusión del auditor (FR-006): queda como su texto, identificado como tal; pasa por el
    filtro y no puede introducir conteos que no consten en el borrador firmado."""
    texto = _texto_largo(texto, "la conclusión")
    motivo = _texto_libre(motivo, "el motivo")
    autor = _autor(autor)
    contenido = _cargar_vigente(raiz)
    base = "\n".join(s["contenido"] for s in contenido["secciones"])
    problemas = [x for x in borrador.contradicciones(base, texto, contenido["origen"]["sha256"]) if "introduce" in x]
    if problemas:
        raise CierreError("la conclusión contradice el borrador firmado: " + "; ".join(problemas))
    ev = {"tipo": "conclusion", "autor": autor, "fecha": fecha or now_iso(), "texto": texto, "motivo": motivo}
    return _guardar(raiz, contenido, ev)["conclusiones"][-1]


def revisar(raiz, autor: str, motivo: str, fecha: Optional[str] = None) -> Dict[str, Any]:
    motivo = _texto_libre(motivo, "el motivo")
    autor = _autor(autor)
    contenido = _cargar_vigente(raiz)
    return _guardar(raiz, contenido, {"tipo": "revision", "autor": autor,
                                      "fecha": fecha or now_iso(), "motivo": motivo})


def _abiertas(raiz, contenido: Dict[str, Any]) -> List[str]:
    """Entradas abiertas recalculadas ahora (no solo las guardadas)."""
    salida = []
    for e in contenido["tabla"]:
        if e["estado"] == ENLACE_DECLARADO:
            continue
        if e["estado"] in ENLACES_ABIERTOS or recalcular(raiz, e)["estado"] in ENLACES_ABIERTOS:
            salida.append(e["id"])
    return salida


def firmar(raiz, firmante: str, motivo: str, fecha: Optional[str] = None) -> Dict[str, Any]:
    """Única vía a «firmado» (FR-008). Exige «revisado» y el recorrido sin enlaces sin resolver."""
    firmante = enmascarar(alcance.limpiar(_exigir(firmante, "el nombre del firmante")))
    motivo = _texto_libre(motivo, "la justificación de la firma")
    contenido = _cargar_vigente(raiz)
    if contenido["estado_aprobacion"] != "revisado":
        raise CierreError("solo se firma un cierre «revisado»: registre una corrección o una revisión")
    abiertos = _abiertas(raiz, contenido)
    if abiertos:
        raise CierreError("no se puede firmar con enlaces sin resolver (corríjalos o declárelos): "
                          + ", ".join(abiertos))
    p = _rutas(raiz)
    firma = {"archivo": ARCHIVO_JSON, "sha256": sha256_file(p["json"]), "firmante": firmante,
             "fecha": fecha or now_iso(), "motivo": motivo,
             "entradas_al_firmar": len(contenido["tabla"]), "conteos_al_firmar": contenido["conteos"],
             "conclusiones_al_firmar": len(contenido["conclusiones"]), "nota": NOTA_FIRMA}
    p["firma"].write_bytes(alcance.serializar(firma))
    escribir_vista(raiz)
    return firma


# --- Registro del recorrido del tercero (US4, FR-013) ----------------------------

def cargar_recorrido(raiz) -> Dict[str, Any]:
    ruta = _rutas(raiz)["recorrido"]
    if not ruta.exists():
        return {"producto": PRODUCTO, "archivo_cierre": ARCHIVO_JSON, "registros": [], "nota": NOTA_TERCERO}
    return json.loads(ruta.read_bytes().decode("utf-8"))


def registrar(raiz, tercero: str, observaciones: str, recorridos: int, verificados: int,
              no_verificados: Optional[List[str]] = None, entendido: Optional[bool] = None,
              fecha: Optional[str] = None) -> Dict[str, Any]:
    """Registra lo que declara el tercero tras recorrer el informe FIRMADO. La herramienta no
    simula el recorrido: solo valida los conteos, anota las discrepancias (enlaces que el
    tercero no verificó y la herramienta da por sanos) y lo guarda fuera de la firma."""
    tercero_l = enmascarar(alcance.limpiar(_exigir(tercero, "el nombre del tercero")))
    obs = _texto_libre(observaciones, "las observaciones")
    contenido = _cargar_vigente(raiz)
    if estado_efectivo(raiz) != "firmado":
        raise CierreError("el tercero recorre el informe firmado: firme el cierre antes de registrar el recorrido")
    no_ver = sorted(set(no_verificados or []))
    ids = {e["id"]: e for e in contenido["tabla"]}
    desconocidos = [x for x in no_ver if x not in ids]
    if desconocidos:
        raise CierreError("entradas inexistentes en la tabla: " + ", ".join(desconocidos))
    if recorridos < 0 or verificados < 0 or recorridos > len(ids):
        raise CierreError(f"conteos no válidos: el informe tiene {len(ids)} entradas")
    if verificados + len(no_ver) > recorridos:
        raise CierreError("conteos no válidos: verificados más no verificados superan los recorridos")
    discrepancias = [x for x in no_ver if recalcular(raiz, ids[x])["estado"] == ENLACE_VERIFICA]
    p = _rutas(raiz)
    reg = {"tercero": tercero_l, "fecha": fecha or now_iso(), "cierre_sha256": sha256_file(p["json"]),
           "recorridos": recorridos, "verificados": verificados, "no_verificados": no_ver,
           "pendientes": recorridos - verificados - len(no_ver), "entendido": entendido,
           "observaciones": obs, "discrepancias": discrepancias,
           "conteos_herramienta": dict(contenido["conteos"]), "nota": NOTA_TERCERO}
    rec = cargar_recorrido(raiz)
    rec["registros"].append(reg)
    p["recorrido"].write_bytes(alcance.serializar(rec))
    escribir_vista(raiz)
    return reg


# --- Verificar (FR-009) ----------------------------------------------------------

def verificar(raiz) -> Dict[str, Any]:
    p = _rutas(raiz)
    if not p["json"].exists():
        raise CierreError(f"no existe {ARCHIVO_JSON}", 2)
    actual = sha256_file(p["json"])
    ilegible = False
    try:
        contenido = cargar(raiz)
    except ValueError:
        contenido = {"tabla": [], "origen": {}}
        ilegible = True
    entrega_ok = True
    borrador_firmado = None
    if contenido.get("origen"):
        entrega_ok = not _origen_cambio(raiz, contenido)
        try:
            borrador_firmado = borrador.entregar(raiz)["firmado"]
        except Exception:
            borrador_firmado = False
    enlaces_rotos = []
    abiertos = []
    for e in contenido["tabla"]:
        ahora = recalcular(raiz, e)
        if e["estado"] == ENLACE_DECLARADO:
            continue
        if ahora["estado"] in ENLACES_ABIERTOS:
            abiertos.append(e["id"])
            if e["estado"] == ENLACE_VERIFICA:
                enlaces_rotos.append({"id": e["id"], "ficha": e["ficha"], "causa": ahora["causa"]})
    v: Dict[str, Any] = {"sha256_actual": actual, "sha256_firmado": None, "huella_ok": None,
                         "entrega_ok": entrega_ok, "borrador_firmado": borrador_firmado,
                         "enlaces_abiertos": abiertos, "enlaces_rotos": enlaces_rotos,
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
    rec = cargar_recorrido(raiz)
    v["recorridos_registrados"] = len(rec["registros"])
    v["recorridos_sobre_otra_version"] = sum(1 for x in rec["registros"] if x["cierre_sha256"] != actual)
    if ilegible:
        v.update(estado="revisado (json ilegible)", estado_informado="revisado (json ilegible)",
                 integro=False, codigo=3)
        return v
    origen_mal = not entrega_ok or borrador_firmado is False
    partes = []
    if abiertos:
        partes.append("enlaces sin resolver")
    if origen_mal:
        partes.append("origen cambiado")
    v["estado_informado"] = v["estado"] + (" con " + " y con ".join(partes) if partes else "")
    if v["huella_ok"] is False:
        v["codigo"] = 3
    elif origen_mal:
        v["codigo"] = 4
    elif abiertos:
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


# --- Vista legible (FR-012, principio VIII) --------------------------------------

def _celda(t: Any) -> str:
    return str(t if t not in (None, "") else "—").replace("|", "\\|").replace("\n", " ")


def vista(raiz) -> str:
    contenido = cargar(raiz)
    v = verificar(raiz)
    estado = estado_efectivo(raiz)
    c = contenido["conteos"]
    L: List[str] = [f"# Informe de cierre — {contenido['cliente']}", "",
                    "> Producto de la herramienta C4A: propone; el auditor corrige y firma.",
                    f"> {NOTA_CIERRE}",
                    "> Publicar o entregar este informe es decisión del dueño: el cierre lo deja listo "
                    "y firmado, no lo ejecuta.", "",
                    f"- Estado: {estado} · huella `{v['sha256_actual']}`",
                    f"- Verificación: {v['estado_informado']}",
                    f"- Origen: `{contenido['origen']['archivo']}` (huella `{contenido['origen']['sha256']}`, "
                    f"firma del borrador `{contenido['origen']['firma_sha256']}`)", ""]
    for a in contenido["avisos"]:
        L.append(f"- Aviso: {a}")
    L += ["## Cadena S01–S09", "", "| Sprint | Entrega | Estado | Huella |", "|---|---|---|---|"]
    for s, x in contenido["cadena"].items():
        L.append(f"| {s} | `{x['archivo']}` | {_celda(x['estado'])} | `{x['sha256']}` |")
    for i, s in enumerate(contenido["secciones"], 1):
        L += ["", f"## {i}. {s['titulo']}", "",
              f"_Origen: {s['origen']}" + "".join(f" · `{o['archivo']}` (`{o['sha256']}`)" for o in s["origenes"])
              + (f" · correcciones en el cierre: {len(s['correcciones'])}" if s["correcciones"] else "") + "_",
              "", s["contenido"]]
    L += ["", "## Conclusiones del auditor", ""]
    if contenido["conclusiones"]:
        for k in contenido["conclusiones"]:
            L.append(f"- «{k['texto']}» — {k['autor']}, {k['fecha']}. _{k['nota']}_")
    else:
        L.append("El auditor no registró conclusiones. La herramienta no las genera.")
    L += ["", "## Anexo — Tabla de recorrido (afirmación → sección → ficha → huella)", "",
          f"Resumen del recorrido preparado: {c['entradas']} entradas · {c['verifican']} verifican · "
          f"{c['corregidos']} corregidas · {c['declarados']} declaradas · {c['no_verifican']} no verifican · "
          f"{c['ilegibles']} ilegibles · {c['pendientes']} pendientes.", "",
          "| Entrada | Afirmación | Sección | Ficha o evidencia | Huella esperada | Entrega | Estado | Causa o motivo |",
          "|---|---|---|---|---|---|---|---|"]
    for e in contenido["tabla"]:
        estado_e = e["estado"] + (" (corregida)" if e["corregido"] else "")
        L.append(f"| `{e['id']}` | {_celda(e['afirmacion'])} | {e['seccion']} | `{_celda(e['ficha'])}` | "
                 f"`{_celda(e['huella_esperada'])}` | `{_celda(e['origen'])}` | {estado_e} | "
                 f"{_celda(e['motivo'] or e['causa'])} |")
    L += ["", "Cómo verificar una huella sin la herramienta: calcular el SHA-256 del archivo citado y "
              "compararlo con la huella esperada de su fila.", "",
          "## Registro del recorrido del tercero", "", NOTA_TERCERO, "",
          "Campos: " + ", ".join(CAMPOS_REGISTRO) + f" (se guardan en `{ARCHIVO_RECORRIDO}`, fuera de la firma).", ""]
    rec = cargar_recorrido(raiz)
    if rec["registros"]:
        for x in rec["registros"]:
            L.append(f"- {x['tercero']} · {x['fecha']} · recorridos {x['recorridos']} · verificados "
                     f"{x['verificados']} · no verificados {len(x['no_verificados'])} · pendientes "
                     f"{x['pendientes']} · entendió sin haber estado en la sala: "
                     f"{'sí' if x['entendido'] else ('no' if x['entendido'] is False else 'no declarado')}"
                     + (f" · discrepancias con la herramienta: {', '.join(x['discrepancias'])}"
                        if x["discrepancias"] else "")
                     + ("" if x["cierre_sha256"] == v["sha256_actual"] else " · (sobre otra versión del informe)")
                     + f" · observaciones: {x['observaciones']}")
    else:
        L.append("En blanco: el recorrido lo ejecuta un tercero sobre el informe firmado y se registra "
                 "con «cierre registrar» (la herramienta no lo simula).")
    L += ["", "## Historial", "", "| Tipo | Autor | Fecha | Objeto | Motivo |", "|---|---|---|---|---|"]
    for ev in contenido["historial"]:
        L.append(f"| {ev['tipo']} | {_celda(ev['autor'])} | {_celda(ev['fecha'])} | "
                 f"{_celda(ev.get('entrada') or ev.get('seccion'))} | {_celda(ev.get('motivo'))} |")
    return "\n".join(L) + "\n"


def escribir_vista(raiz) -> Path:
    p = _rutas(raiz)
    p["md"].write_bytes(vista(raiz).encode("utf-8"))
    return p["md"]
