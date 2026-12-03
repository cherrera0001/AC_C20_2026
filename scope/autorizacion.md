# Autorización de pruebas — PLANTILLA (Ley 21.459)

> **ESTADO: FIRMADA — COMPUERTA ABIERTA (2026-12-03, ventana 16:40–20:00 America/Santiago).**
> Documento completo y firmado por el representante con facultad (sección 6). Dentro de la
> ventana declarada, se permite ejecutar comandos de red contra los activos listados en la
> sección 2, bajo las reglas de enganche de la sección 4. Esto lo exige el
> `docs/AUDIT_PROMPT.md` y la Ley 21.459.

> **Decisión del dueño (2026-10-21)**: el dueño del repositorio autoriza el ejercicio por tratarse
> de un laboratorio de pruebas (Metasploitable2, alcance declarado en `scope/alcance.md`). Se
> completaron solo los datos que ya constaban en el repositorio. Firmante, facultad, origen del
> auditor, ventana, contacto de emergencia y firma siguen por completar, así que la compuerta técnica
> sigue **cerrada** hasta que el documento esté firmado y con ventana vigente. Esta decisión habilita
> el ciclo de especificación y construcción; no habilita comandos de red.

> **Ampliación del dueño (2026-12-03)**: se añade un segundo activo de laboratorio,
> Metasploitable3 (`172.28.128.3`, red privada `172.28.128.0/24` definida por el propio
> `Vagrantfile` oficial del proyecto, sin puente a la LAN), según `scope/alcance.md` (sección 4,
> añadida en la misma fecha).

> **Firma (2026-12-03 16:40 America/Santiago)**: el dueño del laboratorio completa y firma este
> documento para habilitar la compuerta técnica de red sobre ambos activos (`192.168.1.14` y
> `172.28.128.3`), exclusivamente dentro de la ventana declarada en la sección 3 y bajo las
> reglas de enganche de la sección 4 / `scope/alcance.md` §6.

## 1. Partes

| Campo | Valor |
|---|---|
| Organización auditada | Comercial Andes Sur SpA (cliente del informe de cierre según `docs/PROMPT_SPEC_KIT.md`; ejercicio de laboratorio) |
| Representante que autoriza | Cristóbal Herrera Jara |
| Facultad para autorizar | Dueño del repositorio y del laboratorio (máquinas virtuales propias, sin terceros afectados) |
| Auditor responsable | Cristóbal Herrera Jara |
| IP de origen del auditor | 10.10.3.43 (interfaz `eth3`, WSL) |

## 2. Alcance autorizado

| Campo | Valor |
|---|---|
| Rango de red objetivo | `192.168.1.0/24` _(laboratorio)_; `172.28.128.0/24` _(laboratorio, red privada de VirtualBox, añadido 2026-12-03)_ |
| Host(s) objetivo | `192.168.1.14` (Metasploitable2); `172.28.128.3` (Metasploitable3) |
| Activos explícitamente incluidos | Metasploitable2 y Metasploitable3, únicos hosts objetivo del laboratorio (`scope/alcance.md` §4); nada fuera de esta lista se toca |
| Exclusiones | Todo sistema, dirección o dominio no listado en este documento, y las actividades de `scope/alcance.md` §5 |

## 3. Ventana temporal

| Campo | Valor |
|---|---|
| Inicio | 2026-12-03 16:40 |
| Fin | 2026-12-03 20:00 |
| Zona horaria | America/Santiago |

Fuera de esta ventana: solo análisis documental.

## 4. Reglas de enganche (resumen; detalle en `scope/alcance.md` §6)

- **Permitido:** reconocimiento pasivo/activo, enumeración, escaneo de
  vulnerabilidades, verificación de explotabilidad en modo seguro (solo PoC).
- **Prohibido:** DoS o técnicas disruptivas, persistencia, pivoting fuera de
  rango, modificación/borrado/exfiltración de datos reales, ingeniería social.
- **Evidencia:** toda captura se almacena en `evidence/` con timestamp y hash;
  los datos personales que aparezcan se enmascaran de inmediato.
- **Criterio de «stop»:** ante señal de impacto productivo o hallazgo crítico
  activo, se detiene y se escala al contacto de emergencia.

## 5. Contacto de emergencia

| Campo | Valor |
|---|---|
| Nombre | Cristóbal Herrera Jara |
| Vía y disponibilidad | Mismo auditor, disponible durante toda la ventana (16:40–20:00, 2026-12-03) |

## 6. Firma

| Campo | Valor |
|---|---|
| Nombre y cargo | Cristóbal Herrera Jara, dueño del laboratorio y auditor responsable |
| Fecha | 2026-12-03 |
| Firma | Cristóbal Herrera Jara (firma electrónica de conformidad, ejercicio de laboratorio local) |

---
_Al completar y firmar, cambia el encabezado a **ESTADO: FIRMADA — COMPUERTA
ABIERTA** con fecha, y recién entonces el flujo del `docs/AUDIT_PROMPT.md` puede pasar
de la Fase 1 a la Fase 2._
