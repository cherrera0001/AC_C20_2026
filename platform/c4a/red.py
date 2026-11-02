"""Fase de red — PREPARADA, CERRADA. En este trabajo NUNCA ejecuta tráfico.

Issues #35 y #36. Especificación: `docs/ESPEC_COMPUERTA_RED.md`.

Este módulo no abre sockets, no lanza procesos y no resuelve nombres. Solo:

1. **Evalúa la compuerta** leyendo `scope/autorizacion.md` (estado FIRMADA, partes,
   rango, hosts, exclusiones, ventana con zona horaria, IP de origen, contacto de
   emergencia, firma y vigencia) y `scope/alcance.md` (§5 y §6: técnicas). No infiere
   valores: un campo faltante, ilegible o vencido cierra la compuerta con su motivo.
2. **Valida cada paso** pedido: objetivo dentro de los hosts y del rango, fuera de las
   exclusiones; técnica en la lista blanca de §6.3 y nunca en §5/§6.4.
3. **Orquesta** una sesión con un ejecutor INYECTADO. El ejecutor por defecto se
   niega a ejecutar: no existe en el paquete ningún ejecutor real. Las pruebas usan
   un ejecutor simulado.
4. **Para**: archivo de parada (`.c4a/red/STOP`) y criterio de impacto; la parada se
   registra en la cadena de custodia.
5. **Registra evidencia** con `EvidenceStore` (hash de los bytes guardados) y la sella
   en la custodia.

Nunca escribe `scope/autorizacion.md` ni `scope/alcance.md`.
"""
from __future__ import annotations

import ipaddress
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

from . import alcance as alc
from . import custodia as custodia_mod
from .evidence import SUMAS, EvidenceStore
from .util import sha256_bytes, sha256_file, short_id

AUTORIZACION = "scope/autorizacion.md"
ALCANCE = "scope/alcance.md"
PLAN = "01_plan/plan.md"
ARCHIVO_STOP = ".c4a/red/STOP"
DIR_EVIDENCIA = "evidence"

ABIERTA = "ABIERTA"
CERRADA = "CERRADA"

NOTA = ("La compuerta solo informa. Abrirla exige scope/autorizacion.md firmada, completa y "
        "vigente; este trabajo no incluye ningún ejecutor de red real.")

# --- Técnicas: catálogo canónico y lectura de scope/alcance.md -------------
# La lista blanca efectiva = técnicas del catálogo cuya expresión aparece en §6.3.
# La lista negra efectiva = PISO fijo ∪ técnicas cuya expresión aparece en §5 o §6.4.

TECNICAS_PERMITIBLES: Dict[str, Tuple[str, str]] = {
    "reconocimiento-pasivo": ("Reconocimiento pasivo", r"reconocimiento\s+pasivo"),
    "reconocimiento-activo": ("Reconocimiento activo", r"reconocimiento\s+(?:pasivo\s*/\s*)?activo"),
    "enumeracion": ("Enumeración", r"enumeraci[oó]n"),
    "escaneo-vulnerabilidades": ("Escaneo de vulnerabilidades", r"escaneo\s+de\s+vulnerabilidades"),
    "verificacion-explotabilidad-segura": ("Verificación de explotabilidad en modo seguro",
                                           r"verificaci[oó]n\s+de\s+explotabilidad\s+en\s+modo\s+seguro"),
}

TECNICAS_PROHIBIDAS: Dict[str, Tuple[str, str]] = {
    "denegacion-servicio": ("Denegación de servicio / técnica disruptiva",
                            r"denegaci[oó]n\s+de\s+servicio|\bDoS\b|disrup"),
    "pivoting": ("Pivoting fuera del rango", r"pivoting"),
    "persistencia": ("Persistencia", r"persistencia"),
    "alteracion-datos": ("Modificación, borrado o alteración de datos",
                         r"alteraci[oó]n\s+de\s+datos|modificaci[oó]n,?\s+borrado"),
    "exfiltracion": ("Exfiltración de datos", r"exfiltraci[oó]n"),
    "ingenieria-social": ("Ingeniería social / phishing", r"ingenier[ií]a\s+social|phishing"),
    "acceso-fisico": ("Acceso físico", r"acceso\s+f[ií]sico"),
}
# Piso: prohibidas aunque el texto del alcance cambie.
PISO_PROHIBIDAS = frozenset(TECNICAS_PROHIBIDAS)

