"""Detector: permisos de nube en archivos (IAM de AWS, GCP y Azure).

SOLO análisis estático de archivos del objetivo: nunca consulta una cuenta,
API ni red. Lee políticas IAM en JSON (AWS), políticas de IAM de GCP
(``bindings`` en JSON o YAML), definiciones de rol de Azure (JSON) y los
mismos permisos declarados en Terraform (heredoc JSON y atributos HCL).
Alcance y justificación en ``platform/docs/detectores/nube.md``.

Reglas:
  - aws-iam-admin            Allow con Action "*" sobre Resource "*" (CWE-269).
  - aws-iam-wildcard-action  Allow con "*" o "servicio:*" en Action (CWE-269, indirecta).
  - aws-iam-privesc          Allow de acciones de escalada (iam:PassRole, iam:Put*Policy…)
                             sobre Resource "*" (CWE-269, indirecta).
  - aws-iam-notaction        Allow con NotAction/NotResource (CWE-269, indirecta).
  - aws-public-principal     Principal "*" sin Condition en una política de recurso (CWE-668).
  - gcp-primitive-role       roles/owner o roles/editor asignados (CWE-269, indirecta).
  - gcp-public-member        allUsers / allAuthenticatedUsers como miembro (CWE-668).
  - azure-wildcard-role      definición de rol con Actions "*" (CWE-269).

Controles de falso positivo: Effect Deny no se marca; un Principal "*" con
Condition no se marca (la condición suele acotar por VPC/organización); un
``Sid`` o línea con ``c4a:ignore``/``nosec`` suprime la observación; las
líneas comentadas de Terraform/YAML no cuentan.
"""
from __future__ import annotations

import json
import re
from typing import Any, Dict, Iterator, List, Tuple

from ..model import Finding
from ..util import has_ignore_marker
from ._fuente import emitir, enmascarar_bloques, extracto, linea_viva, sin_comentario_final
from .base import Detector, DetectorContext

_MAX_HITS = 12
_MAX_JSON = 2_000_000

_PRIVESC = {
    "iam:passrole", "iam:createpolicyversion", "iam:setdefaultpolicyversion",
    "iam:attachuserpolicy", "iam:attachrolepolicy", "iam:attachgrouppolicy",
    "iam:putuserpolicy", "iam:putrolepolicy", "iam:putgrouppolicy",
    "iam:createaccesskey", "iam:createloginprofile", "iam:updateloginprofile",
    "iam:updateassumerolepolicy", "iam:addusertogroup", "sts:assumerole",
    "lambda:updatefunctioncode", "iam:*", "sts:*",
}

# --- Terraform / YAML (líneas)
_TF_HEADER = re.compile(r'^\s*(resource|data)\s+"(\w+)"')
_TF_ACTIONS_STAR = re.compile(r'''(?i)^\s*"?(actions|Action|not_actions)"?\s*[=:]\s*\[?[^\]#]*"\*"''')
_TF_SVC_STAR = re.compile(r'''(?i)^\s*"?(actions|Action)"?\s*[=:]\s*\[?[^\]#]*"[a-z0-9\-]+:\*"''')
_TF_PRINCIPAL_STAR = re.compile(r'''(?i)^\s*"?(identifiers|AWS|Principal)"?\s*[=:]\s*\[?\s*"\*"''')
_TF_CONDITION = re.compile(r'''(?i)^\s*"?(condition|Condition)"?\s*[={:]''')
_GCP_ROLE = re.compile(r'''(?i)^\s*-?\s*"?role"?\s*[=:]\s*["']?roles/(owner|editor)\b''')
_GCP_MEMBER = re.compile(r'''(allUsers|allAuthenticatedUsers)\b''')
_GCP_MEMBER_CTX = re.compile(r'''(?i)(\bmembers?\b|^\s*-\s*["']?(allUsers|allAuthenticatedUsers))''')

