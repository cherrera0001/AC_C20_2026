"""Detector: infraestructura como código (Terraform y manifiestos de Kubernetes).

Análisis estático de archivos; nunca contacta una nube ni un clúster. Reglas
(alcance y justificación en ``platform/docs/detectores/iac.md``):

Terraform (``.tf``):
  - tf-open-ingress        ingreso desde 0.0.0.0/0 o ::/0 (CWE-668).
  - tf-public-storage      ACL pública o bloqueo de acceso público desactivado (CWE-732, CWE-200).
  - tf-encryption-disabled cifrado en reposo desactivado explícitamente (CWE-311).
  - tf-weak-transport      HTTPS/TLS no exigido o versión mínima de TLS obsoleta (CWE-319).
  - tf-public-endpoint     base de datos o servicio con acceso público (CWE-668).
  - tf-logging-disabled    registro o validación de logs desactivados (CWE-778).

Kubernetes (``.yaml``/``.yml`` con ``apiVersion`` y ``kind``):
  - k8s-privileged               contenedor privilegiado (CWE-250).
  - k8s-privilege-escalation     allowPrivilegeEscalation: true (CWE-250).
  - k8s-run-as-root              runAsUser: 0 o runAsNonRoot: false (CWE-250).
  - k8s-nonroot-not-enforced     carga sin runAsNonRoot ni runAsUser != 0 (CWE-250, indirecta).
  - k8s-host-namespace           hostNetwork/hostPID/hostIPC: true (CWE-668).
  - k8s-host-path                volumen hostPath (CWE-668).
  - k8s-dangerous-capabilities   capabilities.add con SYS_ADMIN, NET_ADMIN, ALL… (CWE-250).
  - k8s-floating-image           imagen sin tag o :latest y sin digest (CWE-829).
  - k8s-rbac-wildcard            Role/ClusterRole con "*" o binding a cluster-admin (CWE-269).

Los secretos embebidos en IaC NO se repiten aquí: los cubre ``secrets-files``.
El detector observa; la severidad la deriva el gestor de riesgo.
"""
from __future__ import annotations

import re
from typing import Dict, List, Optional, Tuple

from ..model import Finding
from ..util import has_ignore_marker
from ._fuente import emitir, enmascarar_bloques, extracto, linea_viva, sin_comentario_final
from .base import Detector, DetectorContext

_MAX_HITS = 12

# ---------------------------------------------------------------- Terraform
_TF_OPEN_CIDR = re.compile(r'"(0\.0\.0\.0/0|::/0|\*|Internet|Any)"')
_TF_EGRESS = re.compile(r'(?i)(egress|direction\s*=\s*"(EGRESS|Outbound)"|access\s*=\s*"Deny")')
_TF_INGRESS_CTX = re.compile(
    r'(?i)(ingress|security_rule|direction\s*=\s*"(INGRESS|Inbound)"|source_ranges|'
    r'source_address_prefix|cidr_ipv4|cidr_ipv6)')
_TF_CIDR_ATTR = re.compile(
    r'(?i)\b(cidr_blocks|ipv6_cidr_blocks|cidr_ipv4|cidr_ipv6|source_ranges|'
    r'source_address_prefix(es)?)\s*=')
_TF_PORTS = re.compile(
    r'(?i)\b(from_port|to_port|port_range|destination_port_ranges?|ports)\s*=\s*\[?\s*"?([^"\]\n]*)')
_ADMIN_PORTS = {21, 22, 23, 445, 1433, 3306, 3389, 5432, 5900, 6379, 9200, 27017}

