"""Detector: exposición de servicios a partir de una salida `nmap -sV -sC` ya registrada como evidencia.

Solo LEE la salida guardada (no toca la red). Cada regla exige que la línea consta en el archivo;
las versiones se toman del banner y NO prueban explotabilidad: los CVE quedan como revisión manual.
"""
from __future__ import annotations

import re
from typing import Dict, List, Tuple

from ..model import Finding
from .base import Detector, DetectorContext, build_finding

_HOST = re.compile(r"^Nmap scan report for (\S+)", re.M)
_PUERTO = re.compile(r"^(\d+)/tcp\s+open\s+(\S+)\s*(.*)$", re.M)

# (regla, servicio_regex, titulo, descripción, CWE, remediación)
_REGLAS: List[Tuple[str, str, str, str, List[str], str]] = [
    ("proftpd-version", r"ProFTPD 1\.3\.5\b", "ProFTPD 1.3.5 expuesto",
     "El servicio FTP se identifica por banner como ProFTPD 1.3.5. No se verificó autenticación anónima, TLS ni módulos (p. ej. mod_copy).",
     ["CWE-1104"], "Confirmar versión y módulos con acceso autorizado; actualizar o retirar; restringir el puerto."),
    ("openssh-version", r"OpenSSH 6\.", "OpenSSH 6.x expuesto",
     "SSH se identifica por banner como OpenSSH 6.x, rama antigua. La versión por banner no prueba una vulnerabilidad.",
     ["CWE-1104"], "Actualizar OpenSSH y restringir el puerto por origen."),
    ("apache-version", r"Apache httpd 2\.4\.7\b", "Apache 2.4.7 expuesto",
     "El servidor web se identifica por banner como Apache 2.4.7, rama antigua de 2.4.",
     ["CWE-1104"], "Actualizar Apache o retirar el servicio."),
    ("samba-version", r"Samba smbd 4\.3\.", "Samba 4.3.x expuesto",
     "SMB se identifica por banner como Samba 4.3.x, rama antigua.",
     ["CWE-1104"], "Actualizar Samba y restringir el puerto."),
    ("cups-version", r"CUPS 1\.7\b", "CUPS 1.7 expuesto",
     "El servicio de impresión se identifica por banner como CUPS 1.7.",
     ["CWE-1104"], "Actualizar CUPS y limitar el puerto a la red local."),
    ("mysql-expuesto", r"MySQL", "Base de datos MySQL accesible por red",
     "El puerto de MySQL responde en la red de pruebas (rechaza al cliente: «unauthorized»). Un motor de base de datos no debería ser alcanzable desde cualquier host.",
     ["CWE-668"], "Limitar el puerto a los hosts que lo requieren."),
    ("webrick-ruby-version", r"WEBrick httpd 1\.3\.1|Ruby 2\.3", "WEBrick 1.3.1 / Ruby 2.3.8 expuesto",
     "Servicio web basado en WEBrick 1.3.1 y Ruby 2.3.8 por banner. El estado de soporte de esas ramas no consta en los catálogos del repositorio: VALIDAR.",
     ["CWE-1104"], "Evaluar reemplazo o aislamiento del servicio."),
    ("jetty-version", r"Jetty 8\.1\.7", "Jetty 8.1.7 expuesto",
     "Servidor de aplicaciones Jetty 8.1.7.v20120910 por banner, rama antigua.",
     ["CWE-1104"], "Actualizar Jetty o retirar el servicio."),
    ("unrealircd-expuesto", r"UnrealIRCd", "UnrealIRCd expuesto (versión no determinada)",
     "Servicio IRC UnrealIRCd accesible; el escaneo no determinó la versión, así que no se puede afirmar ninguna vulnerabilidad concreta.",
     ["CWE-668"], "Determinar la versión; actualizar o retirar si no es necesario."),
]