# --- Criterio de impacto (scope/alcance.md §6.6) ---------------------------
# Un paso se considera con impacto si el ejecutor informa `impacto` (señal de impacto
# productivo) o `hallazgo_critico_activo`, o si el objetivo deja de responder en
# MAX_SIN_RESPUESTA pasos consecutivos. Cualquiera de los tres para la sesión.
MAX_SIN_RESPUESTA = 3

_RE_ESTADO = re.compile(r"ESTADO:\s*(NO\s+FIRMADA|FIRMADA)", re.IGNORECASE)
_RE_DIR = re.compile(r"(?<![\w.:])(?:\d{1,3}(?:\.\d{1,3}){3}(?:/\d{1,2})?|[0-9a-fA-F:]*:[0-9a-fA-F:]+(?:/\d{1,3})?)(?![\w.:])")
_RE_DESFASE = re.compile(r"(?:UTC|GMT)?\s*([+-])(\d{1,2})(?::?(\d{2}))?$", re.IGNORECASE)
_FORMATOS = ("%Y-%m-%d %H:%M", "%Y-%m-%dT%H:%M", "%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M:%S",
             "%d-%m-%Y %H:%M", "%d/%m/%Y %H:%M")
_FORMATOS_FECHA = ("%Y-%m-%d", "%d-%m-%Y", "%d/%m/%Y")

# (sección, campo, clave). Sección y campo se buscan por prefijo, sin mayúsculas.
CAMPOS_REQUERIDOS: Tuple[Tuple[str, str, str], ...] = (
    ("partes", "organización auditada", "organizacion"),
    ("partes", "representante que autoriza", "representante"),
    ("partes", "facultad para autorizar", "facultad"),
    ("partes", "auditor responsable", "auditor"),
    ("partes", "ip de origen", "ip_origen"),
    ("alcance autorizado", "rango de red objetivo", "rango"),
    ("alcance autorizado", "host(s) objetivo", "hosts"),
    ("alcance autorizado", "exclusiones", "exclusiones"),
    ("ventana temporal", "inicio", "inicio"),
    ("ventana temporal", "fin", "fin"),
    ("ventana temporal", "zona horaria", "zona_horaria"),
    ("contacto de emergencia", "nombre", "contacto"),
    ("contacto de emergencia", "vía", "contacto_via"),
    ("firma", "nombre y cargo", "firmante"),
    ("firma", "fecha", "fecha_firma"),
    ("firma", "firma", "firma"),
)


class CompuertaCerrada(Exception):
    """La sesión de red se rechaza antes de ejecutar ningún paso."""

    def __init__(self, evaluacion: Dict[str, Any]):
        super().__init__("compuerta de red CERRADA: " + "; ".join(evaluacion.get("motivos", [])))
        self.evaluacion = evaluacion
        self.codigo = 5


class EjecucionDeshabilitada(Exception):
    pass


def ejecutor_deshabilitado(paso: Dict[str, Any]) -> Dict[str, Any]:
    """Ejecutor por defecto: se niega siempre. Este trabajo no ejecuta tráfico de red."""
    raise EjecucionDeshabilitada(
        "este trabajo no ejecuta tráfico de red: no hay ejecutor real; inyecte uno solo "
        "con la autorización firmada y vigente, y bajo revisión humana")


# --- Lectura de documentos (solo lectura) ----------------------------------

def _texto(path: Path) -> Optional[str]:
    if not path.is_file():
        return None
    return path.read_bytes().decode("utf-8").replace("\r\n", "\n")


def _limpio(v: str) -> str:
    return (v or "").replace("`", "").replace("**", "").strip()


