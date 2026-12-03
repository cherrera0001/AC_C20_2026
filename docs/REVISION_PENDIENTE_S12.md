# Revisión humana pendiente de S12

Generado con `c4a verifspec verificar`; **la herramienta no firma nada** (principio I).

Los 9 criterios sin prueba nombrada son de revisión humana o medición manual. Para cada uno, el auditor decide si basta el checklist de su spec o si falta una prueba.

| Spec | Criterio | Texto |
|---|---|---|
| 002-registro-hechos | SC-009 | Un tercero que no estuvo en la sala toma una entrada con evidencia de cada dominio, la recorre hasta su evidencia y comprueba su huella sin ayuda; el resultado (entradas recorridas y cuántas verificaron) se registra en el checklis |
| 003-enunciado-riesgo | SC-012 | Un tercero recorre un enunciado hasta la evidencia de su hecho y comprueba su huella sin ayuda; el resultado se registra en el checklist humano. |
| 004-cita-marco | SC-012 | Un tercero recorre una cita hasta su riesgo, su hecho y su evidencia y comprueba su huella sin ayuda; el resultado se registra en el checklist humano. |
| 005-perfil-nist | SC-012 | Un tercero recorre una sección hasta sus riesgos citados, sus hechos y sus evidencias y comprueba una huella sin ayuda; el resultado se registra en el checklist humano. |
| 006-lista-cis | SC-012 | Un tercero recorre una fila hasta sus anclas, sus hechos y sus evidencias y comprueba una huella sin ayuda; el resultado se registra en el checklist humano. |
| 007-encargo | SC-006 | Una herramienta ajena lee el encargo y repite el trabajo descrito sin ayuda humana y sin haber estado en la sala; el resultado de la repetición se registra en el checklist humano. |
| 007-encargo | SC-011 | Una corrida que repite usando el encargo verifica la compuerta por sí misma: sin `scope/autorizacion.md` vigente no ejecuta pasos técnicos (verificación manual en el checklist humano). |
| 008-dos-frases | SC-011 | Un lector de cada audiencia entiende su frase sin ayuda y sin haber estado en la sala; el resultado se registra en el checklist humano. |
| 010-cierre | SC-012 | El informe se entiende sin haber estado en la sala: el tercero lo declara y el resultado se registra en el checklist humano (principio VIII). |

Revisar una invariante: `python3 -m c4a verifspec extraer <NNN> --raiz ..` y luego `verifspec revisar <NNN> --raiz .. --id FR-001 --estado revisado --por <nombre> --motivo <texto>`.
