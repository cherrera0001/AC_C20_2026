# Cómo seguir madurando la plataforma C4A

Hoja de ruta derivada del estado real (commits `24b410c` → `6766f18` →
`e2e491a`) y de lo aprendido ejecutando los primeros ciclos. Cada ítem lleva el
porqué y un criterio de aceptación verificable. Se trabaja de arriba hacia
abajo; el `/loop` de maduración implementa uno por iteración.

## Lo que ya existe (línea base)

- 4 fases, 6 detectores estáticos, evidencia con SHA-256, CVSS 3.1 calculado,
  correlación a CWE/controles/normativas, reportes, ledger append-only.
- SCA real (osv-scanner / trivy / OSV.dev) con CVE verdaderas.
- Reproducción por ciclo (hash) y por hallazgo (`verify`).
- 12 pruebas en verde. Verificado contra la autoauditoría, VT (65.920 archivos,
  1450 hallazgos) y un fixture de dependencias vulnerables.

## Deudas observadas (lo que duele hoy)

1. **Ruido de falsos positivos.** Los detectores de criptografía y secretos
   marcan sus propios patrones y los fixtures de prueba. Sin triaje humano que
   persista, cada corrida repite el ruido.
2. **Sin salida para integrarse.** No hay SARIF ni código de salida por
   severidad, así que no puede cortar un pipeline de CI.
3. **Enriquecimiento CVE parcial.** El SCA crea hallazgos de CVE, pero no siempre
   los adjunta al hallazgo de dependencia estática (coincidencia por descripción).
4. **Catálogos mínimos.** CWE, controles y normativas son subconjuntos.
5. **Sin "mapa de evidencia y resultados" navegable** (lo pide la spec, §2).

## Near-term (próximas iteraciones del loop)

- **N1 · [HECHO, commit `9610d99`] Triaje persistente (revisión humana).** Un
  `triage.json` donde un humano marca `false-positive`, `accepted-risk` o
  `confirmed`; la plataforma lo aplica en cada corrida y separa *abiertos* de
  *triados*. Encarna «separar detección de conclusión».
- **N2 · [HECHO] Exportar SARIF + compuerta de CI.** `hallazgos.sarif.json`
  (SARIF 2.1.0, con `suppressions` para los falsos positivos triados) y
  `--fail-on <sev>` con código de salida !=0 para cortar un pipeline.
- **N3 · [HECHO] Menos falsos positivos.** Tres controles generales: se ignoran
  coincidencias en comentarios, se exige entropía mínima a los secretos, y se
  respeta un marcador en línea `c4a:ignore` (estilo `nosec`/`noqa`). Las propias
  reglas del detector y los fixtures se excluyen del alcance de la autoauditoría.
  *Resultado:* la autoauditoría pasó de 10 hallazgos ruidosos a 0 reales; los
  controles quedan probados con casos positivos y negativos.
- **N4 · [HECHO] Enriquecimiento CVE robusto + re-verificación SCA.** La
  correlación busca el paquete en la evidencia del hallazgo (no en la
  descripción), y `verify` re-escanea con el SCA los hallazgos de CVE en vez de
  marcarlos como externos.
  *Resultado:* el hallazgo estático de `lodash` quedó con sus 8 CVE, y `verify`
  reprodujo 3/3 en la demo, re-escaneando los CVE.

> **Near-term COMPLETO** (N1–N4, commits `9610d99`, `628d9c6`, `408fbb8`, y este).
> La siguiente ronda de maduración toma los ítems mid-term, empezando por M1
> (mapa de evidencia y resultados en HTML).

## Mid-term

- **M1 · [HECHO] Mapa de evidencia y resultados en HTML** navegable
  (`04_informe/mapa.html`, un solo archivo sin red): tiles de severidad,
  hallazgos con su detalle (evidencia con hash, reproducción, remediación),
  enlace hallazgo ↔ CWE/CVE ↔ control ↔ normativa, filtro por texto/severidad,
  modo claro/oscuro, y todo el código auditado escapado. Paleta de estado de la
  skill dataviz; la severidad siempre con etiqueta, nunca color solo.