_TF_LINE_RULES: List[Tuple[str, "re.Pattern", str]] = [
    ("tf-public-storage", re.compile(
        r'(?i)(\bacl\s*=\s*"(public-read|public-read-write|authenticated-read)"|'
        r'\b(block_public_acls|block_public_policy|ignore_public_acls|restrict_public_buckets)\s*=\s*false\b|'
        r'\b(allow_blob_public_access|allow_nested_items_to_be_public)\s*=\s*true\b|'
        r'\bcontainer_access_type\s*=\s*"(blob|container)")'), "direct"),
    ("tf-encryption-disabled", re.compile(
        r'(?i)\b(encrypted|storage_encrypted|encryption_enabled|enable_encryption|'
        r'encrypt_at_rest|at_rest_encryption_enabled|server_side_encryption_enabled|'
        r'infrastructure_encryption_enabled)\s*=\s*false\b'), "direct"),
    ("tf-weak-transport", re.compile(
        r'(?i)(\b(enable_https_traffic_only|https_traffic_only_enabled|ssl_enforcement_enabled|'
        r'require_ssl|enforce_ssl|transit_encryption_enabled)\s*=\s*false\b|'
        r'\bmin(imum)?_tls_version\s*=\s*"(TLS1_0|TLS1_1|1\.0|1\.1|TLSv1|TLSv1\.0|TLSv1\.1)"|'
        r'\bviewer_protocol_policy\s*=\s*"allow-all")'), "direct"),
    ("tf-public-endpoint", re.compile(
        r'(?i)\b(publicly_accessible|public_network_access_enabled|associate_public_ip_address|'
        r'map_public_ip_on_launch)\s*=\s*true\b'), "indirect"),
    ("tf-logging-disabled", re.compile(
        r'(?i)\b(enable_logging|logging_enabled|enable_log_file_validation|'
        r'access_logs_enabled|enable_log_delivery)\s*=\s*false\b'), "direct"),
]
# Las reglas de línea con confianza «direct» que dependen de contexto se rebajan.
_TF_DIRECT_ATTR = re.compile(r"(?i)\bpublicly_accessible\b")

# --------------------------------------------------------------- Kubernetes
_K8S_API = re.compile(r"^apiVersion\s*:", re.MULTILINE)
_K8S_KIND = re.compile(r"^kind\s*:\s*['\"]?(\w+)", re.MULTILINE)
_K8S_NAME = re.compile(r"^\s{2}name\s*:\s*['\"]?([\w.\-]+)", re.MULTILINE)
_WORKLOADS = {"Pod", "Deployment", "StatefulSet", "DaemonSet", "Job", "CronJob",
              "ReplicaSet", "ReplicationController"}

_K8S_LINE_RULES: List[Tuple[str, "re.Pattern", str]] = [
    ("k8s-privileged", re.compile(r"^\s*-?\s*privileged\s*:\s*['\"]?true\b", re.I), "direct"),
    ("k8s-privilege-escalation",
     re.compile(r"^\s*-?\s*allowPrivilegeEscalation\s*:\s*['\"]?true\b", re.I), "direct"),
    ("k8s-run-as-root",
     re.compile(r"^\s*-?\s*(runAsUser\s*:\s*['\"]?0['\"]?\s*$|runAsNonRoot\s*:\s*['\"]?false\b)", re.I),
     "direct"),
    ("k8s-host-namespace",
     re.compile(r"^\s*-?\s*host(Network|PID|IPC)\s*:\s*['\"]?true\b", re.I), "direct"),
    ("k8s-host-path", re.compile(r"^\s*-?\s*hostPath\s*:", re.I), "indirect"),
]
_K8S_IMAGE = re.compile(r"^\s*-?\s*image\s*:\s*['\"]?([^\s'\"#]+)")
_K8S_CAP_ADD = re.compile(r"^(\s*)-?\s*add\s*:\s*(.*)$")
_DANGEROUS_CAPS = re.compile(r"\b(SYS_ADMIN|NET_ADMIN|SYS_PTRACE|SYS_MODULE|DAC_READ_SEARCH|SYS_RAWIO|ALL)\b")
_K8S_NONROOT_OK = re.compile(r"(?m)^\s*(runAsNonRoot\s*:\s*['\"]?true\b|runAsUser\s*:\s*['\"]?[1-9]\d*)")
_K8S_LIST_KEY = re.compile(r"^(\s*)-?\s*(verbs|resources)\s*:\s*(.*)$")
_K8S_WILDCARD = re.compile(r"""['"]\*['"]""")
_K8S_CLUSTER_ADMIN = re.compile(r"^\s*name\s*:\s*['\"]?cluster-admin['\"]?\s*$")
_K8S_HOSTPATH_CRIT = re.compile(r"^\s*path\s*:\s*['\"]?(/|/etc|/root|/var/run/docker\.sock|/run/containerd[^'\"\s]*)['\"]?\s*$")

