# Informe técnico — Autoauditoría del laboratorio C4A

**Ejecución:** RUN-20261102T212800Z-77e3 · **Objetivo:** `C:\Users\herre\OneDrive\Documentos\AC_C20_2026`
**Auditor:** Cristóbal Herrera Jara · **Inicio:** 2026-11-02T21:28:00Z · **Fin:** 2026-11-02T21:28:01Z

## Metodología

Auditoría estática de solo lectura en 4 fases (planificar, recopilar, analizar, informar). Detectores deterministas sobre el árbol del repositorio; evidencia con hash SHA-256 y timestamp; correlación curada a CWE, controles ISO/IEC 27001:2022 (catálogo del Anexo A, 93 controles) y normativas declaradas por el encargo. No se ejecutó nada contra sistemas de red.

- **CVSS:** la versión objetivo es CVSS v4.0 (scope/alcance.md §7). Cada hallazgo conserva el vector v3.1 de la línea base del detector, rotulado como v3.1, y un bloque v4.0 con vector, origen y estado. El vector v4.0 se transcribe con una regla registrada (docs/DECISIONES_DISCREPANCIAS.md) y queda VALIDAR hasta que el auditor lo ajuste; el puntaje v4.0 se calcula con el paquete opcional `cvss` (instalado en esta ejecución). La severidad y la prioridad de este informe siguen derivándose de la línea base v3.1.
- **Artículo legal:** solo cuando el catálogo oficial (BCN, verificado 2026-11-02) respalda una correspondencia control→artículo; si no, VALIDAR. La aplicabilidad al sujeto auditado la declara el encargo o queda VALIDAR.
- **Cumplimiento:** ninguna severidad ni CVSS produce por sí sola un dictamen; los controles quedan «no-evaluado» (pendiente de validación) hasta la firma del auditor.

## Entorno evaluado

- Lenguajes: Python, PowerShell, Shell
- Gestores de paquetes: 2
- Contenedorización: 0 archivo(s)
- CI/CD: 0 workflow(s)
- Archivos .env detectados: 1
- Archivos analizados: 260 (omitidos por tamaño: 0, binarios: 0)

## Hallazgos (por prioridad)

### F-daa6154f80 — Archivo de entorno presente: .env
- Severidad **MEDIO** · prioridad 6,9 · estado detected · confianza direct
- Componente `.env` · detector secrets-files
- CVSS v4.0 `CVSS:4.0/AV:L/AC:L/AT:N/PR:L/UI:N/VC:H/VI:N/VA:N/SC:N/SI:N/SA:N` = **6.8** (VALIDAR)
- CVSS v3.1 `CVSS:3.1/AV:L/AC:L/PR:L/UI:N/S:U/C:H/I:N/A:N` = **5.5** (línea base)
- Artículo legal: Ley 21.719 (Ley 19.628 art. 14 quinquies), Deber de adoptar medidas de seguridad [brecha/preparación: no rige al 2026-11-02 (vigencia 2026-12-01); aplicabilidad: VALIDAR]
- CWE CWE-312, CWE-200 · CVE manual · Controles A.8.24, A.8.3, A.8.4 · Normativas ISO-27001, LEY-21719
- Evidencia: E-86eca1e2ae
- Reproducir: `test -f ".env" && echo PRESENTE`
- Se encontró un archivo .env dentro del repositorio. Si está versionado o se despliega con el código, puede exponer secretos.
