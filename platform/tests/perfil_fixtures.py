"""Insumos SINTÉTICOS para las pruebas de S05 — El perfil.

FIXTURE SINTÉTICO — no es el ejercicio. Rotulado como fixture (principio III de la constitución):
su resultado demuestra la herramienta, no audita el objetivo. Reutiliza por su API pública el
registro de S02, el enunciado de S03 y la cita de S04 sintéticos, sin modificarlos.

Entrega de S04 que deja `construir` (sin opciones):
  - N_RIESGOS = 3 citas vigentes: superficie de red (→ Identificar), gestión de vulnerabilidades
    (→ Identificar) y cifrado en tránsito (→ Proteger), por términos del dominio y la condición;
  - N_VACIOS = 2 vacíos heredados: el activo como un todo («sin evidencia», sin función derivable)
    y el dominio organizacional («requiere solicitud documental», → Gobernar).
Opciones:
  - `compuerta_cerrada=True`: el hecho del dominio técnico de cifrado se descarta en S02, así que su
    «no consta» vuelve con el motivo «compuerta cerrada» (US3 escenario 1); quedan 2 citas y 3 vacíos;
  - `nist=True`: la cita de vulnerabilidades se corrige en S04 a NIST CSF 2.0 «DE.CM» y recibe una
    correspondencia adicional «RS.MA» (→ Detectar y Responder: un riesgo informa dos funciones);
  - `cita_firmada=True`: la cita de S04 queda revisada y firmada;
  - `cita_json=False`: no se abre la cita (falta el producto anterior).
"""
from __future__ import annotations

from pathlib import Path
from typing import Optional

import cita_s04_fixtures as cfx
import enunciado_fixtures as efx
from c4a import cita
from c4a import enunciado
from c4a import perfil
from c4a import registro

ROTULO = cfx.ROTULO
ACTIVO = cfx.ACTIVO
FECHA = cfx.FECHA
DIA = cfx.DIA
N_RIESGOS = cfx.R_FIXTURE   # 3
N_VACIOS = cfx.V_FIXTURE    # 2

AFIRMACION_RED = "Se observa una condición de ejemplo en la superficie de red"
AFIRMACION_CIFRADO = "Se buscó la condición y la evidencia muestra que no está"
AFIRMACION_VULN = "La evidencia no permite decidir si la condición se materializa"
A = "Auditor Sintético"

alterar = cfx.alterar


def cita_por_condicion(raiz: Path, condicion: str) -> str:
    return next(c["id"] for c in cita.cargar(raiz)["citas"] if c["riesgo"]["condicion"] == condicion)


def construir(raiz: Path, *, cita_json: bool = True, cita_firmada: bool = False,
              compuerta_cerrada: bool = False, nist: bool = False) -> Path:
    """Repositorio temporal con la entrega de S04 sintética. No abre el perfil."""
    efx.construir(raiz)
    if compuerta_cerrada:
        h = next(e for e in registro.cargar(raiz)["entradas"] if e.get("afirmacion") == AFIRMACION_CIFRADO)
        registro.descartar(raiz, h["id"], "descarte sintético: el dominio técnico queda sin hecho", A, FECHA)
    enunciado.abrir(raiz, fecha=FECHA)
    if not cita_json:
        return raiz
    cita.abrir(raiz, fecha=FECHA)
    if nist:
        cid = cita_por_condicion(raiz, AFIRMACION_VULN)
        cita.corregir(raiz, cid, "marco", "NIST-CSF:2.0", "lectura sintética en NIST", A, FECHA)
        cita.corregir(raiz, cid, "control", "DE.CM", "categoría sintética de monitoreo", A, FECHA)
        cita.agregar(raiz, cid, "NIST-CSF:2.0", "RS.MA", "correspondencia sintética de respuesta",
                     "segunda función sintética", A, FECHA)
    if cita_firmada:
        cita.revisar(raiz, A, "revisión sintética", FECHA)
        cita.firmar(raiz, A, "firma sintética", FECHA)
    return raiz


def completar_y_firmar(raiz: Path, firmante: str = A) -> dict:
    """Las seis síntesis del auditor, revisión y firma del perfil (ya abierto)."""
    for f in perfil.FUNCIONES:
        perfil.corregir(raiz, f, "sintesis", f"Lectura sintética del auditor para {f}", "completar", A, FECHA)
    perfil.revisar(raiz, A, "revisión sintética", FECHA)
    return perfil.firmar(raiz, firmante, "firma sintética", FECHA)


def cambiar_cita(raiz: Path, cid: Optional[str] = None) -> str:
    """Cambia la entrega de S04 descartando una cita vigente. Devuelve su id."""
    cid = cid or cita.entregar(raiz)["citas"][0]["id"]
    cita.descartar(raiz, cid, "sale de la entrega (sintético)", A, FECHA)
    return cid
