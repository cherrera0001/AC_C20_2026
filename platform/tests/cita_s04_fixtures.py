"""Insumos SINTÉTICOS para las pruebas de S04 — La cita.

FIXTURE SINTÉTICO — no es el ejercicio. Rotulado como fixture (principio III de la constitución):
su resultado demuestra la herramienta, no audita el objetivo. Reutiliza el registro de S02 y el
enunciado de S03 sintéticos por su API pública, sin modificarlos.

Entrega de S03 que deja `construir`:
  - R_FIXTURE riesgos vigentes (uno de dominio técnico de red, uno de cifrado y uno de
    vulnerabilidades: dominios técnicos y de control del alcance sintético);
  - V_FIXTURE vacíos heredados («no consta» del registro);
  - con `variantes=True`, además: un riesgo descartado en S03 y un riesgo cuya evidencia se
    alteró (ninguno de los dos llega a la entrega).
`sacar_riesgo` y `cambiar_entrega` producen, después de abrir la cita, un riesgo que ya no está
en la entrega y una entrega de S03 distinta.
"""
from __future__ import annotations

from pathlib import Path
from typing import Optional

import enunciado_fixtures as efx
import registro_fixtures as rfx
from c4a import enunciado
from c4a import registro

ROTULO = efx.ROTULO
ACTIVO = efx.ACTIVO
FECHA = efx.FECHA
DIA = efx.DIA

R_FIXTURE = efx.N_HECHOS   # 3 riesgos vigentes
V_FIXTURE = efx.N_VACIOS   # 2 vacíos heredados

AFIRMACION_DESCARTADA = "Segunda condición de ejemplo en la superficie de red, descartada en S03"
AFIRMACION_ALTERADA = "Segunda condición de ejemplo de cifrado cuya evidencia se altera"
AFIRMACION_TARDIA = "Condición tardía de ejemplo que cambia la entrega de S03"


def _aportar(raiz: Path, prefijo: str, afirmacion: str, nombre: str) -> None:
    dom = rfx.fila(raiz, prefijo)
    doc = rfx.evidencia(raiz, nombre, afirmacion)
    registro.aportar(raiz, ACTIVO, dom, afirmacion, "positivo", doc, "documental", DIA,
                     "Auditor Sintético", origen="del ejercicio", fecha=FECHA)


def riesgo_por_afirmacion(raiz: Path, afirmacion: str) -> dict:
    return next(e for e in enunciado.cargar(raiz)["enunciados"] if e["hecho"]["afirmacion"] == afirmacion)


def alterar(ruta: Path, posicion: int = 0) -> None:
    """Invierte un bit de un byte del archivo (SC-004, SC-005)."""
    datos = bytearray(ruta.read_bytes())
    datos[posicion] ^= 0x01
    ruta.write_bytes(bytes(datos))


def construir(raiz: Path, *, enunciado_json: bool = True, firmado: bool = False,
              variantes: bool = False) -> Path:
    """Repositorio temporal con la entrega de S03 sintética. No abre la cita."""
    efx.construir(raiz)
    if variantes:
        _aportar(raiz, "tecnico:1", AFIRMACION_DESCARTADA, "doc_descartada.txt")
        _aportar(raiz, "tecnico:2", AFIRMACION_ALTERADA, "doc_alterada.txt")
    if not enunciado_json:
        return raiz
    enunciado.abrir(raiz, fecha=FECHA)
    if variantes:
        e = riesgo_por_afirmacion(raiz, AFIRMACION_DESCARTADA)
        enunciado.descartar(raiz, e["id"], "descarte sintético en S03", "Auditor Sintético", FECHA)
    if firmado:
        for e in enunciado.cargar(raiz)["enunciados"]:
            enunciado.corregir(raiz, e["id"], "criterio", "Criterio sintético", "x", "Auditor", FECHA)
            enunciado.corregir(raiz, e["id"], "impacto", "Impacto sintético", "x", "Auditor", FECHA)
        enunciado.revisar(raiz, "Auditor", "revisión sintética", FECHA)
        enunciado.firmar(raiz, "Auditor", "firma sintética", FECHA)
    if variantes:
        e = riesgo_por_afirmacion(raiz, AFIRMACION_ALTERADA)
        alterar(raiz / e["evidencias"][0]["copia"])
    return raiz


def sacar_riesgo(raiz: Path, riesgo_id: Optional[str] = None) -> str:
    """Descarta en S03 un riesgo vigente: deja de estar en la entrega. Devuelve su id."""
    rid = riesgo_id or enunciado.entregar(raiz)["enunciados"][0]["id"]
    enunciado.descartar(raiz, rid, "sale de la entrega (sintético)", "Auditor Sintético", FECHA)
    return rid


def cambiar_entrega(raiz: Path) -> None:
    """Un hecho tardío en S02 y una nueva apertura de S03: la entrega de S03 cambia. Si el
    enunciado está firmado, S03 no se reabre (código 4) y su entrega cambia de estado igual."""
    _aportar(raiz, "control:2", AFIRMACION_TARDIA, "doc_tardio.txt")
    try:
        enunciado.abrir(raiz, fecha=FECHA)
    except enunciado.EnunciadoError as e:
        if e.codigo != 4:
            raise