_META: Dict[str, Dict] = {
    "tf-open-ingress": {
        "titulo": "Ingreso de red abierto a Internet (Terraform)",
        "descripcion": "Una regla de entrada admite tráfico desde 0.0.0.0/0, ::/0 o «*». Es "
                       "confianza directa cuando abarca puertos administrativos o todos los puertos; "
                       "indirecta cuando son puertos de servicio (80/443) que pueden ser intencionales.",
        "cwe": ["CWE-668"], "cvss": "CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:L/I:L/A:L",
        "remediacion": "Restringir el origen a rangos conocidos (VPN, bastión, balanceador) y cerrar "
                       "puertos administrativos a Internet.",
        "recomendaciones": "Complementar con tfsec/checkov en CI; documentar con c4a:ignore las "
                           "exposiciones intencionales (p. ej. 443 de un balanceador público).",
        "cumplimiento": "A.8.20 seguridad de redes; A.8.22 segregación de redes; A.5.23 servicios en la nube.",
        "tipo": "technical", "etype": "iac",
    },
    "tf-public-storage": {
        "titulo": "Almacenamiento con acceso público (Terraform)",
        "descripcion": "El recurso de almacenamiento declara una ACL pública o desactiva el bloqueo "
                       "de acceso público; su contenido podría quedar legible desde Internet.",
        "cwe": ["CWE-732", "CWE-200"], "cvss": "CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:N/A:N",
        "remediacion": "ACL privada y bloqueo de acceso público activado; publicar contenido vía CDN "
                       "con identidad de origen.",
        "recomendaciones": "Inventariar qué datos guarda el bucket antes de asignar severidad.",
        "cumplimiento": "A.8.3 restricción de acceso a la información; A.5.23 servicios en la nube.",
        "tipo": "technical", "etype": "iac",
    },
    "tf-encryption-disabled": {
        "titulo": "Cifrado en reposo desactivado (Terraform)",
        "descripcion": "Un atributo de cifrado en reposo está explícitamente en false.",
        "cwe": ["CWE-311"], "cvss": "CVSS:3.1/AV:L/AC:H/PR:H/UI:N/S:U/C:H/I:N/A:N",
        "remediacion": "Activar el cifrado en reposo (idealmente con clave gestionada KMS/CMK).",
        "recomendaciones": "Verificar si el proveedor cifra por defecto; el atributo explícito lo anula.",
        "cumplimiento": "A.8.24 uso de criptografía.",
        "tipo": "control", "etype": "iac",
    },
    "tf-weak-transport": {
        "titulo": "Transporte sin TLS exigido o TLS obsoleto (Terraform)",
        "descripcion": "El recurso no exige HTTPS/TLS o fija una versión mínima de TLS anterior a 1.2.",
        "cwe": ["CWE-319"], "cvss": "CVSS:3.1/AV:N/AC:H/PR:N/UI:N/S:U/C:H/I:L/A:N",
        "remediacion": "Exigir HTTPS (redirect-to-https) y TLS 1.2 o superior.",
        "cumplimiento": "A.8.24 uso de criptografía; A.8.20 seguridad de redes.",
        "tipo": "technical", "etype": "iac",
    },
    "tf-public-endpoint": {
        "titulo": "Servicio o base de datos con acceso público (Terraform)",
        "descripcion": "El recurso declara acceso público (publicly_accessible, IP pública o acceso "
                       "de red público). Directa para publicly_accessible; indirecta para el resto, "
                       "que depende de las reglas de red asociadas.",
        "cwe": ["CWE-668"], "cvss": "CVSS:3.1/AV:N/AC:H/PR:N/UI:N/S:U/C:H/I:L/A:L",
        "remediacion": "Ubicar bases de datos en subredes privadas y exponer solo vía capa de aplicación.",
        "cumplimiento": "A.8.20 seguridad de redes; A.8.22 segregación de redes; A.5.23 servicios en la nube.",
        "tipo": "technical", "etype": "iac",
    },
    "tf-logging-disabled": {
        "titulo": "Registro de actividad desactivado (Terraform)",
        "descripcion": "Un atributo de registro (logging, access logs o validación de logs) está en false; "
                       "limita la detección y la investigación de incidentes.",
        "cwe": ["CWE-778"], "cvss": "CVSS:3.1/AV:N/AC:H/PR:N/UI:N/S:U/C:N/I:L/A:N",
        "remediacion": "Activar el registro y la validación de integridad de logs, con retención definida.",
        "cumplimiento": "A.8.15 registro de eventos; A.8.16 actividades de seguimiento.",
        "tipo": "control", "etype": "iac",
    },
    "k8s-privileged": {
        "titulo": "Contenedor privilegiado (Kubernetes)",
        "descripcion": "securityContext.privileged: true otorga al contenedor casi todos los privilegios del nodo.",
        "cwe": ["CWE-250"], "cvss": "CVSS:3.1/AV:L/AC:L/PR:L/UI:N/S:C/C:H/I:H/A:H",
        "remediacion": "Quitar privileged y conceder solo las capabilities estrictamente necesarias.",
        "recomendaciones": "Aplicar Pod Security Admission en nivel «restricted».",
        "cumplimiento": "A.8.2 derechos de acceso privilegiado; A.8.9 gestión de la configuración.",
        "tipo": "control", "etype": "iac",
    },
    "k8s-privilege-escalation": {
        "titulo": "Escalada de privilegios permitida (Kubernetes)",
        "descripcion": "allowPrivilegeEscalation: true permite que un proceso gane más privilegios que su padre.",
        "cwe": ["CWE-250"], "cvss": "CVSS:3.1/AV:L/AC:L/PR:L/UI:N/S:U/C:H/I:H/A:H",
        "remediacion": "Fijar allowPrivilegeEscalation: false.",
        "cumplimiento": "A.8.2 derechos de acceso privilegiado.",
        "tipo": "control", "etype": "iac",
    },
    "k8s-run-as-root": {
        "titulo": "Contenedor configurado para correr como root (Kubernetes)",
        "descripcion": "runAsUser: 0 o runAsNonRoot: false declaran ejecución como root.",
        "cwe": ["CWE-250"], "cvss": "CVSS:3.1/AV:L/AC:L/PR:L/UI:N/S:U/C:H/I:H/A:H",
        "remediacion": "runAsNonRoot: true y un runAsUser distinto de 0.",
        "cumplimiento": "A.8.2 derechos de acceso privilegiado.",
        "tipo": "control", "etype": "iac",
    },
    "k8s-nonroot-not-enforced": {
        "titulo": "Carga de trabajo sin exigir usuario no-root (Kubernetes)",
        "descripcion": "El manifiesto no declara runAsNonRoot: true ni runAsUser distinto de 0; el "
                       "usuario efectivo depende de la imagen. Confianza indirecta: validar el USER de la imagen.",
        "cwe": ["CWE-250"], "cvss": "CVSS:3.1/AV:L/AC:H/PR:L/UI:N/S:U/C:L/I:L/A:L",
        "remediacion": "Declarar securityContext.runAsNonRoot: true a nivel de pod o contenedor.",
        "cumplimiento": "A.8.2 derechos de acceso privilegiado; A.8.9 gestión de la configuración.",
        "tipo": "control", "etype": "iac",
    },
    "k8s-host-namespace": {
        "titulo": "Pod comparte espacios de nombres del nodo (Kubernetes)",
        "descripcion": "hostNetwork/hostPID/hostIPC: true rompe el aislamiento entre el pod y el nodo.",
        "cwe": ["CWE-668"], "cvss": "CVSS:3.1/AV:L/AC:L/PR:L/UI:N/S:C/C:H/I:L/A:L",
        "remediacion": "Retirar host* salvo agentes de nodo justificados y documentados.",
        "cumplimiento": "A.8.22 segregación de redes; A.8.9 gestión de la configuración.",
        "tipo": "control", "etype": "iac",
    },
    "k8s-host-path": {
        "titulo": "Volumen hostPath montado (Kubernetes)",
        "descripcion": "Un volumen hostPath expone el sistema de archivos del nodo al pod. Directa si "
                       "monta /, /etc, /root o el socket del runtime; indirecta en otro caso.",
        "cwe": ["CWE-668"], "cvss": "CVSS:3.1/AV:L/AC:L/PR:L/UI:N/S:C/C:H/I:H/A:N",
        "remediacion": "Usar volúmenes gestionados (PVC, configMap, emptyDir) o montar solo lectura.",
        "cumplimiento": "A.8.3 restricción de acceso; A.8.9 gestión de la configuración.",
        "tipo": "control", "etype": "iac",
    },
    "k8s-dangerous-capabilities": {
        "titulo": "Capabilities peligrosas añadidas (Kubernetes)",
        "descripcion": "capabilities.add incluye SYS_ADMIN, NET_ADMIN, SYS_PTRACE, SYS_MODULE, ALL u otra "
                       "capability que permite escapar o manipular el nodo. drop: [ALL] no se marca.",
        "cwe": ["CWE-250"], "cvss": "CVSS:3.1/AV:L/AC:L/PR:L/UI:N/S:C/C:H/I:H/A:H",
        "remediacion": "drop: [ALL] y añadir solo la capability mínima (p. ej. NET_BIND_SERVICE).",
        "cumplimiento": "A.8.2 derechos de acceso privilegiado.",
        "tipo": "control", "etype": "iac",
    },
    "k8s-floating-image": {
        "titulo": "Imagen de contenedor sin versión fija (Kubernetes)",
        "descripcion": "La imagen no fija tag o usa :latest y no fija digest: el despliegue no es "
                       "reproducible y puede traer cambios no revisados.",
        "cwe": ["CWE-829"], "cvss": "CVSS:3.1/AV:N/AC:H/PR:N/UI:N/S:U/C:N/I:L/A:L",
        "remediacion": "Fijar la imagen por versión y preferentemente por digest (@sha256:...).",
        "cumplimiento": "A.8.9 gestión de la configuración; A.8.32 gestión de cambios.",
        "tipo": "technical", "etype": "iac",
    },
    "k8s-rbac-wildcard": {
        "titulo": "Permisos RBAC comodín o cluster-admin (Kubernetes)",
        "descripcion": "Un Role/ClusterRole concede «*» en verbs o resources, o un binding asigna "
                       "cluster-admin: privilegio excesivo sobre la API del clúster.",
        "cwe": ["CWE-269"], "cvss": "CVSS:3.1/AV:N/AC:L/PR:L/UI:N/S:C/C:H/I:H/A:H",
        "remediacion": "Listar verbos y recursos explícitos; reservar cluster-admin a break-glass.",
        "cumplimiento": "A.8.2 derechos de acceso privilegiado; A.5.15 control de acceso; A.5.18 derechos de acceso.",
        "tipo": "control", "etype": "iac",
    },
}


