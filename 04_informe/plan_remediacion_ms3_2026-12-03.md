# Plan de remediación — Metasploitable3 (borrador, 2026-12-03)

> **BORRADOR.** Acciones propuestas desde las fichas `MS3-xx`. **Responsables y plazos: VALIDAR** (los fija el auditado con el auditor; no se inventan). Prioridades propuestas, pendientes de la matriz severidad × impacto.

| Id | Acción propuesta | Prioridad | Responsable | Plazo |
|---|---|---|---|---|
| MS3-01 | Confirmar versión y módulos de ProFTPD con acceso autorizado; actualizar o retirar; restringir 21/tcp | P2 | VALIDAR | VALIDAR |
| MS3-02 | Retirar la clave de host DSA 1024; revisar versión de OpenSSH y restringir 22/tcp por origen | P3 | VALIDAR | VALIDAR |
| MS3-03 | Desactivar listado de directorios; retirar o proteger `payroll_app.php` y `phpmyadmin/` | P2 | VALIDAR | VALIDAR |
| MS3-04 | Deshabilitar acceso guest; exigir firma SMB; revisar versión de Samba | P2 | VALIDAR | VALIDAR |
| MS3-05 | Restringir el método PUT en CUPS y limitar 631/tcp a la red local | P3 | VALIDAR | VALIDAR |
| MS3-06 | Limitar 3306/tcp a hosts que lo requieran | P2 | VALIDAR | VALIDAR |
| MS3-07 | Evaluar reemplazo o aislamiento de WEBrick/Ruby 2.3.8 y Jetty 8.1.7 | P2 | VALIDAR | VALIDAR |
| MS3-08 | Determinar la versión de UnrealIRCd; actualizar o retirar si no es necesario | P2 | VALIDAR | VALIDAR |

Acciones transversales: alinear `scope/autorizacion.md` §1 con el origen real de las pruebas; repetir el reconocimiento tras remediar para verificar cierre; Metasploitable2 queda fuera de esta corrida por decisión del dueño.
