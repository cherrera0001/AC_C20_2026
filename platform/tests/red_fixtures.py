"""Autorizaciones SINTÉTICAS para probar la compuerta de red (#35, #36).

ROTULADO: todo lo de este archivo es ficticio. Las direcciones son del bloque de
documentación TEST-NET-3 (RFC 5737), que no se enruta en Internet; nombres,
cargos y fechas son inventados para la prueba. Ningún valor proviene ni acredita
la autorización real del laboratorio (scope/autorizacion.md sigue NO FIRMADA).
"""
from pathlib import Path

RAIZ_REPO = Path(__file__).resolve().parents[2]

RANGO = "203.0.113.0/24"        # TEST-NET-3, sintético
HOST = "203.0.113.10"           # sintético
HOST_EXCLUIDO = "203.0.113.20"  # sintético
FUERA = "198.51.100.7"          # TEST-NET-2, sintético
ORIGEN = "203.0.113.5"          # sintético

VALORES = {
    "estado": "FIRMADA — COMPUERTA ABIERTA (SINTÉTICA)",
    "organizacion": "Organización Sintética SpA",
    "representante": "Persona Sintética, Gerente Ficticio",
    "facultad": "Poder ficticio de prueba",
    "auditor": "Auditor Sintético",
    "ip_origen": f"`{ORIGEN}`",
    "rango": f"`{RANGO}` _(sintético)_",
    "hosts": f"`{HOST}` (activo sintético)",
    "incluidos": "Activo sintético único",
    "exclusiones": f"`{HOST_EXCLUIDO}` y todo lo no listado",
    "inicio": "2030-01-10 09:00",
    "fin": "2030-01-10 18:00",
    "zona": "UTC-03:00",
    "contacto": "Contacto Sintético",
    "via": "canal ficticio, 09–18 h",
    "firmante": "Persona Sintética, Gerente Ficticio",
    "fecha_firma": "2030-01-05",
    "firma": "firmado (sintético)",
}


def autorizacion(**cambios) -> str:
    v = dict(VALORES)
    v.update(cambios)
    return f"""# Autorización de pruebas — SINTÉTICA (prueba automatizada)

> **ESTADO: {v['estado']}.**

## 1. Partes

| Campo | Valor |
|---|---|
| Organización auditada | {v['organizacion']} |
| Representante que autoriza | {v['representante']} |
| Facultad para autorizar | {v['facultad']} |
| Auditor responsable | {v['auditor']} |
| IP de origen del auditor | {v['ip_origen']} |

## 2. Alcance autorizado

| Campo | Valor |
|---|---|
| Rango de red objetivo | {v['rango']} |
| Host(s) objetivo | {v['hosts']} |
| Activos explícitamente incluidos | {v['incluidos']} |
| Exclusiones | {v['exclusiones']} |

## 3. Ventana temporal

| Campo | Valor |
|---|---|
| Inicio | {v['inicio']} |
| Fin | {v['fin']} |
| Zona horaria | {v['zona']} |

## 5. Contacto de emergencia

| Campo | Valor |
|---|---|
| Nombre | {v['contacto']} |
| Vía y disponibilidad | {v['via']} |

## 6. Firma

| Campo | Valor |
|---|---|
| Nombre y cargo | {v['firmante']} |
| Fecha | {v['fecha_firma']} |
| Firma | {v['firma']} |
"""


def preparar(raiz: Path, *, plan: bool = True, alcance_real: bool = True, **cambios) -> Path:
    (raiz / "scope").mkdir(parents=True, exist_ok=True)
    (raiz / "scope" / "autorizacion.md").write_bytes(autorizacion(**cambios).encode("utf-8"))
    if alcance_real:
        # copia de solo lectura del alcance real (§5 y §6) para probar su lectura
        datos = (RAIZ_REPO / "scope" / "alcance.md").read_bytes()
        (raiz / "scope" / "alcance.md").write_bytes(datos)
    if plan:
        (raiz / "01_plan").mkdir(parents=True, exist_ok=True)
        (raiz / "01_plan" / "plan.md").write_bytes("# Plan sintético\n## Objetivos\nx\n".encode("utf-8"))
    return raiz