def _es_k8s(rel: str, text: str) -> bool:
    if not rel.lower().endswith((".yaml", ".yml")) or ".github/workflows/" in rel:
        return False
    return bool(_K8S_API.search(text) and _K8S_KIND.search(text))


def _yaml_vivo(line: str) -> str:
    return sin_comentario_final(line, ("#",)).rstrip()


def _puertos(texto: str) -> Optional[set]:
    """Puertos declarados en un bloque. None = todos (rango completo, -1, «*»)."""
    puertos: set = set()
    rangos = []
    for _k, val in _TF_PORTS.findall(texto):
        for tok in re.split(r"[,\s\"]+", val):
            tok = tok.strip()
            if not tok:
                continue
            if tok in ("*", "-1", "all"):
                return None
            m = re.match(r"^(\d+)(?:-(\d+))?$", tok)
            if m:
                a = int(m.group(1)); b = int(m.group(2) or a)
                rangos.append((a, b))
    if "from_port" in texto and "to_port" in texto:
        fp = re.search(r"from_port\s*=\s*(-?\d+)", texto)
        tp = re.search(r"to_port\s*=\s*(-?\d+)", texto)
        if fp and tp:
            a, b = int(fp.group(1)), int(tp.group(1))
            if a in (0, -1) and b in (0, -1, 65535):
                return None
            rangos = [(a, b)]
    for a, b in rangos:
        if a <= 0 and b >= 65535:
            return None
        if b - a > 1000:
            return None
        puertos.update(range(a, b + 1))
    return puertos


