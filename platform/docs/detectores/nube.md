# Detector `cloud-iam` — Permisos de nube en archivos

Issues: #18 (investigación) y #17 (implementación). Código:
`platform/c4a/detectors/cloud_iam.py`. Pruebas: `platform/tests/test_detectors_m5.py`.
Fixtures sintéticos: `platform/examples/detectores-m5/nube/`.

## Propósito y límites

**Solo análisis estático de archivos del objetivo.** Nunca usa credenciales,
SDK, CLI de nube, cuentas reales ni red. Observa políticas de permisos
versionadas y aporta evidencia hasheada; no concluye si el permiso se usa ni
si es explotable (eso exige revisar la cuenta, fuera de este ciclo y sujeto a
autorización escrita).

Formatos leídos:

| Proveedor | Formato | Cómo se lee |
|---|---|---|
| AWS | políticas IAM y de recurso en JSON (`Statement` con `Effect`), también anidadas (CloudFormation, salidas de CLI) | `json` + recorrido recursivo |
| AWS | Terraform: heredoc JSON (`<<EOF`) y `aws_iam_policy_document`/`jsonencode` | heredoc → JSON; resto por líneas |
| GCP | política IAM (`bindings` con `role` y `members`) en JSON o YAML (salida por defecto de `gcloud … get-iam-policy`) | JSON / líneas |
| GCP | Terraform `google_*_iam_member/binding` | líneas |
| Azure | definición de rol (`Actions`, `AssignableScopes`, también `permissions[].actions`) | JSON |
| Azure | Terraform `azurerm_role_definition` | líneas |

Por qué GCP y Azure además de AWS: el patrón de riesgo es el mismo (privilegio
comodín, miembro público), el formato es JSON/HCL legible con la librería
estándar y el costo marginal es bajo. Los proveedores se distinguen por el
prefijo del recurso de Terraform (`aws_`, `google_`, `azurerm_`).

## Reglas iniciales

| Regla | Qué observa | CWE | Control ISO 27001:2022 | Confianza |
|---|---|---|---|---|
| `aws-iam-admin` | Allow `Action: "*"` sobre `Resource: "*"` | CWE-269 | A.8.2, A.5.15, A.5.18 | directa |
| `aws-iam-wildcard-action` | Allow con `"*"` o `"servicio:*"` (recurso acotado) | CWE-269 | A.8.2, A.5.15 | indirecta |
| `aws-iam-privesc` | Allow de `iam:PassRole`, `iam:Put*Policy`, `iam:Attach*Policy`, `iam:CreatePolicyVersion`, `iam:CreateAccessKey`, `sts:AssumeRole`, `lambda:UpdateFunctionCode`… sobre `Resource: "*"` | CWE-269 | A.8.2, A.5.18 | indirecta |
| `aws-iam-notaction` | Allow con `NotAction` o `NotResource` | CWE-269 | A.8.2, A.5.15 | indirecta |
| `aws-public-principal` | Allow con `Principal: "*"` / `{"AWS": "*"}` sin `Condition` | CWE-668 | A.5.15, A.8.3, A.5.23 | directa en JSON; indirecta en HCL |
| `gcp-primitive-role` | `roles/owner` o `roles/editor` asignados | CWE-269 | A.8.2, A.5.18 | indirecta |
| `gcp-public-member` | `allUsers` / `allAuthenticatedUsers` como miembro | CWE-668 | A.5.15, A.8.3, A.5.23 | directa |
| `azure-wildcard-role` | rol personalizado con `Actions: ["*"]` | CWE-269 | A.8.2, A.5.15 | directa |

Justificación de las CWE: CWE-269 (gestión impropia de privilegios) describe
la concesión de privilegios excesivos; CWE-668 (recurso expuesto a una esfera
equivocada) describe un recurso abierto a cualquier principal o a Internet.
Ambas evitan la pilar CWE-284. CWE-250 se reserva para «ejecutar» con
privilegios (contenedores), no para «conceder» permisos.

## Fixtures

`examples/detectores-m5/nube/` (rotulados «FIXTURE SINTÉTICO»; cuentas,
proyectos y suscripciones ficticios con ceros o `example.org`):

- `aws_positivo.json`: admin, `s3:*`, PassRole sobre `*`, NotAction, Principal `*`.
- `aws_negativo.json`: Deny con NotAction, acción acotada, Principal `*` con
  `Condition` (PrincipalOrgID) y Sid con `c4a:ignore`.
- `gcp_policy.json` y `gcp_policy.yaml`: owner/editor y miembros públicos.
- `azure_role.json`: rol personalizado con `Actions: ["*"]`.
- `iam_positivo.tf` / `iam_negativo.tf`: los mismos casos en Terraform
  (incluido heredoc JSON y principal `*` acotado por un bloque `condition`).
- En la prueba, en línea: un `package.json` con una clave `Statement` que no es política.

## Controles de falso positivo

1. Sentencias `Effect: Deny` no se marcan (NotAction en Deny es una buena práctica).
2. `Principal: "*"` con `Condition` no se marca: la condición suele acotar por
   organización, VPC o endpoint. En Terraform, un bloque `condition` dentro del
   mismo recurso tiene el mismo efecto.
3. `Sid` o línea con `c4a:ignore`/`nosec` suprime la sentencia (JSON no admite comentarios).
4. Comentarios `#`, `//`, `/* */` de HCL y `#` de YAML no cuentan.
5. Solo se parsean JSON que contienen `Statement`, `bindings` o `AssignableScopes`,
   y solo se marcan sentencias con `Effect`; JSON inválido se ignora.
6. Autoauditoría: `examples/`, `tests/` y `detectors/` excluidos (N3).

## Talla estimada

**M** (historia #17): JSON con librería estándar, tres proveedores, 8 reglas,
fixtures y pruebas. La investigación (#18) es **S**. Analizar el permiso
efectivo (unión de políticas, SCP, límites de permisos) sería **XL** y
requiere el contexto de la cuenta: fuera del alcance estático.

## Siguiente iteración (fuera de alcance)

SCP y permission boundaries, políticas de confianza con `sts:AssumeRoleWithWebIdentity`
sin `aud`/`sub`, Kubernetes RBAC ⇄ IAM (IRSA/Workload Identity), y conector
opcional a Parliament/IAM Access Analyzer local que degrade con honestidad.