_META: Dict[str, Dict] = {
    "aws-iam-admin": {
        "titulo": "Política IAM de administrador total (AWS)",
        "descripcion": "Una sentencia Allow concede Action \"*\" sobre Resource \"*\": control total de la cuenta.",
        "cwe": ["CWE-269"], "cvss": "CVSS:3.1/AV:N/AC:L/PR:L/UI:N/S:C/C:H/I:H/A:H",
        "remediacion": "Reemplazar por acciones y recursos explícitos; reservar AdministratorAccess a roles "
                       "break-glass con MFA.",
        "recomendaciones": "Contrastar con IAM Access Analyzer (fuera de este ciclo estático).",
        "cumplimiento": "A.8.2 derechos de acceso privilegiado; A.5.15 control de acceso; A.5.18 derechos de acceso.",
    },
    "aws-iam-wildcard-action": {
        "titulo": "Política IAM con acciones comodín (AWS)",
        "descripcion": "Una sentencia Allow usa \"*\" o \"servicio:*\" en Action; concede más de lo necesario. "
                       "Confianza indirecta: el alcance real depende de Resource y del uso.",
        "cwe": ["CWE-269"], "cvss": "CVSS:3.1/AV:N/AC:H/PR:L/UI:N/S:U/C:H/I:H/A:L",
        "remediacion": "Enumerar las acciones usadas (p. ej. a partir de CloudTrail o Access Advisor).",
        "cumplimiento": "A.8.2 derechos de acceso privilegiado; A.5.15 control de acceso.",
    },
    "aws-iam-privesc": {
        "titulo": "Acciones IAM de escalada de privilegios sobre todo recurso (AWS)",
        "descripcion": "Allow de acciones que permiten escalar privilegios (iam:PassRole, iam:Put*Policy, "
                       "iam:CreatePolicyVersion, sts:AssumeRole…) sobre Resource \"*\".",
        "cwe": ["CWE-269"], "cvss": "CVSS:3.1/AV:N/AC:L/PR:L/UI:N/S:C/C:H/I:H/A:H",
        "remediacion": "Acotar Resource a ARN concretos y añadir condiciones (iam:PassedToService, "
                       "aws:PrincipalTag).",
        "cumplimiento": "A.8.2 derechos de acceso privilegiado; A.5.18 derechos de acceso.",
    },
    "aws-iam-notaction": {
        "titulo": "Política IAM con Allow + NotAction/NotResource (AWS)",
        "descripcion": "Allow con NotAction o NotResource concede todo salvo lo listado: patrón de permiso "
                       "amplio difícil de revisar.",
        "cwe": ["CWE-269"], "cvss": "CVSS:3.1/AV:N/AC:H/PR:L/UI:N/S:U/C:H/I:H/A:L",
        "remediacion": "Reescribir como Allow explícito; usar NotAction solo en sentencias Deny.",
        "cumplimiento": "A.8.2 derechos de acceso privilegiado; A.5.15 control de acceso.",
    },
    "aws-public-principal": {
        "titulo": "Política de recurso abierta a cualquier principal (AWS)",
        "descripcion": "Una sentencia Allow con Principal \"*\" (o AWS: \"*\") y sin Condition hace el recurso "
                       "accesible a cualquier identidad, incluso de otras cuentas o anónima.",
        "cwe": ["CWE-668"], "cvss": "CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:L/A:N",
        "remediacion": "Restringir Principal a cuentas/roles concretos o añadir Condition "
                       "(aws:PrincipalOrgID, aws:SourceVpce).",
        "cumplimiento": "A.5.15 control de acceso; A.8.3 restricción de acceso; A.5.23 servicios en la nube.",
    },
    "gcp-primitive-role": {
        "titulo": "Rol primitivo de GCP asignado (owner/editor)",
        "descripcion": "Se asigna roles/owner o roles/editor, roles básicos con permisos amplios sobre todo el "
                       "proyecto. Confianza indirecta: validar a quién y en qué nivel de recurso.",
        "cwe": ["CWE-269"], "cvss": "CVSS:3.1/AV:N/AC:H/PR:L/UI:N/S:U/C:H/I:H/A:H",
        "remediacion": "Sustituir por roles predefinidos o personalizados de mínimo privilegio.",
        "cumplimiento": "A.8.2 derechos de acceso privilegiado; A.5.18 derechos de acceso.",
    },
    "gcp-public-member": {
        "titulo": "Recurso de GCP accesible a allUsers/allAuthenticatedUsers",
        "descripcion": "Un binding de IAM incluye allUsers o allAuthenticatedUsers: el recurso queda abierto a "
                       "Internet o a cualquier cuenta de Google.",
        "cwe": ["CWE-668"], "cvss": "CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:N/A:N",
        "remediacion": "Retirar los miembros públicos; publicar contenido mediante URLs firmadas o CDN.",
        "cumplimiento": "A.5.15 control de acceso; A.8.3 restricción de acceso; A.5.23 servicios en la nube.",
    },
    "azure-wildcard-role": {
        "titulo": "Definición de rol de Azure con acciones comodín",
        "descripcion": "Una definición de rol personalizado concede Actions \"*\" (equivalente a Owner/Contributor "
                       "sobre su ámbito).",
        "cwe": ["CWE-269"], "cvss": "CVSS:3.1/AV:N/AC:L/PR:L/UI:N/S:C/C:H/I:H/A:H",
        "remediacion": "Enumerar las acciones necesarias y acotar AssignableScopes.",
        "cumplimiento": "A.8.2 derechos de acceso privilegiado; A.5.15 control de acceso.",
    },
}
_BASE = {
    "aws-iam-admin": "direct", "aws-iam-wildcard-action": "indirect", "aws-iam-privesc": "indirect",
    "aws-iam-notaction": "indirect", "aws-public-principal": "direct", "gcp-primitive-role": "indirect",
    "gcp-public-member": "direct", "azure-wildcard-role": "direct",
}