class _Bloque:
    __slots__ = ("cabecera", "inicio", "fin", "propias")

    def __init__(self, cabecera: str, inicio: int):
        self.cabecera = cabecera
        self.inicio = inicio
        self.fin = inicio
        self.propias: List[Tuple[int, str]] = []


def _bloques_tf(lineas: List[str]):
    """Recorre bloques HCL con una pila; devuelve (cabecera, padres, propias)."""
    pila: List[_Bloque] = []
    cerrados = []
    heredoc: Optional[str] = None
    for i, raw in enumerate(lineas, start=1):
        if heredoc:
            if raw.strip() == heredoc:
                heredoc = None
            continue
        line = sin_comentario_final(raw, ("#", "//"))
        h = re.search(r"<<-?\s*([A-Za-z_]\w*)\s*$", line)
        if h:
            heredoc = h.group(1)
        sin_str = re.sub(r'"(\\.|[^"\\])*"', '""', line)
        abre, cierra = sin_str.count("{"), sin_str.count("}")
        if abre > cierra and sin_str.rstrip().endswith("{"):
            pila.append(_Bloque(line.strip(), i))
            continue
        if cierra > abre and pila:
            b = pila.pop()
            b.fin = i
            cerrados.append((b, [p.cabecera for p in pila]))
            continue
        if pila:
            pila[-1].propias.append((i, raw))
    while pila:
        b = pila.pop()
        b.fin = len(lineas)
        cerrados.append((b, [p.cabecera for p in pila]))
    return cerrados


