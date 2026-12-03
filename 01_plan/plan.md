# Plan de auditoría — Fase 1 (Planificar)

> **Borrador.** La herramienta y el agente proponen; el auditor corrige y firma (constitución,
> principio I). Todo lo marcado **VALIDAR** no consta en una fuente del repositorio y no se
> inventa. Este plan **no abre la compuerta de autorización**: la abre `scope/autorizacion.md`
> (firmada el 2026-12-03, ventana 16:40–20:00 America/Santiago) y la verifica `c4a red compuerta`
> antes de cada comando de red.

| Campo | Valor |
|---|---|
| Encargo | Auditoría de Ciberseguridad de Cumplimiento (C4A) — ejercicio de laboratorio |
| Organización auditada | Según `scope/autorizacion.md` §1 (ejercicio de laboratorio) |
| Auditor responsable | Según `scope/autorizacion.md` §1 |
| Representante que autoriza | Según `scope/autorizacion.md` §1 y §6 (firmada 2026-12-03) |
| Estado del plan | borrador — revisión y firma del auditor: VALIDAR |
| Fuentes | `scope/alcance.md`, `scope/autorizacion.md`, `scope/alcance_s01.json` (S01, borrador), `.specify/memory/constitution.md` 1.1.0, `docs/DECISION_TESIS_CANONICA.md` |
| Fecha de redacción | 2026-11-02; actualizado 2026-12-03 (segundo activo y firma de la autorización) |

## 1. Objetivos

1. Verificar, con evidencia reproducible y con hash de los bytes guardados, que los controles
   declarados para el activo del laboratorio existen, funcionan y satisfacen las obligaciones
   aplicables (`scope/alcance.md` §1).
2. Encuadrar cada hallazgo técnico en un control de ISO/IEC 27001:2022 y, cuando corresponda,
   en una obligación de la Ley 21.663 o en una brecha de preparación de la Ley 21.719
   (`scope/alcance.md` §2 y §3).
3. Priorizar la remediación combinando severidad técnica (CVSS v4.0) e impacto de cumplimiento
   (`scope/alcance.md` §7).
4. Mantener separadas las tres dimensiones de la constitución (resultado técnico, cumplimiento y
   aprobación): ningún CVSS ni «sin hallazgos» produce por sí solo un «cumple».

Fuera de objetivo: cualquier actividad de `scope/alcance.md` §5 (fuera de alcance).

## 2. Rango confirmado

**Estado: autorización FIRMADA el 2026-12-03 — compuerta ABIERTA solo dentro de la ventana.**
La ventana vigente y el resto de los datos constan en `scope/autorizacion.md` §1–§6; este plan no
los copia (constitución, principio V). Fuera de la ventana, solo análisis documental.

- Activos de laboratorio declarados (`scope/alcance.md` §4): Metasploitable2 y, desde 2026-12-03,
  Metasploitable3 en segmento privado dedicado, sin puente a la LAN. Nada fuera de la lista de
  `scope/autorizacion.md` §2 se toca.
- Excepción de laboratorio (`docs/AUDIT_PROMPT.md`, 2026-12-03): la Fase 2 de red se corre como
  corrida aislada; no reactiva la Fase 2 como flujo canónico (`docs/DECISION_TESIS_CANONICA.md`).
- Antes de cada comando de red: `guardian-alcance` (ABIERTA/CERRADA) y `c4a red compuerta`.
- El análisis estático de archivos locales no requiere la compuerta.

## 3. Criterios de severidad e impacto

Cada hallazgo lleva dos puntajes acoplados a su explicación (`scope/alcance.md` §7):

### 3.1 Severidad técnica — CVSS v4.0

- Se registra el **vector completo** v4.0, no solo el número. La versión no se renombra al
  exportar (constitución, «Marcos, estados y evidencia»).
- El puntaje se calcula con `platform/c4a/cvss4.py`; sin el paquete opcional, el bloque v4.0
  sale **sin puntaje y con motivo** (no se inventa).
- Deuda declarada: los hallazgos del motor estático aún calculan CVSS 3.1
  (`platform/c4a/cvss.py`); se informan como 3.1, sin presentarlos como 4.0.

### 3.2 Impacto de cumplimiento

| Nivel | Criterio (`scope/alcance.md` §7) |
|---|---|
| Alto | Vulnera una obligación **exigible** (Ley 21.663, si aplica al auditado). |
| Medio | Vulnera un control **certificable** de ISO/IEC 27001:2022. |
| Bajo | Brecha de **preparación** (Ley 21.719 mientras no rija). |

### 3.3 Prioridad combinada

- Regla del alcance: un CVSS medio que incumple un deber de reporte de la Ley 21.663 escala por
  encima de un CVSS alto sin encuadre normativo.
- La matriz exacta severidad × impacto → prioridad: **VALIDAR** (decisión del auditor).
- Plazos de remediación y responsables: **VALIDAR** (no se inventan; los fija el auditado con el
  auditor en la Fase 4).

## 4. Controles ISO/IEC 27001:2022 a verificar

Derivados de los dominios de `scope/alcance.md` §4. «Catálogo» indica si el identificador consta
en `platform/c4a/knowledge/controls_iso27001.json`; si no consta, queda **pendiente de
confirmar** contra la norma (constitución, principio IV). Que un control esté en la lista no
acredita cobertura.

