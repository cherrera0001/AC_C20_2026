"""FIXTURE SINTÉTICO — no es el ejercicio. Insumos para las pruebas de S09 — El borrador.

Rotulado como fixture (principio III de la constitución): el resultado demuestra la
herramienta, no audita el objetivo. Dos cadenas S01–S08 sintéticas:
  - `construir`: N_RIESGOS riesgos citados con evidencia copiada y N_VACIOS vacíos;
  - `construir_sin_riesgos`: registro sin hechos (cero riesgos), para las partes «no consta».
"""
from __future__ import annotations

from pathlib import Path
from typing import Dict

import frases_fixtures as ffx
import registro_fixtures as rfx
from c4a import borrador, cita, encargo, enunciado, frases, lista, perfil, registro
from c4a.util import sha256_file

ROTULO = ffx.ROTULO
ACTIVO = ffx.ACTIVO
FECHA = ffx.FECHA
N_RIESGOS = ffx.N_RIESGOS
N_VACIOS = ffx.N_VACIOS
PREVIOS_04 = ("informe_tecnico.md", "resumen_ejecutivo.md", "plan_remediacion.md", "matriz_normativas.md",
              "mapa.html", "hallazgos.sarif.json", "README.md", "PLANTILLA_CIERRE_C4A.md")


def _previos(raiz: Path) -> None:
    """Archivos previos de 04_informe/ (corrida anterior de la plataforma): no se tocan (FR-011)."""
    carpeta = raiz / "04_informe"
    carpeta.mkdir(parents=True, exist_ok=True)
    for nombre in PREVIOS_04:
        (carpeta / nombre).write_text(f"{ROTULO}\nproducto previo {nombre}\n", encoding="utf-8")


def construir(raiz: Path, *, frases_json: bool = True, firmado: bool = False,
              frases_firmadas: bool = False) -> Path:
    """Repositorio temporal con la cadena S01–S08 sintética. `firmado` deja el borrador
    abierto, revisado y firmado; `frases_firmadas` firma antes la entrega de S08."""
    ffx.construir(raiz)
    _previos(raiz)
    if not frases_json:
        return raiz
    frases.abrir(raiz, fecha=FECHA)
    if frases_firmadas:
        frases.revisar(raiz, "Auditor Sintético", "revisión sintética", FECHA)
        frases.firmar(raiz, "Auditor Sintético", "firma sintética", FECHA)
    if firmado:
        borrador.abrir(raiz, fecha=FECHA)
        borrador.revisar(raiz, "Auditor Sintético", "revisión sintética", FECHA)
        borrador.firmar(raiz, "Auditor Sintético", "firma sintética", FECHA)
    return raiz


def construir_sin_riesgos(raiz: Path) -> Path:
    """Cadena S01–S08 sintética con un registro sin hechos: cero riesgos, solo vacíos."""
    rfx.construir(raiz)
    _previos(raiz)
    registro.abrir(raiz)
    for modulo in (enunciado, cita, perfil, lista, encargo, frases):
        modulo.abrir(raiz, fecha=FECHA)
    return raiz


def alterar(ruta: Path, posicion: int = 10) -> None:
    datos = bytearray(ruta.read_bytes())
    datos[min(posicion, len(datos) - 1)] ^= 0x01
    ruta.write_bytes(bytes(datos))


def huellas(carpeta: Path) -> Dict[str, str]:
    return {p.name: sha256_file(p) for p in sorted(carpeta.iterdir()) if p.is_file()}


def cambiar_frases(raiz: Path) -> None:
    """Las frases de S08 cambian: una corrección del auditor sobre la frase de gerencia."""
    texto = frases.cargar(raiz)["frases"]["gerencia"]["texto"]
    frases.corregir(raiz, "gerencia", texto + " Aclaración sintética del auditor.", "aclarar",
                    "Auditor Sintético", FECHA)