class IacDetector(Detector):
    id = "iac"
    title = "Infraestructura como código (Terraform y Kubernetes)"
    finding_type = "technical"

    def run(self, ctx: DetectorContext) -> List[Finding]:
        findings: List[Finding] = []
        for fb in ctx.files:
            if not fb.text:
                continue
            low = fb.rel.lower()
            if low.endswith(".tf"):
                hits = self._terraform(fb.text)
            elif _es_k8s(fb.rel, fb.text):
                hits = self._kubernetes(fb.text)
            else:
                continue
            for regla in sorted(hits):
                lista = hits[regla][:_MAX_HITS]
                meta = _META[regla]
                findings.append(emitir(self, ctx, fb, regla, meta, lista, etype=meta["etype"]))
        return findings

    # ----------------------------------------------------------- Terraform
    def _terraform(self, text: str) -> Dict[str, List[Tuple[int, str, str]]]:
        lineas = enmascarar_bloques(text).splitlines()
        out: Dict[str, List[Tuple[int, str, str]]] = {}

        for i, raw in enumerate(lineas, start=1):
            if not linea_viva(raw):
                continue
            line = sin_comentario_final(raw, ("#", "//"))
            for regla, rx, conf in _TF_LINE_RULES:
                if rx.search(line):
                    c = conf
                    if regla == "tf-public-endpoint" and _TF_DIRECT_ATTR.search(line):
                        c = "direct"
                    out.setdefault(regla, []).append((i, extracto(line), c))

        # Ingreso abierto: necesita el contexto del bloque (ingress vs egress, puertos).
        for bloque, padres in _bloques_tf(lineas):
            propias = [(n, l) for n, l in bloque.propias if linea_viva(l)]
            cuerpo = "\n".join(sin_comentario_final(l, ("#", "//")) for _n, l in propias)
            contexto = " ".join(padres + [bloque.cabecera]) + "\n" + cuerpo
            if _TF_EGRESS.search(bloque.cabecera) or _TF_EGRESS.search(cuerpo):
                continue
            if not _TF_INGRESS_CTX.search(contexto):
                continue
            abiertas = [(n, l) for n, l in propias
                        if _TF_CIDR_ATTR.search(l) and _TF_OPEN_CIDR.search(l)]
            if not abiertas:
                continue
            # los puertos pueden ir en bloques hijos (p. ej. allow { ports = [...] } de GCP)
            total = "\n".join(sin_comentario_final(l, ("#", "//"))
                              for l in lineas[bloque.inicio:bloque.fin] if linea_viva(l))
            puertos = _puertos(total)
            if puertos is None:
                conf, nota = "direct", "todos los puertos"
            elif puertos & _ADMIN_PORTS:
                conf, nota = "direct", "puertos administrativos " + ",".join(
                    str(p) for p in sorted(puertos & _ADMIN_PORTS))
            elif puertos:
                conf, nota = "indirect", "puertos " + ",".join(str(p) for p in sorted(puertos)[:6])
            else:
                conf, nota = "indirect", "puertos no declarados en el bloque"
            for n, l in abiertas:
                out.setdefault("tf-open-ingress", []).append(
                    (n, f"{extracto(l, 120)}  [{bloque.cabecera[:40]}; {nota}]", conf))
        return out

    # ---------------------------------------------------------- Kubernetes
    def _kubernetes(self, text: str) -> Dict[str, List[Tuple[int, str, str]]]:
        out: Dict[str, List[Tuple[int, str, str]]] = {}
        lineas = text.splitlines()
        # Partir en documentos YAML (---) conservando el número de línea inicial.
        docs: List[Tuple[int, List[str]]] = []
        actual: List[str] = []
        inicio = 1
        for i, l in enumerate(lineas, start=1):
            if re.match(r"^---\s*$", l):
                docs.append((inicio, actual)); actual = []; inicio = i + 1
            else:
                actual.append(l)
        docs.append((inicio, actual))

        for base, doc in docs:
            texto = "\n".join(doc)
            km = _K8S_KIND.search(texto)
            if not km or not _K8S_API.search(texto):
                continue
            kind = km.group(1)
            nm = _K8S_NAME.search(texto)
            etiqueta = f"{kind}/{nm.group(1) if nm else '?'}"
            add_indent: Optional[int] = None
            lista_key: Optional[Tuple[str, int]] = None
            en_roleref: Optional[int] = None
            en_hostpath: Optional[int] = None

            def poner(regla: str, n: int, linea: str, conf: str) -> None:
                out.setdefault(regla, []).append((n, f"{extracto(linea, 120)}  [{etiqueta}]", conf))

            for off, raw in enumerate(doc):
                n = base + off
                if not linea_viva(raw):
                    continue
                line = _yaml_vivo(raw)
                if not line.strip():
                    continue
                indent = len(line) - len(line.lstrip())

                for regla, rx, conf in _K8S_LINE_RULES:
                    if rx.search(line):
                        poner(regla, n, line, conf)
                        if regla == "k8s-host-path":
                            en_hostpath = indent

                # hostPath crítico: la ruta va en la línea siguiente (path: /)
                if en_hostpath is not None and not line.strip().startswith("hostPath"):
                    if indent <= en_hostpath:
                        en_hostpath = None
                    elif _K8S_HOSTPATH_CRIT.match(line):
                        hp = out.get("k8s-host-path", [])
                        if hp:
                            hp[-1] = (hp[-1][0], hp[-1][1] + f" path={line.split(':', 1)[1].strip()}", "direct")

                # imagen flotante
                im = _K8S_IMAGE.match(line)
                if im:
                    ref = im.group(1)
                    if "{{" not in ref and "${" not in ref and "@sha256:" not in ref:
                        ultimo = ref.split("@")[0].rsplit("/", 1)[-1]
                        if ":" not in ultimo or ultimo.endswith(":latest"):
                            poner("k8s-floating-image", n, line, "direct")

                # capabilities.add
                ca = _K8S_CAP_ADD.match(line)
                if ca:
                    resto = ca.group(2).strip()
                    if resto:
                        if _DANGEROUS_CAPS.search(resto):
                            poner("k8s-dangerous-capabilities", n, line, "direct")
                        add_indent = None
                    else:
                        add_indent = len(ca.group(1))
                    continue
                if add_indent is not None:
                    st = line.strip()
                    if st.startswith("-") and indent >= add_indent:
                        if _DANGEROUS_CAPS.search(st):
                            poner("k8s-dangerous-capabilities", n, line, "direct")
                        continue
                    if indent <= add_indent:
                        add_indent = None

                # RBAC: verbs/resources con "*"
                if kind in ("Role", "ClusterRole"):
                    lk = _K8S_LIST_KEY.match(line)
                    if lk:
                        resto = lk.group(3).strip()
                        if resto:
                            if _K8S_WILDCARD.search(resto):
                                poner("k8s-rbac-wildcard", n, line, "direct")
                            lista_key = None
                        else:
                            lista_key = (lk.group(2), len(lk.group(1)))
                        continue
                    if lista_key is not None:
                        st = line.strip()
                        if st.startswith("-") and indent >= lista_key[1]:
                            if _K8S_WILDCARD.search(st):
                                poner("k8s-rbac-wildcard", n, line, "direct")
                            continue
                        lista_key = None
                if kind in ("ClusterRoleBinding", "RoleBinding"):
                    if re.match(r"^\s*roleRef\s*:", line):
                        en_roleref = indent
                        continue
                    if en_roleref is not None:
                        if indent <= en_roleref:
                            en_roleref = None
                        elif _K8S_CLUSTER_ADMIN.match(line):
                            poner("k8s-rbac-wildcard", n, line, "direct")

            # Ausencia de no-root exigido (solo cargas de trabajo; confianza indirecta).
            # Si ya hay runAsUser: 0 explícito, lo cubre k8s-run-as-root.
            explicito = any(etiqueta in t for _n, t, _c in out.get("k8s-run-as-root", []))
            if kind in _WORKLOADS and not explicito and not _K8S_NONROOT_OK.search(texto):
                off_kind, l_kind = next(((off, l) for off, l in enumerate(doc)
                                         if re.match(r"^kind\s*:", l)), (0, ""))
                if not has_ignore_marker(l_kind):
                    out.setdefault("k8s-nonroot-not-enforced", []).append(
                        (base + off_kind, f"kind: {kind}  [{etiqueta}; sin runAsNonRoot: true]", "indirect"))
        return out
