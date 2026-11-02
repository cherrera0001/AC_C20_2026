"""Carga y validación de la configuración de un encargo de auditoría.

La config decide: qué objetivo se audita, qué entra y qué se excluye, qué
normativas aplican (no se asume que todas apliquen) y qué detectores corren.

Perfil normativo por encargo (M3): en vez de listar «normativas», la config puede
elegir «perfil_normativo» (knowledge/perfiles_normativos.json); solo esas
normativas se correlacionan y aparecen en las matrices. «aplicabilidad_legal»
registra, por ley, el fundamento de aplicabilidad que declara el encargo; sin él
el artículo legal queda con aplicabilidad VALIDAR (principio IV).
Formato JSON (sin dependencias de YAML) para que sea reproducible en cualquier
máquina con Python estándar.
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

_KNOWLEDGE = Path(__file__).resolve().parent / "knowledge"


def _load_json(path: Path) -> Dict[str, Any]:
    with open(path, "r", encoding="utf-8") as fh:
        return json.load(fh)


@dataclass
class Config:
    raw: Dict[str, Any]
    config_path: Path
    target: Path
    output_root: Path
    include_ext: List[str]
    exclude_dirs: List[str]
    exclude_globs: List[str]
    max_file_bytes: int
    max_files: int
    normativas: List[str]
    detectors: List[str]
    audit_name: str
    auditor: str
    person: str
    read_only: bool = True
    perfil_normativo: str = ""
    aplicabilidad_legal: Dict[str, str] = field(default_factory=dict)
    fecha_referencia: str = ""          # AAAA-MM-DD: fecha a la que se juzga si una ley rige
    controles_matriz: str = "seleccion"  # seleccion | anexo-a

    # catálogos de conocimiento (cargados una vez)
    cwe: Dict[str, Any] = field(default_factory=dict)
    cwe_map: Dict[str, Any] = field(default_factory=dict)
    controls: Dict[str, Any] = field(default_factory=dict)
    norm_catalog: Dict[str, Any] = field(default_factory=dict)
    iso_catalog: Dict[str, Any] = field(default_factory=dict)   # Anexo A completo (93)
    nist_csf: Dict[str, Any] = field(default_factory=dict)      # NIST CSF 2.0
    leyes: Dict[str, Any] = field(default_factory=dict)         # artículos Ley 21.663 / 21.719
    perfiles: Dict[str, Any] = field(default_factory=dict)      # perfiles normativos

    @property
    def phase(self) -> Dict[str, Path]:
        r = self.output_root
        return {
            "plan": r / "01_plan",
            "evidencia": r / "02_evidencia",
            "hallazgos": r / "03_hallazgos",
            "informe": r / "04_informe",
            "evidence_raw": r / "evidence",
            "state": r / ".c4a",
        }


def load(config_path: str | Path) -> Config:
    config_path = Path(config_path).resolve()
    raw = _load_json(config_path)

    base = config_path.parent
    target = Path(raw["target"]).expanduser()
    if not target.is_absolute():
        target = (base / target).resolve()
    target = target.resolve()

    out = Path(raw.get("output_root", ".")).expanduser()
    if not out.is_absolute():
        out = (base / out).resolve()
    out = out.resolve()

    scope = raw.get("scope", {})
    perfiles = _load_json(_KNOWLEDGE / "perfiles_normativos.json")
    perfil = raw.get("perfil_normativo", "") or ""
    normativas = raw.get("normativas", ["ISO-27001"])
    if perfil:
        if perfil.startswith("_") or perfil not in perfiles:
            disponibles = [k for k in perfiles if not k.startswith("_")]
            raise ValueError(f"perfil_normativo desconocido: {perfil} (disponibles: {disponibles})")
        del_perfil = list(perfiles[perfil]["normativas"])
        if "normativas" in raw and set(raw["normativas"]) != set(del_perfil):
            raise ValueError("la config declara «normativas» y «perfil_normativo» distintos: "
                             "deje solo uno o hágalos coincidir")
        normativas = del_perfil
    cfg = Config(
        raw=raw,
        config_path=config_path,
        target=target,
        output_root=out,
        include_ext=[e.lower() for e in scope.get("include_ext", [])],
        exclude_dirs=scope.get("exclude_dirs", [
            ".git", "node_modules", "dist", "build", ".turbo", ".next",
            "vendor", "__pycache__", ".venv", "venv", ".mypy_cache", "coverage",
        ]),
        exclude_globs=scope.get("exclude_globs", []),
        max_file_bytes=int(scope.get("max_file_bytes", 2_000_000)),
        max_files=int(scope.get("max_files", 20_000)),
        normativas=normativas,
        detectors=raw.get("detectors", ["all"]),
        audit_name=raw.get("audit_name", "Auditoría C4A"),
        auditor=raw.get("auditor", ""),
        person=raw.get("person", raw.get("auditor", "")),
        read_only=bool(scope.get("read_only", True)),
        perfil_normativo=perfil,
        aplicabilidad_legal=dict(raw.get("aplicabilidad_legal", {}) or {}),
        fecha_referencia=str(raw.get("fecha_referencia", "") or
                             datetime.now(timezone.utc).strftime("%Y-%m-%d")),
        controles_matriz=str(raw.get("controles_matriz", "seleccion")),
    )
    cfg.perfiles = perfiles

    cfg.cwe = _load_json(_KNOWLEDGE / "cwe.json")
    cfg.cwe_map = _load_json(_KNOWLEDGE / "cwe_map.json")
    cfg.controls = _load_json(_KNOWLEDGE / "controls_iso27001.json")
    cfg.norm_catalog = _load_json(_KNOWLEDGE / "normativas.json")
    cfg.iso_catalog = _load_json(_KNOWLEDGE / "iso27001_2022_anexo_a.json")
    cfg.nist_csf = _load_json(_KNOWLEDGE / "nist_csf_2_0.json")
    cfg.leyes = _load_json(_KNOWLEDGE / "leyes_cl.json")

    _validate(cfg)
    return cfg


def _validate(cfg: Config) -> None:
    if not cfg.target.exists():
        raise ValueError(f"el objetivo no existe: {cfg.target}")
    if not cfg.target.is_dir():
        raise ValueError(f"el objetivo no es un directorio: {cfg.target}")
    unknown = [n for n in cfg.normativas if n not in cfg.norm_catalog]
    if unknown:
        raise ValueError(f"normativas desconocidas en config: {unknown}")
    if cfg.controles_matriz not in ("seleccion", "anexo-a"):
        raise ValueError("controles_matriz debe ser «seleccion» o «anexo-a»")
    otras = [k for k in cfg.aplicabilidad_legal if k not in cfg.leyes or k.startswith("_")]
    if otras:
        raise ValueError(f"aplicabilidad_legal declara leyes sin catálogo: {otras}")
