# Detector `iac` — Infraestructura como código (Terraform y Kubernetes)

Issues: #14 (investigación) y #13 (implementación). Código:
`platform/c4a/detectors/iac.py`. Pruebas: `platform/tests/test_detectors_m5.py`.
Fixtures sintéticos: `platform/examples/detectores-m5/iac/`.

## Propósito y límites

Observar configuraciones de infraestructura declaradas en archivos del objetivo
y aportar evidencia hasheada. **No** contacta nubes ni clústeres, **no** ejecuta
`terraform plan` y **no** concluye el riesgo: el hallazgo nace
`REQUIERE-VALIDACION`; si la confianza es indirecta, el gestor de riesgo lo
pasa a `requires-validation`.

- Solo librería estándar: HCL y YAML se leen por líneas con seguimiento de
  bloques (`{}` en HCL, indentación en YAML) y documentos `---`. No hay parser
  completo; los casos que no se entienden se pierden (falso negativo), no se
  inventan.
- Secretos embebidos en `.tf`/manifiestos: los cubre `secrets-files` (N3). No se repiten.
- Permisos IAM declarados en Terraform: los cubre `cloud-iam` (#17).
- Archivos: `*.tf` (Terraform) y `*.yaml|*.yml` con `apiVersion:` y `kind:` en
  columna 0 (fuera de `.github/workflows/`). Plantillas Helm con `{{ }}` en el
  valor no se marcan en la regla de imagen.

## Reglas iniciales

| Regla | Qué observa | CWE | Control ISO 27001:2022 | Confianza |
|---|---|---|---|---|
| `tf-open-ingress` | ingreso desde `0.0.0.0/0`, `::/0`, `*`, `Internet` (SG de AWS, firewall de GCP, NSG de Azure) | CWE-668 | A.8.20, A.8.22, A.5.23 | directa si abarca puertos administrativos (22, 3389, 3306, 5432…) o todos; indirecta si son 80/443 o sin puertos declarados |
| `tf-public-storage` | `acl = "public-read*"`, `block_public_* = false`, `allow_nested_items_to_be_public = true`, `container_access_type = "blob"` | CWE-732, CWE-200 | A.8.3, A.5.23 | directa |
| `tf-encryption-disabled` | `encrypted` / `storage_encrypted` / `encryption_enabled`… `= false` | CWE-311 | A.8.24 | directa |
| `tf-weak-transport` | HTTPS/SSL no exigido, `min_tls_version` < 1.2, `viewer_protocol_policy = "allow-all"` | CWE-319 | A.8.24, A.8.20 | directa |
| `tf-public-endpoint` | `publicly_accessible = true` (directa); `public_network_access_enabled`, `associate_public_ip_address`, `map_public_ip_on_launch = true` (indirecta) | CWE-668 | A.8.20, A.8.22, A.5.23 | mixta |
| `tf-logging-disabled` | `enable_logging`, `enable_log_file_validation`, `access_logs_enabled`… `= false` | CWE-778 | A.8.15, A.8.16 | directa |
| `k8s-privileged` | `privileged: true` | CWE-250 | A.8.2, A.8.9 | directa |
| `k8s-privilege-escalation` | `allowPrivilegeEscalation: true` | CWE-250 | A.8.2 | directa |
| `k8s-run-as-root` | `runAsUser: 0` o `runAsNonRoot: false` | CWE-250 | A.8.2 | directa |
| `k8s-nonroot-not-enforced` | carga de trabajo sin `runAsNonRoot: true` ni `runAsUser` ≠ 0 | CWE-250 | A.8.2, A.8.9 | **indirecta** (depende del USER de la imagen) |
| `k8s-host-namespace` | `hostNetwork` / `hostPID` / `hostIPC: true` | CWE-668 | A.8.22, A.8.9 | directa |
| `k8s-host-path` | volumen `hostPath` | CWE-668 | A.8.3, A.8.9 | indirecta; directa si monta `/`, `/etc`, `/root` o el socket del runtime |
| `k8s-dangerous-capabilities` | `capabilities.add` con SYS_ADMIN, NET_ADMIN, SYS_PTRACE, SYS_MODULE, DAC_READ_SEARCH, SYS_RAWIO, ALL | CWE-250 | A.8.2 | directa |
| `k8s-floating-image` | `image:` sin tag o `:latest`, sin digest | CWE-829 | A.8.9, A.8.32 | directa |
| `k8s-rbac-wildcard` | Role/ClusterRole con `"*"` en verbs/resources; binding a `cluster-admin` | CWE-269 | A.8.2, A.5.15, A.5.18 | directa |

Justificación de las CWE: CWE-668 (recurso expuesto a una esfera equivocada:
Internet, nodo) en vez de la pilar CWE-284, que MITRE desaconseja mapear;
CWE-250 para ejecución con privilegios innecesarios (coherente con
`dockerfile/runs-as-root`); CWE-829 para imagen flotante (coherente con
`dockerfile/floating-base-tag`); CWE-269 para RBAC comodín; CWE-311, CWE-319 y
CWE-778 por su definición literal.

Las entradas nuevas de `knowledge/cwe_map.json` y `cwe.json` (CWE-668, -269,
-311, -778) llevan estos controles. A.8.15, A.8.16, A.8.20, A.8.22, A.5.15 y
A.5.18 aún no están en `controls_iso27001.json` (catálogo del hito M3): el
hallazgo los muestra, pero la matriz de controles los incorporará cuando el
catálogo crezca.

## Fixtures

`examples/detectores-m5/iac/` (todos rotulados «FIXTURE SINTÉTICO»):

- `positivo.tf`: SG con 22 abierto, ACL pública, bloqueo público desactivado,
  RDS público sin cifrado, storage sin HTTPS y TLS1_0, CloudTrail sin
  validación, firewall GCP con 3389 abierto (puertos en un bloque hijo).
- `negativo.tf`: CIDR interno, egress abierto, 443 con `c4a:ignore`, ACL
  comentada, recurso dentro de `/* */`, valores seguros.
- `k8s_positivo.yaml`: Deployment inseguro + ClusterRole comodín + binding a cluster-admin.
- `k8s_negativo.yaml`: Deployment endurecido (digest, runAsNonRoot, drop ALL, comentario `# privileged: true`).
- `no_k8s.yaml`: YAML sin `apiVersion`/`kind`: no se trata como manifiesto.
- En la prueba, en línea: Pod sin `runAsNonRoot` (indirecta), el mismo con
  `c4a:ignore`, y un SG solo con 443 abierto (indirecta).

## Controles de falso positivo

1. Comentarios `#`, `//` y `/* */` (HCL) y `#` (YAML) no cuentan; tampoco los heredoc en `tf-open-ingress`.
2. `c4a:ignore` / `nosec` en la línea suprime la observación (en la regla de
   ausencia, en la línea `kind:`).
3. Egress, `direction = "EGRESS"/"Outbound"` y `access = "Deny"` no son ingreso.
4. La exposición a puertos de servicio (80/443) baja a indirecta: puede ser intencional.
5. `drop: [ALL]` no se confunde con `add`; imágenes con digest o plantilladas no se marcan.
6. Regla de ausencia no-root solo para cargas de trabajo y sin duplicar `k8s-run-as-root`.
7. La autoauditoría excluye `examples/`, `tests/` y `detectors/` (N3).

## Talla estimada

**L** (historia #13): dos formatos sin parser, 15 reglas, contexto de bloques
y puertos, fixtures y pruebas. La investigación (#14) es **S**.

## Siguiente iteración (fuera de alcance)

CloudFormation/ARM/Bicep, Helm renderizado, `NetworkPolicy` ausente,
`resources.limits` ausentes, `readOnlyRootFilesystem`, y conector opcional a
tfsec/checkov/kube-linter que degrade con honestidad si no está instalado.