def leer_autorizacion(texto: str) -> Dict[str, Any]:
    """Campos de la autorización tal como constan. Un placeholder cuenta como ausente."""
    sec = alc.secciones(texto)
    m = _RE_ESTADO.search(sec.get("0", {}).get("texto", ""))
    estado = re.sub(r"\s+", " ", m.group(1).upper()) if m else None
    valores: Dict[str, Optional[str]] = {}
    for s_pref, c_pref, clave in CAMPOS_REQUERIDOS:
        valor = None
        for _n, s in sec.items():
            if not s["titulo"].lower().startswith(s_pref):
                continue
            for c, v in alc.campos(s["texto"]):
                if c.lower().startswith(c_pref) and not alc.es_placeholder(v):
                    valor = v
                    break
            if valor is not None:
                break
        valores[clave] = valor
    return {"estado": estado, "valores": valores}


def _redes(valor: str) -> Tuple[List[Any], List[str]]:
    redes, malas = [], []
    for tok in _RE_DIR.findall(_limpio(valor)):
        try:
            redes.append(ipaddress.ip_network(tok, strict=False))
        except ValueError:
            malas.append(tok)
    return redes, malas


def _zona(valor: str) -> Tuple[Optional[Any], Optional[str]]:
    """Zona horaria declarada → tzinfo. Sin tzdata no se adivina: se exige desfase explícito."""
    v = _limpio(valor)
    m = _RE_DESFASE.search(v)
    if m and (v.upper().startswith(("UTC", "GMT", "+", "-")) or v[: m.start()].strip() == ""):
        signo = 1 if m.group(1) == "+" else -1
        h, mi = int(m.group(2)), int(m.group(3) or 0)
        if h > 14 or mi > 59:
            return None, f"desfase horario inválido «{v}»"
        return timezone(signo * timedelta(hours=h, minutes=mi)), None
    if v.upper() in ("UTC", "Z", "GMT"):
        return timezone.utc, None
    try:
        from zoneinfo import ZoneInfo
        return ZoneInfo(v), None
    except Exception:
        return None, (f"zona horaria «{v}» no resoluble en esta estación (sin base tzdata): "
                      f"declare el desfase explícito (p. ej. UTC-03:00); no se infiere")


def _instante(valor: str, tz) -> Optional[datetime]:
    v = _limpio(valor)
    try:
        d = datetime.fromisoformat(v)
        if d.tzinfo is not None:
            return d
        return d.replace(tzinfo=tz) if tz else None
    except ValueError:
        pass
    for fmt in _FORMATOS:
        try:
            d = datetime.strptime(v, fmt)
            return d.replace(tzinfo=tz) if tz else None
        except ValueError:
            continue
    return None


def _fecha(valor: str):
    v = _limpio(valor)
    for fmt in _FORMATOS_FECHA + _FORMATOS:
        try:
            return datetime.strptime(v, fmt).date()
        except ValueError:
            continue
    try:
        return datetime.fromisoformat(v).date()
    except ValueError:
        return None


def tecnicas_del_alcance(texto_alcance: Optional[str]) -> Dict[str, Any]:
    """Lista blanca (§6.3) y negra (§5, §6.4 y piso fijo) leídas de scope/alcance.md."""
    permitidas: List[str] = []
    prohibidas = set(PISO_PROHIBIDAS)
    motivos: List[str] = []
    if texto_alcance is None:
        motivos.append(f"falta {ALCANCE}: sin lista blanca de técnicas")
        return {"permitidas": [], "prohibidas": sorted(prohibidas), "motivos": motivos}
    sec = alc.secciones(texto_alcance)
    s5 = next((s for s in sec.values() if s["titulo"].lower().startswith("fuera de alcance")), None)
    s6 = next((s for s in sec.values() if s["titulo"].lower().startswith("reglas de enganche")), None)
    items6 = [i for _r, lista in alc.bloques(s6["texto"]) for i in lista] if s6 else []
    blanca = next((_limpio(i) for i in items6 if _limpio(i).lower().startswith("técnicas permitidas")), None)
    negra = next((_limpio(i) for i in items6 if _limpio(i).lower().startswith("técnicas prohibidas")), None)
    if blanca is None:
        motivos.append(f"{ALCANCE} §6.3 no declara técnicas permitidas")
    else:
        permitidas = [k for k, (_e, rx) in TECNICAS_PERMITIBLES.items() if re.search(rx, blanca, re.I)]
    texto_negro = " ".join(filter(None, [negra, s5["texto"] if s5 else ""]))
    prohibidas |= {k for k, (_e, rx) in TECNICAS_PROHIBIDAS.items() if re.search(rx, texto_negro, re.I)}
    return {"permitidas": permitidas, "prohibidas": sorted(prohibidas), "motivos": motivos}