| Dominio (`scope/alcance.md` §4) | Control | Catálogo | Tipo de evidencia esperada |
|---|---|---|---|
| Superficie y servicios expuestos; CVE y configuraciones | A.8.8 Gestión de vulnerabilidades técnicas | sí | técnica (fase de red, tras la compuerta) y documental |
| Configuraciones inseguras, hardening | A.8.9 Gestión de la configuración | sí | técnica y documental |
| Autenticación, credenciales por defecto y débiles | A.8.2 Derechos de acceso privilegiado | sí | técnica y documental |
| Autenticación | A.8.5 Autenticación segura | no — pendiente de confirmar | técnica |
| Cifrado en tránsito y exposición de datos | A.8.24 Uso de criptografía | sí | técnica |
| Logging | A.8.15 Registro | no — pendiente de confirmar | técnica y documental |
| Superficie de red | A.8.20 Seguridad de redes | no — pendiente de confirmar | técnica |
| Organizacionales: políticas | A.5.1 Políticas de seguridad de la información | sí | **solo documental** |
| Organizacionales: gestión de incidentes | A.5.24 a A.5.28 | no — pendiente de confirmar | **solo documental** |
| Organizacionales: proveedores | A.5.19 a A.5.22 | no — pendiente de confirmar | **solo documental** |

Los controles que requieren políticas, personas o procesos no se acreditan con una prueba de
red: quedan pendientes con solicitud documental (constitución, «Marcos, estados y evidencia»).
NIST CSF 2.0 y CIS Controls v8.1 figuran como marcos de referencia de la constitución, con
decisión **pendiente** en S01 (filas `A-9d8d89c595` y `A-3aa198f837`).

## 5. Obligaciones legales en juego

Cada obligación exige fuente oficial, fecha de consulta, artículo y fundamento de aplicabilidad;
si falta alguno: **VALIDAR** (constitución, principio IV). Ninguno consta hoy.

| Norma | En juego (`scope/alcance.md` §3) | Artículo | Fuente oficial y fecha de consulta | Aplicabilidad |
|---|---|---|---|---|
| Ley 21.663 (Marco de Ciberseguridad) y ANCI | Gestión de incidentes, medidas mínimas, reporte a CSIRT/ANCI (alerta temprana y reporte posterior en los plazos que declara el alcance), delegado de ciberseguridad | VALIDAR | VALIDAR | Depende de la clasificación OIV / servicio esencial del auditado, que **no consta** (`scope/alcance.md` §9): VALIDAR |
| Ley 21.719 (Protección de Datos Personales) | Bases de licitud, derechos, datos sensibles, seguridad del tratamiento, delegado de protección de datos, transferencias | VALIDAR | VALIDAR | **Brecha de preparación**, no incumplimiento sancionable, mientras no rija. Fecha de entrada en vigor y eventual postergación: VALIDAR al inicio del encargo |
| Ley 21.459 (Delitos Informáticos) | No se audita: delimita lo permitido durante las pruebas y fundamenta la exigencia de autorización | VALIDAR | VALIDAR | Límite de actuación del auditor |

Una vulnerabilidad de una VM de laboratorio no demuestra por sí sola el incumplimiento legal de
una organización (constitución, principio IV).

## 6. Separación: ciclo estático y fase de red

| | Ciclo estático (`c4a run`) | Fase de red (`platform/c4a/red.py`) |
|---|---|---|
| Qué hace | Lee archivos locales en solo lectura (código, configuración, evidencia aportada) | Pruebas sobre el activo de red del laboratorio |
| Toca la red del objetivo | No | Sí, cuando se autorice |
| Requiere `scope/autorizacion.md` firmada | No (análisis de archivos locales; `scope/alcance.md`, banner de vigencia) | **Sí**: firmada, completa, ventana vigente con zona horaria, IP de origen, objetivo dentro del rango y fuera de exclusiones |
| Requiere este plan | Sí. Excepción explícita: `--sin-plan "<motivo>"`, registrada en el ledger y en la custodia | Sí, sin excepción |
| Técnicas | No aplica | Solo la lista blanca de `scope/alcance.md` §6.3; las de §5 y §6.4 se rechazan |
| Parada | No aplica | Archivo de parada y criterio de impacto (§6.6) |
| Estado en este trabajo | Operativo | Compuerta abierta solo en ventana; `c4a red compuerta` verifica y no ejecuta: los comandos los lanza el auditor/agente con anuncio previo y registro en custodia |

Especificación de la compuerta de red: `docs/ESPEC_COMPUERTA_RED.md`.

## 7. Evidencia y custodia

- Toda evidencia persistida queda en `evidence/<run_id>/` con `SHA256SUMS.txt` (hash de los
  bytes guardados, verificable con `sha256sum -c`) y en la cadena de custodia
  `evidence/CUSTODIA.jsonl` (quién, cuándo, qué, hash, acción).
- Datos personales y secretos se enmascaran al guardar.
- Cifrado del crudo: delegado en herramienta externa (`age` o `gpg`), decisión registrada en
  `docs/DECISIONES_DISCREPANCIAS.md`. Ubicación del almacenamiento cifrado externo: **VALIDAR**.
- Detalle: `evidence/README.md`.

## 8. Pendientes humanos

| Pendiente | Responsable |
|---|---|
| ~~Firma de `scope/autorizacion.md`~~ — hecha 2026-12-03 (issue #34) | Cristóbal Herrera Jara (dueño del laboratorio) |
| Revisión y firma de este plan | Auditor responsable |
| Matriz de prioridad combinada y plazos | Auditor responsable con el auditado |
| Fuente oficial, fecha de consulta y artículos de cada obligación legal | Auditor responsable |
| Clasificación OIV / servicio esencial del auditado | VALIDAR |
