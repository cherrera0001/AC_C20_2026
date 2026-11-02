"""Insumos SINTÉTICOS para las pruebas de S07 — El encargo (principio III).

FIXTURE SINTÉTICO — no es el ejercicio. La cadena S01–S06 se construye con los fixtures de
los sprints anteriores (activo «MaquinaSintetica»); su resultado demuestra la herramienta, no
audita el objetivo.
"""
from __future__ import annotations

import contextlib
from pathlib import Path
from typing import Any, Dict, Iterator, List
from unittest import mock

import lista_fixtures as lfx
from c4a import encargo
from c4a import lista

ROTULO = lfx.ROTULO
ACTIVO = lfx.ACTIVO
FECHA = lfx.FECHA

# Vacío heredado sintético por compuerta cerrada (la cadena sintética no trae ninguno).
VACIO_COMPUERTA: Dict[str, Any] = {
    "id": "N-5170000001", "activo": "MaquinaSintetica", "resultado": "no-ejecutado",
    "motivo": "compuerta cerrada", "marcas": ["alcance pendiente"],
    "dominio": {"fila": "A-5170000001", "valor": "Dominio sintético técnico (FIXTURE SINTÉTICO)"}}


def construir(raiz: Path, *, completo: bool = True) -> Path:
    """Repositorio temporal con la cadena S01–S06 sintética completa (o sin la lista de S06)."""
    lfx.construir(raiz)
    if completo:
        lista.abrir(raiz, fecha=FECHA)
    return raiz


@contextlib.contextmanager
def con_vacios(*extra: Dict[str, Any]) -> Iterator[None]:
    """Agrega vacíos sintéticos a la entrega de S03 que lee el encargo (solo dentro del bloque)."""
    originales = encargo._entregas()

    def s03(raiz):
        e = originales["S03"](raiz)
        e = dict(e)
        e["vacios"] = list(e.get("vacios", [])) + [dict(v) for v in extra]
        return e

    def entregas() -> Dict[str, Any]:
        d = dict(originales)
        d["S03"] = s03
        return d

    with mock.patch.object(encargo, "_entregas", entregas):
        yield


def archivos_generados(raiz: Path) -> List[Path]:
    """JSON, integridad, vista y fichas del encargo."""
    plan = Path(raiz) / "01_plan"
    return sorted([p for p in plan.glob("encargo_s07*")] + list(plan.glob("encargo-*.md")))