Hits = Dict[str, List[Tuple[int, str, str]]]


def _lista(v: Any) -> List[str]:
    if v is None:
        return []
    if isinstance(v, (list, tuple)):
        return [str(x) for x in v]
    return [str(v)]


def _walk(obj: Any) -> Iterator[Dict]:
    if isinstance(obj, dict):
        yield obj
        for v in obj.values():
            yield from _walk(v)
    elif isinstance(obj, list):
        for v in obj:
            yield from _walk(v)


def _linea_de(text: str, needle: str, desde: int = 0) -> Tuple[int, int]:
    """(número de línea, offset) de la primera aparición de ``needle`` desde ``desde``."""
    pos = text.find(needle, desde)
    if pos < 0:
        pos = desde if desde < len(text) else 0
    return text.count("\n", 0, pos) + 1, pos


def _principal_publico(p: Any) -> bool:
    if p == "*":
        return True
    if isinstance(p, dict):
        return any("*" in _lista(v) for k, v in p.items() if k in ("AWS", "CanonicalUser", "Federated"))
    return False


def _evaluar_aws(stmts: List[Dict], text: str, out: Hits, offset_ini: int = 0, linea_base: int = 0) -> None:
    cursor = offset_ini
    for s in stmts:
        if not isinstance(s, dict):
            continue
        sid = str(s.get("Sid", ""))
        n, cursor_nuevo = _linea_de(text, '"Effect"', cursor)
        cursor = cursor_nuevo + 1
        n += linea_base
        linea_txt = text.splitlines()[n - 1 - linea_base] if text else ""
        if has_ignore_marker(sid) or has_ignore_marker(linea_txt):
            continue
        if str(s.get("Effect", "")).lower() != "allow":
            continue
        acciones = [a.lower() for a in _lista(s.get("Action"))]
        recursos = _lista(s.get("Resource"))
        resumen = json.dumps({k: s[k] for k in ("Sid", "Action", "NotAction", "Resource", "NotResource",
                                                "Principal") if k in s}, ensure_ascii=False)[:150]

        def poner(regla: str, conf: str) -> None:
            out.setdefault(regla, []).append((n, resumen, conf))

        if "*" in acciones and "*" in recursos:
            poner("aws-iam-admin", "direct")
        elif "*" in acciones or any(a.endswith(":*") for a in acciones):
            poner("aws-iam-wildcard-action", "indirect")
        if "*" in recursos and any(a in _PRIVESC for a in acciones) and "*" not in acciones:
            poner("aws-iam-privesc", "indirect")
        if "NotAction" in s or "NotResource" in s:
            poner("aws-iam-notaction", "indirect")
        if "Principal" in s and _principal_publico(s.get("Principal")) and not s.get("Condition"):
            poner("aws-public-principal", "direct")


