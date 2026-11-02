# Especificación — Compuerta de la fase de red

Issues #35 y #36 (épicas #1 y #3). Implementación: `platform/c4a/red.py`; CLI:
`c4a red compuerta | parar | reanudar`; pruebas: `platform/tests/test_red.py`.

> **Estado en este trabajo: preparada y cerrada.** El módulo existe para que la fase de red,
> cuando se autorice, no dependa de la buena voluntad del operador. No contiene ningún
> ejecutor de tráfico: el ejecutor por defecto se niega siempre y no hay subcomando que
> ejecute. `scope/autorizacion.md` sigue **NO FIRMADA**.
>
> Este documento no contiene direcciones, puertos, comandos ni procedimientos de explotación
> (constitución, principio V): nombra el tipo de dato y remite a `scope/`.

## 1. Principios

1. **Solo lectura de `scope/`.** La compuerta lee `scope/autorizacion.md` y `scope/alcance.md`;
   nunca los escribe. Se publica la huella SHA-256 de la autorización leída.
2. **No se infiere.** Un campo vacío, con marcador de plantilla, ilegible o vencido cierra la
   compuerta con su motivo. No hay valores por defecto para rango, ventana, zona u origen.
3. **Rechazo explicado.** El resultado es `ABIERTA` o `CERRADA` con la lista completa de motivos.
4. **Sin red en la verificación.** La compuerta no resuelve nombres ni contacta al objetivo.
5. **Sin excepción.** La excepción `--sin-plan` del ciclo estático no vale para la red.

## 2. Requisitos para `ABIERTA`

Todos deben cumplirse; cada uno que falle agrega un motivo.

| # | Requisito | Fuente | Motivo si falla |
|---|---|---|---|
| R1 | Existe `01_plan/plan.md` no vacío (Fase 1 → Fase 2) | `01_plan/` | falta el plan; la red no admite excepción |
| R2 | No hay parada activa (`.c4a/red/STOP`) | `.c4a/red/` | parada activa con su motivo |
| R3 | Existe `scope/autorizacion.md` | `scope/` | falta la autorización |
| R4 | Encabezado `ESTADO: FIRMADA` | encabezado | estado declarado distinto de FIRMADA |
| R5 | Constan, sin marcador de plantilla: organización, representante, facultad, auditor responsable, IP de origen, rango, hosts, exclusiones, inicio, fin, zona horaria, contacto de emergencia (nombre y vía), firma (nombre y cargo, fecha, firma) | §1, §2, §3, §5, §6 | campos faltantes, por nombre |
| R6 | Rango y hosts legibles como direcciones o redes literales; cada host dentro del rango | §2 | ilegible / host fuera del rango |
| R7 | IP de origen: una sola dirección legible; si se informa la de la estación, coincide | §1 | ilegible / no coincide |
| R8 | Zona horaria resoluble **sin adivinar**: desfase explícito (p. ej. `UTC-03:00`) o nombre resoluble con la base de zonas instalada; si la estación no la tiene, se exige el desfase | §3 | zona no resoluble |
| R9 | Ventana legible, fin posterior al inicio, y el instante de referencia dentro de ella | §3 | ilegible / inválida / aún no comienza / vencida |
| R10 | Fecha de firma legible, no futura y no posterior al fin de la ventana | §6 | ilegible / futura / posterior |
| R11 | Lista blanca de técnicas legible en `scope/alcance.md` §6.3 | alcance §6 | sin lista blanca |

Por paso solicitado, además:

| # | Requisito | Motivo si falla |
|---|---|---|
| P1 | Objetivo literal (no nombre: no se resuelve) | no es dirección literal |
| P2 | Objetivo dentro de los hosts autorizados **y** del rango | fuera de hosts / fuera del rango |
| P3 | Objetivo fuera de toda exclusión declarada | dentro de una exclusión |
| P4 | Técnica en la lista blanca de §6.3 | fuera de la lista blanca |
| P5 | Técnica no prohibida (§5, §6.4 y piso fijo) | técnica prohibida |

## 3. Técnicas

- **Catálogo permitible** (identificadores canónicos): reconocimiento pasivo, reconocimiento
  activo, enumeración, escaneo de vulnerabilidades, verificación de explotabilidad en modo
  seguro. La lista blanca **efectiva** es la parte del catálogo que el texto de §6.3 nombra: si
  el alcance la achica, la compuerta la achica.
- **Prohibidas**: denegación de servicio o técnica disruptiva, pivoting, persistencia,
  alteración o borrado de datos, exfiltración, ingeniería social, acceso físico. Forman un
  **piso fijo**: siguen prohibidas aunque el texto del alcance cambie; además se leen §5 y §6.4.
- Una técnica fuera del catálogo se rechaza.

## 4. Sesión y ejecutor inyectado

`red.ejecutar(raiz, pasos, quien, ejecutor, reloj, ip_origen)`:

1. Evalúa la compuerta para **todos** los pasos antes del primero; uno inválido rechaza la sesión
   entera (`CompuertaCerrada`) sin llamar al ejecutor y sin escribir evidencia.
2. Antes de cada paso re-evalúa (la ventana puede vencer y la parada puede activarse).
3. Llama al ejecutor inyectado. El ejecutor por defecto (`ejecutor_deshabilitado`) lanza
   `EjecucionDeshabilitada`. Un ejecutor real solo puede incorporarse con la autorización
   firmada y vigente, en una issue propia y con revisión humana (#37, bloqueada).
4. Guarda la salida como evidencia (§6) y aplica el criterio de impacto (§5).

## 5. Parada

- **Archivo de parada** `.c4a/red/STOP`: si existe, la compuerta queda `CERRADA` y la sesión en
  curso se detiene antes del paso siguiente. `c4a red parar --motivo --quien` lo crea; cualquiera
  puede parar.
- **Criterio de impacto** (`scope/alcance.md` §6.6): la sesión se detiene y activa la parada si el
  ejecutor informa señal de impacto productivo, hallazgo crítico activo, o si el objetivo no
  responde en tres pasos consecutivos. El motivo indica escalar al contacto de emergencia.
- **Reanudar** (`c4a red reanudar --motivo --quien`) es una decisión humana con motivo.
- Parar y reanudar quedan en la cadena de custodia (`evidence/CUSTODIA.jsonl`).

## 6. Evidencia

- Cada salida se guarda con `EvidenceStore.from_command` en `evidence/<RED-…>/`, con secretos y
  datos personales enmascarados, encabezado con el hash de la salida original, y
  `SHA256SUMS.txt` con el hash de **los bytes guardados** (principio III).
- Al cerrar la sesión se registra en la custodia el hash de `SHA256SUMS.txt` (acción
  `recolectar`).

## 7. CLI de solo verificación

`c4a red compuerta --raiz .. [--objetivo …] [--tecnica …] [--ip-origen …] [--ahora …] [--json]`
informa `ABIERTA`/`CERRADA`, los motivos, la lista blanca efectiva y la huella de la
autorización. Código de salida: 0 abierta, 3 cerrada. No ejecuta nada.

## 8. Verificación

- Pruebas con autorizaciones **sintéticas rotuladas** (`platform/tests/red_fixtures.py`,
  direcciones de bloques de documentación) y ejecutor **simulado**; parches que fallan si una
  prueba abre un socket o lanza un proceso.
- `platform/tests/test_sin_red_objetivo.py` sigue vigente: el núcleo no importa `socket`; la única
  URL de red es la consulta de paquetes a OSV.
- Una prueba verifica que la autorización real del repositorio da `CERRADA`.
