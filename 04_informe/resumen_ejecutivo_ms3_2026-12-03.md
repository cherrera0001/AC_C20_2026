# Resumen ejecutivo — Reconocimiento de red, laboratorio C4A (2026-12-03)

> **BORRADOR** pendiente de revisión y firma del auditor. Ejercicio de laboratorio sobre una máquina de pruebas propia.

**Qué se hizo.** Un reconocimiento de red autorizado y acotado sobre Metasploitable3, sin explotar nada ni alterar el sistema.

**Qué se encontró.** La máquina expone nueve servicios a la red (FTP, SSH, tres servicios web, archivos compartidos, impresión, base de datos MySQL y chat IRC). Varios usan versiones antiguas y algunos muestran información de más, como el listado público de directorios web con una aplicación de nómina y un administrador de base de datos. Se proponen ocho hallazgos, ninguno de gravedad crítica confirmada.

Con esta corrida hay 8 hallazgos ABIERTOS (propuestos, en borrador), por severidad propuesta:

| Severidad | Hallazgos |
|---|---|
| MEDIO | 6 |
| BAJO | 2 |

**Qué no se puede afirmar.** No se verificó que alguna vulnerabilidad sea explotable, ni hay puntajes CVSS. El cierre cubre solo Metasploitable3, por decisión del dueño. No se concluye incumplimiento legal: el encuadre en ISO 27001 y en las Leyes 21.663 y 21.719 es propuesta pendiente de validación, y la aplicabilidad al auditado y la vigencia de la Ley 21.719 (posible postergación) están por confirmar.

**Qué recomendamos.** Cerrar lo innecesario, actualizar o retirar software antiguo, restringir la base de datos y los servicios de administración, y desactivar el listado de directorios (detalle en `plan_remediacion_ms3_2026-12-03.md`).

**Pendiente humano.** Revisión y firma; alinear la IP de origen declarada en la autorización con la usada; matriz de prioridad y plazos.