def _evaluar_json(obj: Any, text: str, out: Hits, linea_base: int = 0) -> None:
    for d in _walk(obj):
        st = d.get("Statement")
        if st is not None:
            stmts = st if isinstance(st, list) else [st]
            if any(isinstance(x, dict) and "Effect" in x for x in stmts):
                _evaluar_aws(stmts, text, out, linea_base=linea_base)
        b = d.get("bindings")
        if isinstance(b, list):
            for bind in b:
                if not isinstance(bind, dict):
                    continue
                role = str(bind.get("role", ""))
                miembros = _lista(bind.get("members"))
                n, _ = _linea_de(text, role) if role else (1, 0)
                n += linea_base
                if role in ("roles/owner", "roles/editor"):
                    out.setdefault("gcp-primitive-role", []).append(
                        (n, f"role={role} members={', '.join(miembros)[:100]}", "indirect"))
                publicos = [m for m in miembros if m in ("allUsers", "allAuthenticatedUsers")]
                if publicos:
                    out.setdefault("gcp-public-member", []).append(
                        (n, f"role={role} members={', '.join(publicos)}", "direct"))
        scopes = d.get("assignableScopes", d.get("AssignableScopes"))
        if scopes is not None:
            acciones = _lista(d.get("Actions", d.get("actions")))
            for perm in d.get("permissions", []) or []:
                if isinstance(perm, dict):
                    acciones += _lista(perm.get("actions", perm.get("Actions")))
            if "*" in acciones:
                nombre = str(d.get("Name", d.get("roleName", "")))
                n, _ = _linea_de(text, '"*"')
                out.setdefault("azure-wildcard-role", []).append(
                    (n + linea_base, f"rol {nombre or '?'}: Actions [*]; AssignableScopes {_lista(scopes)}"[:150], "direct"))


