# Informe técnico — Reconocimiento de red de Metasploitable3 (laboratorio)

> **BORRADOR.** Propuesto por la herramienta; revisión y firma del auditor (Cristóbal Herrera Jara): **pendiente**. No es dictamen ni cierra hallazgos.

| Campo | Valor |
|---|---|
| Fecha de ejecución | 2026-12-03, 16:52 America/Santiago (ventana 16:40–20:00) |
| Activo | Metasploitable3 ub1404, `172.28.128.3` (`scope/alcance.md` §4) |
| Autorización | `scope/autorizacion.md`, firmada 2026-12-03; compuerta ABIERTA verificada por `c4a red compuerta` y `guardian-alcance` |
| Evidencia | `evidence/RUN-20261203T195232Z-m3a1/` (SHA-256 verificados; custodia íntegra) |
| Inventario | `02_evidencia/inventario_red_2026-12-03.json` |

## 1. Metodología
`nmap -sn` y `nmap -sV -sC -p-` (scripts por defecto; sin `dos`, `intrusive` ni `brute`) contra un único host. Sin explotación, sin pruebas de autenticación, sin cambios en el objetivo. Alcance técnico: **identificación de servicios y versiones por banner**.

## 2. Limitaciones y desviaciones (leer antes de los hallazgos)
1. **Origen de las pruebas:** `172.28.128.1` (nmap.exe de Windows lanzado desde WSL), distinto de `10.10.3.43` declarado en `scope/autorizacion.md` §1. Desviación decidida por el dueño; **VALIDAR** y alinear el documento firmado.
2. **Alcance de esta corrida: solo Metasploitable3.** Por decisión del dueño (2026-12-03), Metasploitable2 (`192.168.1.14`) queda fuera de esta corrida y del cierre; no se escaneó.
3. **Ninguna vulnerabilidad fue verificada.** Los CVE son «candidatos por versión»; no se afirma explotabilidad. Ningún hallazgo tiene puntaje CVSS v4.0 (vectores propuestos «sin puntaje, motivo»).
4. Un puerto filtrado (65.524) no equivale a ausencia de servicio.
5. Cumplimiento: todo **no-evaluado** hasta la firma. Artículos legales solo los del catálogo del repo (fuente BCN, verificada 2026-11-02); aplicabilidad al auditado, clasificación OIV y vigencia de la Ley 21.719 (2026-12-01, posible postergación): **VALIDAR**. Una VM de laboratorio no demuestra incumplimiento legal de una organización.

## 3. Superficie observada (9 puertos abiertos)
| Puerto | Servicio y versión |
|---|---|
| 21 | ProFTPD 1.3.5 |
| 22 | OpenSSH 6.6.1p1 Ubuntu 2ubuntu2.13 (claves DSA 1024, RSA 2048, ECDSA, ED25519) |
| 80 | Apache 2.4.7; listado de directorio: `chat/`, `drupal/`, `payroll_app.php`, `phpmyadmin/` |
| 445 | Samba 4.3.11; acceso guest; firma SMB2 no requerida |
| 631 | CUPS 1.7; método PUT potencialmente riesgoso |
| 3306 | MySQL (rechaza al cliente: «unauthorized») |
| 3500 | WEBrick 1.3.1 / Ruby 2.3.8 («Rails: Welcome aboard») |
| 6697 | UnrealIRCd (versión no determinada) |
| 8080 | Jetty 8.1.7.v20120910 |

## 4. Hallazgos (propuestos; detalle en `03_hallazgos/MS3-xx.md`)
| Id | Hallazgo | Resultado técnico | Severidad propuesta | Prioridad propuesta |
|---|---|---|---|---|
| MS3-01 | ProFTPD 1.3.5 en 21 (candidato CVE-2015-3306 solo si mod_copy activo) | positivo | MEDIO | P2 |
| MS3-02 | OpenSSH 6.6.1p1 y clave DSA 1024 | positivo | BAJO | P3 |
| MS3-03 | Apache 2.4.7 con listado de directorio expuesto | positivo | MEDIO | P2 |
| MS3-04 | Samba 4.3.11, guest y firma no requerida | positivo | MEDIO | P2 |
| MS3-05 | CUPS 1.7 con PUT riesgoso | positivo | BAJO | P3 |
| MS3-06 | MySQL expuesto en la red | positivo | MEDIO | P2 |
| MS3-07 | WEBrick/Ruby 2.3.8 y Jetty 8.1.7 (versiones antiguas) | positivo | MEDIO | P2 |
| MS3-08 | UnrealIRCd (candidato CVE-2010-2075 solo en 3.2.8.1) | inconcluso | MEDIO, condicionada | P2 |

Prioridad combinada (matriz severidad × impacto): **VALIDAR**. Matriz: `03_hallazgos/matriz_cumplimiento.csv`.

## 5. Trazabilidad
Cada ficha cita el crudo `20261203T165240_nmap_sV_sC_p-.txt`, SHA-256 `7386d7d9814b0452fe5aeebaea0ec198c83229d5c91842880ff49663c8b24f9e` (también el `-sn`: `17ca6593…347c`).