- **M2 · [HECHO] Baseline y diff entre corridas** (issues #5, #6, #7):
  `baseline.py` + `c4a baseline | diff | tendencia`. Línea base seleccionable
  (`--base` o fijada en `.c4a/baseline.json`, con historial); diff por id
  determinista en nuevos / conocidos / resueltos («ya no observados») con el
  estado de triaje de cada hallazgo; tendencia = conteos observables por corrida
  registrada (abiertos por severidad, triados por decisión, controles con
  observaciones vs no evaluados), sin dictamen de cumplimiento ni extrapolación.
  Solo lee `.c4a/`: no cambia el `result_hash` ni el triaje. Salidas
  `04_informe/diff_corridas.md` y `04_informe/tendencia_corridas.md`. Métrica
  definida en `README.md`; pruebas en `tests/test_baseline.py`.
- **M3 · [HECHO] Catálogos completos y perfiles de normativa por encargo**
  (issues #9, #10, #11, #25, #27, #28, #29). `knowledge/iso27001_2022_anexo_a.json`
  (93 controles en 4 temas), `knowledge/nist_csf_2_0.json` (6 funciones, 22
  categorías, 106 subcategorías, extraídas del PDF oficial), `knowledge/leyes_cl.json`
  (Ley 21.663: 55 artículos; Ley 21.719: 83 artículos de la Ley 19.628 en el texto que
  rige desde 2026-12-01; generados del XML oficial de BCN y verificados el 2026-11-02).
  Todos con fuente, versión, condición de uso y revisión humana **pendiente**. Perfil
  normativo por encargo (`perfil_normativo`, `knowledge/perfiles_normativos.json`). La
  ficha y la matriz muestran el artículo legal solo con respaldo del catálogo; si no,
  VALIDAR. La matriz canónica por hallazgo queda en `03_hallazgos/matriz_cumplimiento.csv`
  y la vista por control en `04_informe/matriz_controles.csv`. `controls_matrix` ya no
  deriva `no-cumple`/`parcial` de la severidad (principio II), y la Ley 21.719 se rotula
  brecha mientras no rija. Los hallazgos llevan bloque CVSS v4.0 junto al v3.1 rotulado.
  Decisiones en `../docs/DECISIONES_DISCREPANCIAS.md` (D-01 a D-06). Pruebas:
  `tests/test_catalogos.py`, `tests/test_matriz.py`, `tests/test_correlation_principio2.py`.
  Pendiente: un vector v4.0 propio por detector (M5) y el CWE completo (dueño M5).
- **M4 · [HECHO] Empaquetado**: `pyproject.toml` con entrypoint `c4a`, para instalar y
  ejecutar como comando. Sin dependencias en tiempo de ejecución; la base de
  conocimiento viaja como datos del paquete; extra opcional `cvss4`. Verificado en
  un entorno virtual limpio: `c4a --help`, `c4a --version` y `c4a catalog`.
- **M5 · [HECHO] Más detectores** (issues #13–#18): tres subclases de `Detector`
  registradas, cada una con su documento de alcance en `docs/detectores/`
  (reglas, CWE y control ISO 27001:2022 por regla, fixtures, controles de falso
  positivo y talla). Los secretos con entropía ya los cubría N3 y no se repiten.
  - `iac` (#13/#14, talla L): Terraform y manifiestos de Kubernetes, 15 reglas
    (ingreso abierto, almacenamiento público, cifrado/TLS/logging desactivado,
    contenedor privilegiado o root, host*, hostPath, capabilities, imagen
    flotante, RBAC comodín). CWE-668/732/200/311/319/778/250/829/269.
  - `sast` (#15/#16, talla L): JS/TS, Python, PHP y Java, 14 reglas (SQLi, XSS,
    inyección de comandos y de código, deserialización, TrustManager permisivo,
    depuración activa). CWE-89/79/78/95/502/295/489. No repite `php-shell`,
    `crypto-config` ni `secrets-files`.
  - `cloud-iam` (#17/#18, talla M): políticas IAM de AWS (JSON y Terraform),
    bindings de GCP (JSON/YAML/Terraform) y roles de Azure; solo archivos,
    nunca cuentas ni red. 8 reglas, CWE-269/668.
  Los hallazgos nacen `REQUIERE-VALIDACION`; los de confianza indirecta pasan a
  `requires-validation`. Entradas nuevas en `knowledge/cwe.json` y
  `cwe_map.json` (11 CWE). Fixtures sintéticos en `examples/detectores-m5/` y
  pruebas positivas/negativas en `tests/test_detectors_m5.py`.
  *Resultado:* la autoauditoría no produce hallazgos de los tres detectores
  nuevos. Para eso se ignoran `eval`/`exec` dentro de literales y el código de
  prueba en SAST, y se excluye `.audit-tools/` del alcance de la autoauditoría
  (herramientas externas ignoradas por git, como hizo N3 con fixtures y reglas).

## Long-term (alineado con la evolución de la spec, §14)

- Fase de red (nmap/sslscan) tras `scope/autorizacion.md` firmado, como módulo
  separado con las mismas garantías de evidencia y reproducción.
  **Preparado (2026-11-02):** `red.py` con compuerta verificable, lista blanca de
  técnicas, parada y evidencia con hash; sin ejecutor real hasta la firma (#34/#37).
- Conectores MCP a bases de amenazas y a sistemas de tickets/flujo.
- Auditoría de APIs, cloud, identidad, contenedores y cadena de suministro.
- Integración con SIEM/EDR y gestión de vulnerabilidades.

## Principios que no se negocian al madurar

- No inventar: toda conclusión con evidencia reproducible.
- Detección separada de conclusión; la incertidumbre se declara.
- Solo lectura sobre el objetivo; la fase de red exige autorización escrita.
- Sin dependencias para el núcleo; los conectores externos degradan con honestidad.
- Cada cambio llega con prueba y queda en un commit verificable.