class CloudIamDetector(Detector):
    id = "cloud-iam"
    title = "Permisos de nube en archivos (IAM AWS/GCP/Azure)"
    finding_type = "control"

    def run(self, ctx: DetectorContext) -> List[Finding]:
        findings: List[Finding] = []
        for fb in ctx.files:
            if not fb.text:
                continue
            low = fb.rel.lower()
            out: Hits = {}
            if low.endswith(".json"):
                if len(fb.text) > _MAX_JSON or not re.search(r'"(Statement|bindings|assignableScopes|AssignableScopes)"', fb.text):
                    continue
                try:
                    obj = json.loads(fb.text)
                except ValueError:
                    continue
                _evaluar_json(obj, fb.text, out)
            elif low.endswith(".tf"):
                self._terraform(fb.text, out)
            elif low.endswith((".yaml", ".yml")):
                if "bindings:" not in fb.text:
                    continue
                self._yaml_gcp(fb.text, out)
            else:
                continue
            for regla in sorted(out):
                findings.append(emitir(self, ctx, fb, regla, _META[regla], out[regla][:_MAX_HITS],
                                       etype="iam-policy", base=_BASE[regla]))
        return findings

    # ------------------------------------------------------------ Terraform
    def _terraform(self, text: str, out: Hits) -> None:
        lineas = enmascarar_bloques(text).splitlines()
        tipo = ""
        i = 0
        while i < len(lineas):
            raw = lineas[i]
            n = i + 1
            h = re.search(r"<<-?\s*([A-Za-z_]\w*)\s*$", raw)
            if h:
                # heredoc: si es JSON de política, se evalúa como tal
                fin = next((j for j in range(i + 1, len(lineas)) if lineas[j].strip() == h.group(1)), None)
                if fin is not None:
                    cuerpo = "\n".join(lineas[i + 1:fin])
                    try:
                        obj = json.loads(cuerpo)
                    except ValueError:
                        obj = None
                    if obj is not None:
                        _evaluar_json(obj, cuerpo, out, linea_base=n)
                    i = fin + 1
                    continue
            hm = _TF_HEADER.match(raw)
            if hm:
                tipo = hm.group(2)
            if not linea_viva(raw):
                i += 1
                continue
            line = sin_comentario_final(raw, ("#", "//"))
            prov = tipo.split("_", 1)[0]  # aws / google / azurerm
            if prov == "azurerm" and _TF_ACTIONS_STAR.match(line) and "not_actions" not in line.lower():
                out.setdefault("azure-wildcard-role", []).append((n, extracto(line), "direct"))
            elif prov == "aws":
                if _TF_ACTIONS_STAR.match(line) and "not_actions" not in line.lower():
                    out.setdefault("aws-iam-wildcard-action", []).append((n, extracto(line), "indirect"))
                elif _TF_SVC_STAR.match(line):
                    out.setdefault("aws-iam-wildcard-action", []).append((n, extracto(line), "indirect"))
                if re.match(r'''(?i)^\s*"?(not_actions|NotAction|not_resources|NotResource)"?\s*[=:]''', line):
                    out.setdefault("aws-iam-notaction", []).append((n, extracto(line), "indirect"))
                if _TF_PRINCIPAL_STAR.match(line):
                    # Principal "*" en HCL: la Condition puede venir antes o después; se rebaja a indirecta.
                    out.setdefault("aws-public-principal", []).append((n, extracto(line), "indirect"))
            if prov == "google":
                if _GCP_ROLE.match(line):
                    out.setdefault("gcp-primitive-role", []).append((n, extracto(line), "indirect"))
                if _GCP_MEMBER.search(line) and _GCP_MEMBER_CTX.search(line):
                    out.setdefault("gcp-public-member", []).append((n, extracto(line), "direct"))
            i += 1
        # Principal "*" con un bloque condition en el mismo recurso: no se marca.
        if "aws-public-principal" in out:
            out["aws-public-principal"] = [h for h in out["aws-public-principal"]
                                           if not _condicion_en_recurso(lineas, h[0])]
            if not out["aws-public-principal"]:
                del out["aws-public-principal"]

    # ------------------------------------------------------------ GCP YAML
    def _yaml_gcp(self, text: str, out: Hits) -> None:
        role_actual = ""
        for n, raw in enumerate(text.splitlines(), start=1):
            if not linea_viva(raw):
                continue
            line = sin_comentario_final(raw, ("#",))
            m = _GCP_ROLE.match(line)
            if m:
                role_actual = f"roles/{m.group(1)}"
                out.setdefault("gcp-primitive-role", []).append((n, extracto(line), "indirect"))
                continue
            rm = re.match(r"^\s*-?\s*role\s*:\s*(\S+)", line)
            if rm:
                role_actual = rm.group(1)
            if _GCP_MEMBER.search(line) and _GCP_MEMBER_CTX.search(line):
                out.setdefault("gcp-public-member", []).append(
                    (n, f"{extracto(line)}  [{role_actual or 'rol ?'}]", "direct"))


def _condicion_en_recurso(lineas: List[str], n: int) -> bool:
    """¿Hay un bloque/atributo condition dentro del mismo recurso que la línea n?"""
    ini = n - 1
    while ini > 0 and not _TF_HEADER.match(lineas[ini]):
        ini -= 1
    fin = n
    while fin < len(lineas) and not _TF_HEADER.match(lineas[fin]):
        fin += 1
    return any(_TF_CONDITION.match(l) and linea_viva(l) for l in lineas[ini:fin])