# --- Parada -----------------------------------------------------------------

def ruta_stop(raiz: Path) -> Path:
    return Path(raiz) / ARCHIVO_STOP


def parada_activa(raiz: Path) -> Optional[str]:
    p = ruta_stop(raiz)
    if not p.exists():
        return None
    return p.read_bytes().decode("utf-8", errors="replace").strip() or "sin motivo escrito"


def parar(raiz: Path, *, motivo: str, quien: str) -> Path:
    """Activa la parada. Cualquiera puede parar; queda en la custodia."""
    if not (motivo or "").strip() or not (quien or "").strip():
        raise ValueError("parar exige motivo y quién")
    p = ruta_stop(raiz)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(f"{quien.strip()}: {motivo.strip()}\n".encode("utf-8"))
    custodia_mod.registrar(Path(raiz) / DIR_EVIDENCIA, quien=quien, accion="parar",
                           objeto=ARCHIVO_STOP, detalle=motivo.strip())
    return p


def reanudar(raiz: Path, *, motivo: str, quien: str) -> None:
    """Retira la parada: decisión humana con motivo, registrada en la custodia."""
    if not (motivo or "").strip() or not (quien or "").strip():
        raise ValueError("reanudar exige motivo y quién (decisión humana)")
    p = ruta_stop(raiz)
    if p.exists():
        p.unlink()
    custodia_mod.registrar(Path(raiz) / DIR_EVIDENCIA, quien=quien, accion="reanudar",
                           objeto=ARCHIVO_STOP, detalle=motivo.strip())


# --- Compuerta ---------------------------------------------------------------

