"""Insumos SINTÉTICOS para las pruebas de S08 — Las dos frases (principio III).

FIXTURE SINTÉTICO — no es el ejercicio. El encargo de S07 se abre sobre la cadena sintética
S01–S06 (activo «MaquinaSintetica»): 3 riesgos y 2 vacíos (uno «sin evidencia» del activo como
un todo y uno «requiere solicitud documental»). Demuestra la herramienta; no audita el objetivo.
"""
from __future__ import annotations

from pathlib import Path

import encargo_fixtures as efx
from c4a import encargo

ROTULO = efx.ROTULO
ACTIVO = efx.ACTIVO
FECHA = efx.FECHA
N_RIESGOS = 3
N_VACIOS = 2


def construir(raiz: Path, *, encargo_json: bool = True, compuerta: bool = False) -> Path:
    """Repositorio temporal con el encargo de S07 sintético. Con `compuerta=True`, el encargo
    hereda además un vacío sintético por compuerta cerrada (N_VACIOS + 1)."""
    efx.construir(raiz)
    if encargo_json:
        # si el fixture se reconstruye sobre un encargo previo, la cadena cambia: decisión explícita
        argumentos = dict(fecha=FECHA, autor="Auditor", motivo="reconstrucción del fixture sintético")
        if compuerta:
            with efx.con_vacios(efx.VACIO_COMPUERTA):
                encargo.abrir(raiz, **argumentos)
        else:
            encargo.abrir(raiz, **argumentos)
    return raiz
