"""FIXTURE SINTÉTICO — no es el ejercicio. Insumos para las pruebas de S10 — El cierre.

Rotulado como fixture (principio III de la constitución): el resultado demuestra la
herramienta, no audita el objetivo. Construye la cadena S01–S09 sintética (borrador de S09
firmado por defecto) y ofrece ayudas para romper un enlace del recorrido.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any, Dict

import borrador_fixtures as bfx
from c4a import borrador, cierre

ROTULO = bfx.ROTULO
ACTIVO = bfx.ACTIVO
FECHA = bfx.FECHA
alterar = bfx.alterar
huellas = bfx.huellas


def construir(raiz: Path, *, borrador_json: bool = True, firmado: bool = True) -> Path:
    """Repositorio temporal con el borrador de S09 sintético (firmado por defecto)."""
    bfx.construir(raiz)
    if not borrador_json:
        return raiz
    borrador.abrir(raiz, fecha=FECHA)
    if firmado:
        borrador.revisar(raiz, "Auditor Sintético", "revisión sintética", FECHA)
        borrador.firmar(raiz, "Auditor Sintético", "firma sintética", FECHA)
    return raiz


def entrada(raiz: Path, tipo: str = "evidencia") -> Dict[str, Any]:
    """Primera entrada de la tabla del tipo pedido (evidencia, ficha o entrega)."""
    return next(e for e in cierre.cargar(raiz)["tabla"] if e["tipo"] == tipo)


def firmar_cierre(raiz: Path) -> None:
    cierre.revisar(raiz, "Auditor Sintético", "revisión sintética", FECHA)
    cierre.firmar(raiz, "Auditor Sintético", "firma sintética", FECHA)