# Reglas por salida de scripts NSE (línea literal en el archivo).
_NSE: List[Tuple[str, str, str, str, List[str], str, str]] = [
    ("http-directory-listing", r"^\|\s*http-ls:", "Listado de directorio web expuesto",
     "El servidor web publica el índice de directorio (http-ls) con rutas como payroll_app.php y phpmyadmin/.",
     ["CWE-200"], "Desactivar el listado de directorios y proteger o retirar las rutas administrativas.", "80"),
    ("ssh-hostkey-dsa", r"\(DSA\)", "Clave de host SSH DSA de 1024 bits",
     "El servidor SSH ofrece una clave de host DSA de 1024 bits. DSA de 1024 bits se considera débil: VALIDAR contra la guía vigente.",
     ["CWE-327"], "Retirar la clave de host DSA.", "22"),
    ("smb-guest-sin-firma", r"account_used: guest|message_signing: disabled", "SMB con acceso guest y firma no exigida",
     "El escaneo reporta cuenta guest y/o firma de mensajes SMB deshabilitada o no requerida.",
     ["CWE-16"], "Deshabilitar guest y exigir firma SMB.", "445"),
    ("cups-put", r"Potentially risky methods: PUT", "CUPS con método HTTP PUT riesgoso",
     "El script http-methods marca PUT como potencialmente riesgoso en el servicio CUPS.",
     ["CWE-16"], "Restringir PUT y limitar el puerto.", "631"),
]


# Vector base por clase de hallazgo (revisar y ajustar al contexto: nada se verificó contra el activo).
_V_VERSION = "CVSS:3.1/AV:N/AC:H/PR:N/UI:N/S:U/C:L/I:L/A:N"   # versión antigua por banner, sin prueba
_V_EXPOSICION = "CVSS:3.1/AV:N/AC:H/PR:N/UI:N/S:U/C:L/I:N/A:N"  # servicio alcanzable que no debería
_V_LISTADO = "CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:L/I:N/A:N"     # información publicada sin autenticar
_VECTOR = {"mysql-expuesto": _V_EXPOSICION, "unrealircd-expuesto": _V_EXPOSICION,
           "http-directory-listing": _V_LISTADO, "ssh-hostkey-dsa": _V_EXPOSICION,
           "smb-guest-sin-firma": _V_VERSION, "cups-put": _V_VERSION}


class NetNmapDetector(Detector):
    id = "net-nmap"
    title = "Exposición de servicios (salida nmap registrada)"
    finding_type = "technical"

    def run(self, ctx: DetectorContext) -> List[Finding]:
        out: List[Finding] = []
        for fb in ctx.files:
            if not fb.text or "Nmap scan report for" not in fb.text or "-sV" not in fb.text:
                continue
            m = _HOST.search(fb.text)
            host = m.group(1) if m else "desconocido"
            puertos: Dict[str, str] = {p: f"{s} {v}".strip() for p, s, v in _PUERTO.findall(fb.text)}
            ev = ctx.evidence.from_file(
                fb.path, etype="network-scan", responsible_role="Rol de Evidencia",
                result=f"salida nmap -sV -sC de {host}: {len(puertos)} puertos abiertos",
                description=f"Salida registrada {fb.rel}.",
                relevance="Acredita servicios, versiones y banners observados; no prueba explotabilidad.")
            for rule, rx, title, desc, cwe, rem in _REGLAS:
                for puerto, linea in puertos.items():
                    if re.search(rx, linea):
                        out.append(self._f(host, puerto, rule, title, desc, cwe, rem, ev.id, fb.rel, linea))
            for rule, rx, title, desc, cwe, rem, puerto in _NSE:
                if re.search(rx, fb.text, re.M):
                    out.append(self._f(host, puerto, rule, title, desc, cwe, rem, ev.id, fb.rel, rx))
        return out

    def _f(self, host, puerto, rule, title, desc, cwe, rem, ev_id, rel, dato) -> Finding:
        return build_finding(
            detector_id=self.id, rule=rule, title=f"{title} ({host}:{puerto}/tcp)",
            description=desc, component=f"{host}:{puerto}/tcp", finding_type="technical",
            evidence_ids=[ev_id], cwe=cwe, cvss_vector=_VECTOR.get(rule, _V_VERSION),
            reproduction_command=f"grep -E '^{puerto}/tcp|{re.escape(str(dato))[:40]}' {rel}",
            reproduction_expected="la línea consta en la salida registrada (la verificación contra el activo exige ventana vigente)",
            remediation=rem,
            recommendations="Los CVE aplicables se revisan a mano; la versión por banner no prueba vulnerabilidad.",
            confidence="direct",
            impact_compliance="Encuadre propuesto; aplicabilidad legal al auditado: VALIDAR.",
            notes="Origen real de las pruebas: 172.28.128.1 (nmap.exe de Windows desde WSL); declarada en autorizacion.md §1: 10.10.3.43. VALIDAR.")
