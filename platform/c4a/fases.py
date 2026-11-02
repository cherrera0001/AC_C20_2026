"""Compuerta de fases (issue #21): la Fase 2 (Recopilar) no avanza sin el plan de la Fase 1.

`docs/AUDIT_PROMPT.md` (Fase 1) y `docs/historia_usuario.md` («Las fases respetan
el orden»): sin `01_plan/plan.md` el flujo no pasa a la Fase 2.

Excepción documentada SOLO para el ciclo estático (`c4a run`/`reproduce`, sin red):
`--sin-plan "<motivo>"`. La excepción no se infiere ni es silenciosa: exige motivo,
queda en el ledger (`params.compuerta_plan`) y en la cadena de custodia. La fase de
red (`red.py`) no admite esta excepción.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any, Dict

from .util import sha256_file

PLAN = "plan.md"
RUTA_PLAN = "01_plan/plan.md"

# Secciones que 01_plan/README.md exige al plan. Faltar una no bloquea (el plan existe),
# pero queda registrado como aviso para el auditor.
SECCIONES = {
    "objetivos": "objetivos",
    "rango": "rango",
    "criterios de severidad": "criterios",
    "controles ISO 27001": "controles",
    "obligaciones legales": "obligaciones",
}

ESTADO_PRESENTE = "plan-presente"
ESTADO_EXCEPCION = "excepcion-ciclo-estatico"
ESTADO_NO_EXIGIDA = "no-exigida (llamada de biblioteca)"

NOTA_EXCEPCION = (
    "Excepción del ciclo estático: análisis de solo lectura de archivos locales, sin red. "
    "No habilita la fase de red ni sustituye el plan; el auditor debe redactarlo."
)


class FaseBloqueada(Exception):
    codigo = 4


def _plan_valido(p: Path) -> bool:
    return p.is_file() and p.read_bytes().strip() != b""


def secciones_faltantes(p: Path) -> list:
    texto = p.read_bytes().decode("utf-8", errors="replace").lower()
    titulos = [l for l in texto.splitlines() if l.lstrip().startswith("#")]
    return [nombre for nombre, clave in SECCIONES.items() if not any(clave in t for t in titulos)]


def compuerta_plan(dir_plan: Path, *, sin_plan: str = "", quien: str = "") -> Dict[str, Any]:
    """Evalúa si la Fase 2 puede avanzar. Lanza `FaseBloqueada` si no hay plan ni excepción."""
    p = Path(dir_plan) / PLAN
    if _plan_valido(p):
        return {"estado": ESTADO_PRESENTE, "ruta": RUTA_PLAN, "sha256": sha256_file(p),
                "secciones_faltantes": secciones_faltantes(p)}
    motivo = (sin_plan or "").strip()
    if motivo:
        return {"estado": ESTADO_EXCEPCION, "ruta": RUTA_PLAN, "motivo": motivo,
                "quien": quien or "no declarado", "nota": NOTA_EXCEPCION}
    raise FaseBloqueada(
        f"Fase 2 bloqueada: falta {RUTA_PLAN} (salida de la Fase 1). Redacte el plan "
        f"(ver 01_plan/README.md) o, solo para el ciclo estático sin red, use "
        f"--sin-plan \"<motivo>\": la excepción queda registrada en el ledger.")


def estado_sin_exigir(dir_plan: Path) -> Dict[str, Any]:
    p = Path(dir_plan) / PLAN
    return {"estado": ESTADO_NO_EXIGIDA, "ruta": RUTA_PLAN, "plan_presente": _plan_valido(p)}