def evaluar(raiz, *, objetivo: Optional[str] = None, tecnica: Optional[str] = None,
            ahora: Optional[datetime] = None, ip_origen: Optional[str] = None,
            ruta_autorizacion: Optional[Path] = None, ruta_alcance: Optional[Path] = None) -> Dict[str, Any]:
    """Evalúa la compuerta de red. Solo lectura. → {resultado: ABIERTA|CERRADA, motivos, ...}."""
    raiz = Path(raiz)
    ahora = ahora or datetime.now(timezone.utc)
    if ahora.tzinfo is None:
        raise ValueError("`ahora` debe llevar zona horaria")
    p_aut = Path(ruta_autorizacion) if ruta_autorizacion else raiz / AUTORIZACION
    p_alc = Path(ruta_alcance) if ruta_alcance else raiz / ALCANCE
    motivos: List[str] = []
    t_aut = _texto(p_aut)
    huella = sha256_file(p_aut) if t_aut is not None else None

    # Fase 1 → Fase 2: la fase de red no admite la excepción del ciclo estático.
    plan = raiz / PLAN
    if not (plan.is_file() and plan.read_bytes().strip()):
        motivos.append(f"falta {PLAN} (Fase 1): la fase de red no admite excepción")

    stop = parada_activa(raiz)
    if stop:
        motivos.append(f"parada activa ({ARCHIVO_STOP}): {stop}")

    datos: Dict[str, Any] = {}
    if t_aut is None:
        motivos.append(f"falta {AUTORIZACION}")
        valores: Dict[str, Optional[str]] = {c: None for _s, _c, c in CAMPOS_REQUERIDOS}
        estado = None
    else:
        leido = leer_autorizacion(t_aut)
        estado, valores = leido["estado"], leido["valores"]
    if estado != "FIRMADA":
        motivos.append(f"estado de la autorización: {estado or 'no declarado'} (se exige FIRMADA)")
    faltan = [campo for _s, campo, clave in CAMPOS_REQUERIDOS if valores.get(clave) is None]
    if t_aut is not None and faltan:
        motivos.append("campos faltantes: " + ", ".join(faltan))

    # Rango, hosts y exclusiones
    rangos, hosts, excluidas = [], [], []
    if valores.get("rango"):
        rangos, malas = _redes(valores["rango"])
        if not rangos or malas:
            motivos.append("rango de red objetivo ilegible")
    if valores.get("hosts"):
        redes_h, malas = _redes(valores["hosts"])
        hosts = [n for n in redes_h]
        if not hosts or malas:
            motivos.append("host(s) objetivo ilegibles")
        for h in hosts:
            if rangos and not any(h.subnet_of(r) for r in rangos if h.version == r.version):
                motivos.append("un host objetivo declarado está fuera del rango declarado")
                break
    if valores.get("exclusiones"):
        excluidas, _m = _redes(valores["exclusiones"])

    # IP de origen
    origen_decl = None
    if valores.get("ip_origen"):
        toks = _RE_DIR.findall(_limpio(valores["ip_origen"]))
        try:
            origen_decl = ipaddress.ip_address(toks[0]) if len(toks) == 1 else None
        except ValueError:
            origen_decl = None
        if origen_decl is None:
            motivos.append("IP de origen del auditor ilegible (se espera una sola dirección)")
    if ip_origen is not None:
        try:
            if origen_decl is None or ipaddress.ip_address(ip_origen) != origen_decl:
                motivos.append("la IP de origen de la estación no coincide con la autorizada")
        except ValueError:
            motivos.append("IP de origen de la estación ilegible")

    # Ventana con zona horaria y vigencia
    ventana = "no informada"
    tz = None
    if valores.get("zona_horaria"):
        tz, err = _zona(valores["zona_horaria"])
        if err:
            motivos.append(err)
    if valores.get("inicio") and valores.get("fin"):
        ini, fin = _instante(valores["inicio"], tz), _instante(valores["fin"], tz)
        if ini is None or fin is None:
            motivos.append("ventana ilegible o sin zona horaria resoluble")
        elif fin <= ini:
            motivos.append("ventana inválida: el fin no es posterior al inicio")
        elif ahora < ini:
            ventana = "no vigente (aún no comienza)"
            motivos.append("ventana aún no comienza")
        elif ahora > fin:
            ventana = "vencida"
            motivos.append("ventana vencida")
        else:
            ventana = "vigente"
        datos["ventana_declarada"] = {"inicio": ini.isoformat() if ini else None, "fin": fin.isoformat() if fin else None}
        if valores.get("fecha_firma"):
            ff = _fecha(valores["fecha_firma"])
            if ff is None:
                motivos.append("fecha de firma ilegible")
            elif ff > ahora.date():
                motivos.append("firma con fecha futura")
            elif fin is not None and ff > fin.date():
                motivos.append("firma posterior al fin de la ventana")

    # Objetivo pedido
    if objetivo is not None:
        try:
            obj = ipaddress.ip_network(_limpio(objetivo), strict=False)
        except ValueError:
            obj = None
            motivos.append("objetivo no es una dirección o red literal (no se resuelven nombres: sin red)")
        if obj is not None:
            if not any(obj.version == h.version and obj.subnet_of(h) for h in hosts):
                motivos.append("objetivo fuera de los host(s) autorizados")
            if not any(obj.version == r.version and obj.subnet_of(r) for r in rangos):
                motivos.append("objetivo fuera del rango autorizado")
            if any(obj.version == e.version and obj.overlaps(e) for e in excluidas):
                motivos.append("objetivo dentro de una exclusión")

    # Técnica pedida
    tec = tecnicas_del_alcance(_texto(p_alc))
    motivos.extend(tec["motivos"])
    if tecnica is not None:
        if tecnica in tec["prohibidas"]:
            motivos.append(f"técnica prohibida «{tecnica}» ({ALCANCE} §5/§6.4)")
        elif tecnica not in tec["permitidas"]:
            motivos.append(f"técnica «{tecnica}» fuera de la lista blanca ({ALCANCE} §6.3)")

    # sin duplicados, en orden
    vistos, unicos = set(), []
    for m in motivos:
        if m not in vistos:
            vistos.add(m)
            unicos.append(m)
    return {
        "resultado": ABIERTA if not unicos else CERRADA,
        "motivos": unicos,
        "estado_declarado": estado,
        "ventana": ventana,
        "campos_faltantes": faltan,
        "tecnicas_permitidas": tec["permitidas"],
        "tecnicas_prohibidas": tec["prohibidas"],
        "huella_autorizacion": huella,
        "evaluado_en": ahora.isoformat(),
        "nota": NOTA,
        **datos,
    }


