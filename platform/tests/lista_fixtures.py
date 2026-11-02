"""Insumos SINTÉTICOS para las pruebas de S06 — La lista.

FIXTURE SINTÉTICO — no es el ejercicio. Rotulado como fixture (principio III de la constitución):
su resultado demuestra la herramienta, no audita el objetivo. Reutiliza por su API pública el
registro (S02), el enunciado (S03), la cita (S04) y el perfil (S05) sintéticos, sin modificarlos.

Perfil que deja `construir` (sin opciones): 3 hechos ancla en Identificar y Proteger (superficie de
red, gestión de vulnerabilidades, cifrado en tránsito) y 2 vacíos: el dominio organizacional
(«requiere solicitud documental», Gobernar) y el activo como un todo. Con la lista abierta, los
controles CIS 1, 3, 4, 7, 12 y 13 quedan propuestos con hecho ancla y los 14, 15 y 17 quedan como
candidatos desde el alcance (solo los sugiere el vacío de Gobernar).
Opciones:
  - `incidente_tecnico=True`: un hecho en un dominio técnico (no documental) habla de respuesta a
    incidentes → el control 17 (documental) entra «pendiente-documental»;
  - `perfil_firmado=True`: el perfil queda con las seis síntesis del auditor, revisado y firmado;
  - `perfil_json=False`: no se abre el perfil (falta el producto anterior).
`aportar_documental` agrega, en el dominio organizacional (documental), un hecho con evidencia
documental sobre incidentes y reabre S03–S05 (US3 escenario 2).
"""
from __future__ import annotations

from pathlib import Path

import cita_s04_fixtures as cfx
import perfil_fixtures as pfx
from c4a import cita
from c4a import enunciado
from c4a import perfil

ROTULO = pfx.ROTULO
ACTIVO = pfx.ACTIVO
FECHA = pfx.FECHA
A = pfx.A
alterar = pfx.alterar

AFIRMACION_INCIDENTE_TECNICO = "Condición de ejemplo sobre la respuesta a incidentes observada en la plataforma"
AFIRMACION_INCIDENTE_DOCUMENTAL = "Procedimiento de respuesta a incidentes aportado como documento de ejemplo"
CONTROLES_PROPUESTOS = ("1", "3", "4", "7", "12", "13")
CANDIDATOS_ALCANCE = ("14", "15", "17")


def reabrir_cadena(raiz: Path) -> None:
    """Reabre S03, S04 y S05 (sin firma) después de un cambio en el registro."""
    enunciado.abrir(raiz, fecha=FECHA)
    cita.abrir(raiz, fecha=FECHA)
    perfil.abrir(raiz, fecha=FECHA)


def construir(raiz: Path, *, perfil_json: bool = True, perfil_firmado: bool = False,
              incidente_tecnico: bool = False) -> Path:
    """Repositorio temporal con el perfil de S05 sintético. No abre la lista."""
    pfx.construir(raiz)
    if incidente_tecnico:
        cfx._aportar(raiz, "control:1", AFIRMACION_INCIDENTE_TECNICO, "doc_incidente_tecnico.txt")
        enunciado.abrir(raiz, fecha=FECHA)
        cita.abrir(raiz, fecha=FECHA)
    if not perfil_json:
        return raiz
    perfil.abrir(raiz, fecha=FECHA)
    if perfil_firmado:
        pfx.completar_y_firmar(raiz)
    return raiz


def aportar_documental(raiz: Path) -> None:
    cfx._aportar(raiz, "control:2", AFIRMACION_INCIDENTE_DOCUMENTAL, "doc_incidente_documental.txt")
    reabrir_cadena(raiz)


def cambiar_perfil(raiz: Path) -> None:
    """Cambia la entrega de S05: una reasignación del auditor en el perfil."""
    x = next(x for s in perfil.cargar(raiz)["secciones"] for x in s["riesgos"])
    perfil.reasignar(raiz, x["cita"], "Detectar", "cambio sintético del perfil", A, FECHA)


def sacar_hecho(raiz: Path, condicion: str = pfx.AFIRMACION_RED) -> str:
    """Descarta en S04 la cita de un hecho y reabre el perfil: ese hecho deja de ser ancla vigente."""
    cid = pfx.cita_por_condicion(raiz, condicion)
    cita.descartar(raiz, cid, "sale de la entrega (sintético)", A, FECHA)
    perfil.abrir(raiz, fecha=FECHA)
    return cid
