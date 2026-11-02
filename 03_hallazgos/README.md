# Fase 3 — Analizar

Una ficha `<id>.md` por hallazgo verificado: descripción, evidencia (ruta + hash),
CVSS v4.0 (vector completo), control ISO/IEC 27001, artículo legal y prioridad combinada.
Además, `matriz_cumplimiento.csv` (id, hallazgo, control_iso, ley_articulo, brecha,
severidad, prioridad, accion): la matriz canónica, una fila por hallazgo. La vista por
control vive en `04_informe/matriz_controles.csv`. El artículo legal sale del catálogo
oficial o queda `VALIDAR`; el cumplimiento queda pendiente de validación hasta la firma
del auditor (ver `docs/DECISIONES_DISCREPANCIAS.md`).

Los nombres de columna del CSV van sin tilde a propósito (formato de máquina); el texto
legible sí las lleva. La coherencia entre fichas, matriz e informes se comprueba con
`c4a coherencia comprobar` (ver `04_informe/coherencia.md`).