# --- Sesión con ejecutor inyectado ---------------------------------------------

Ejecutor = Callable[[Dict[str, Any]], Dict[str, Any]]


def ejecutar(raiz, pasos: Sequence[Dict[str, Any]], *, quien: str,
             ejecutor: Ejecutor = ejecutor_deshabilitado,
             reloj: Optional[Callable[[], datetime]] = None,
             ip_origen: Optional[str] = None, run_id: Optional[str] = None) -> Dict[str, Any]:
    """Ejecuta una sesión de pasos de red con `ejecutor`, tras la compuerta.

    1. Evalúa TODOS los pasos antes del primero: si alguno no pasa, rechaza la sesión
       completa (`CompuertaCerrada`) sin llamar al ejecutor.
    2. Antes de cada paso re-evalúa (ventana y parada pueden cambiar).
    3. Tras cada paso guarda la salida como evidencia (hash de los bytes guardados) y
       aplica el criterio de impacto: si hay impacto, activa la parada y se detiene.
    """
    raiz = Path(raiz)
    if not (quien or "").strip():
        raise ValueError("la sesión exige quién la ejecuta")
    reloj = reloj or (lambda: datetime.now(timezone.utc))
    pasos = list(pasos)
    if not pasos:
        raise ValueError("sesión sin pasos")
    for p in pasos:
        ev = evaluar(raiz, objetivo=p.get("objetivo"), tecnica=p.get("tecnica"), ahora=reloj(), ip_origen=ip_origen)
        if ev["resultado"] != ABIERTA:
            raise CompuertaCerrada(ev)

    inicio = reloj()
    run_id = run_id or f"RED-{inicio.strftime('%Y%m%dT%H%M%SZ')}-{short_id('', quien, inicio.isoformat(), length=4).lstrip('-')}"
    dir_ev = raiz / DIR_EVIDENCIA
    store = EvidenceStore(run_id, dir_ev, raiz)
    resultados: List[Dict[str, Any]] = []
    estado = "completada"
    detencion = None
    sin_respuesta = 0
    for i, p in enumerate(pasos, start=1):
        ev = evaluar(raiz, objetivo=p.get("objetivo"), tecnica=p.get("tecnica"), ahora=reloj(), ip_origen=ip_origen)
        if ev["resultado"] != ABIERTA:
            estado, detencion = "detenida", f"paso {i}: compuerta cerrada: " + "; ".join(ev["motivos"])
            break
        r = ejecutor(dict(p)) or {}
        salida = str(r.get("salida", ""))
        pieza = store.from_command(
            command=f"red:{p.get('tecnica')} paso {i}",
            output=salida, etype="network", responsible_role=quien,
            result=str(r.get("resumen", "")), description=str(p.get("descripcion", "")),
            relevance="fase de red autorizada", confidence="direct")
        resultados.append({"paso": i, "tecnica": p.get("tecnica"), "evidencia": pieza.id,
                           "sha256_guardado": pieza.sha256_guardado})
        sin_respuesta = sin_respuesta + 1 if r.get("sin_respuesta") else 0
        motivo_impacto = None
        if r.get("impacto"):
            motivo_impacto = "señal de impacto productivo"
        elif r.get("hallazgo_critico_activo"):
            motivo_impacto = "hallazgo crítico activo"
        elif sin_respuesta >= MAX_SIN_RESPUESTA:
            motivo_impacto = f"el objetivo no responde en {sin_respuesta} pasos consecutivos"
        if motivo_impacto:
            parar(raiz, motivo=f"criterio de impacto en paso {i}: {motivo_impacto}; escalar al contacto de emergencia",
                  quien=quien)
            estado, detencion = "detenida", motivo_impacto
            break

    store.write_manifest()
    sumas = store.run_dir / SUMAS
    custodia_mod.registrar(dir_ev, quien=quien, accion="recolectar", objeto=f"{run_id}/{SUMAS}",
                           sha256=sha256_file(sumas), detalle=f"sesión de red {estado}")
    return {"run_id": run_id, "estado": estado, "detencion": detencion, "pasos": resultados,
            "huella_sumas": sha256_bytes(sumas.read_bytes())}
