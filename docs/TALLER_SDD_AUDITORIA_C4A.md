# Guía del taller SDD — Auditoría de ciberseguridad con C4A

**Duración:** 120 minutos  
**Issue:** [#91](https://github.com/cherrera0001/AC_C20_2026/issues/91)  
**Público:** estudiantes que construyen una herramienta pequeña de apoyo al auditor  
**Regla central:** la herramienta **propone**; el auditor **valida y decide**. Ningún rol de la herramienta cierra un hallazgo ni emite dictamen.

Esta guía es la versión canónica en el repositorio (fuente editable). Sustituye el PDF externo pendiente: el contenido pedagógico vive aquí y se versiona con el laboratorio.

---

## 1. Objetivo del taller

Que cada participante transforme una necesidad de auditoría en una **pequeña herramienta Python** mediante:

1. especificación (qué y por qué),
2. criterios de aceptación comprobables,
3. implementación local,
4. pruebas automatizadas,
5. evidencia con integridad verificable (hash de los bytes guardados).

Al cerrar, deben poder explicar la diferencia entre **hecho técnico**, **cumplimiento** y **aprobación humana**.

---

## 2. Programa (120 min)

| Min | Bloque | Qué se hace |
|---|---|---|
| 0–15 | SDD y proceso de auditoría | 4 fases C4A + ciclo Spec Kit; quién firma |
| 15–35 | Exploración del repo | `README.md`, `specs/001-alcance-auditoria/`, `platform/` |
| 35–55 | Especificar | 1 historia + 3 escenarios Given/When/Then + 3 FR |
| 55–85 | Implementar | Detector local de configuración insegura (solo lectura) |
| 85–105 | Probar y evidenciar | `unittest` + SHA-256 del artefacto guardado |
| 105–120 | Demostración y cierre | Corrida en vivo, revisión entre pares, conclusiones |

---

## 3. Materiales y preparación

### Para el docente

- Clonar `cherrera0001/AC_C20_2026`.
- Python 3.10+ (sin dependencias externas para el núcleo).
- Leer antes: [PROMPT_SPEC_KIT.md](PROMPT_SPEC_KIT.md), [constitución](../.specify/memory/constitution.md) (principios I–III y V), [quickstart S01](../specs/001-alcance-auditoria/quickstart.md).

### Para el estudiante

- Editor + terminal.
- No se usa `.env`.
- No se toca red ni el laboratorio Metasploitable: el ejercicio del taller es **código local sintético**.

### Compuerta de seguridad (recordatorio)

`scope/autorizacion.md` firmada y vigente es la única puerta a pruebas de red. Una issue o este taller **no** autorizan escaneo ni explotación.

---

## 4. Bloque 1 — SDD y proceso (15 min)

### Mensajes clave

1. **Proceso de auditoría (canónico):** Planificar → Recopilar → Analizar → Informar. Las carpetas `01_plan/` … `04_informe/` y `evidence/` son donde cae el resultado.
2. **Construcción de la herramienta (SDD):** una épica = un producto (S01–S10). Ruta: specify → clarify → plan → checklist → tasks → analyze → implement → converge.
3. **Tres dimensiones separadas:** resultado técnico ≠ cumplimiento ≠ aprobación (`borrador` / `revisado` / `firmado`).

### Pregunta de control

> Si un detector marca un hallazgo «crítico», ¿queda el control en «no-cumple»?  
> **Respuesta esperada:** no. La severidad no dictamina cumplimiento; hace falta criterio, evidencia y revisión humana.

---

## 5. Bloque 2 — Exploración del repositorio (20 min)

Recorrido guiado (solo lectura):

1. [README.md](../README.md) — qué es C4A y qué no se confunde.
2. [specs/001-alcance-auditoria/spec.md](../specs/001-alcance-auditoria/spec.md) — historias y FR.
3. [platform/README.md](../platform/README.md) — CLI `c4a`, detectores, evidencia.
4. Una corrida de catálogo (desde `platform/`):

```text
python -m c4a catalog
```

Anotar: cuántos detectores aparecen y cuál sería candidato a extender en el ejercicio.

---

## 6. Bloque 3 — Especificar (20 min)

### Encargo del ejercicio

> Construir un detector que, sobre un directorio de **fixtures sintéticos**, señale líneas de configuración con `password=` o `secret=` en claro (texto), sin leer `.env` reales ni tocar red.

### Entregable de especificación (mínimo)

En un archivo `specs/taller-detector-config/spec.md` (o en la libreta del estudiante):

1. **Historia:** Como auditor, quiero que la herramienta proponga hallazgos de secretos en archivos de configuración, para revisarlos antes de firmar.
2. **Tres escenarios:**
   - Given un archivo con `password=ejemplo`, When corro el detector, Then hay un hallazgo con archivo y línea.
   - Given solo un comentario `# password=x`, When corro el detector, Then no hay hallazgo (o confianza indirecta descartable).
   - Given el mismo insumo dos veces, When corro el detector, Then el id del hallazgo es estable.
3. **Tres requisitos (FR):**
   - FR-001 MUST reportar archivo relativo y número de línea.
   - FR-002 MUST NOT leer `.env` ni imprimir el valor completo del secreto (enmascarar).
   - FR-003 MUST producir el mismo resultado con los mismos bytes de entrada.

Revisión rápida entre pares (2 min): ¿algún FR pide un comando de ataque o una IP? Si sí, se corrige.

---

## 7. Bloque 4 — Implementar (30 min)

### Opción A (recomendada): extender el laboratorio

Crear un detector mínimo siguiendo el patrón de `platform/c4a/detectors/` (subclase de `Detector`), con fixtures en `platform/examples/` rotulados «FIXTURE SINTÉTICO».

### Opción B (si el tiempo aprieta): script aislado

Un `taller_detector.py` que recorra un directorio, ignore comentarios `#` y líneas con `c4a:ignore`, y escriba `taller_hallazgos.json` con `sort_keys=True` y UTF-8.

### Criterios de implementación

- Solo lectura del objetivo del ejercicio (fixtures).
- Valores sensibles enmascarados en la salida.
- Sin dependencias externas.

---

## 8. Bloque 5 — Pruebas y evidencia (20 min)

### Pruebas

```text
python -m unittest discover -s tests -p "test_taller*.py"
```

Mínimo: un caso positivo, un falso positivo controlado (comentario), un id determinista.

### Evidencia con integridad

1. Guardar la salida en un archivo.
2. Calcular SHA-256 **de los bytes persistidos** (no de un buffer previo a escribir el encabezado).
3. Registrar en una nota: ruta, hash, fecha, autor, «fixture sintético».

Principio III de la constitución: el hash publicado debe corresponder exactamente a los bytes que acredita.

---

## 9. Bloque 6 — Demostración y cierre (15 min)

### Demostración (por equipo, 2 min)

1. Mostrar la spec (historia + FR).
2. Correr la prueba en verde.
3. Mostrar el hash del artefacto.

### Lista de cierre del estudiante

- [ ] Spec con historia y 3 escenarios.
- [ ] Código que propone hallazgos sin firmarlos.
- [ ] Pruebas automatizadas en verde.
- [ ] Hash del artefacto guardado.
- [ ] Una frase: qué decidiría el auditor humano con ese hallazgo.

### Conclusión docente

SDD no sustituye al auditor: ordena el trabajo para que un tercero recorra requisito → prueba → evidencia → decisión.

---

## 10. Referencias del laboratorio

| Recurso | Ruta |
|---|---|
| Ciclo Spec Kit | [docs/PROMPT_SPEC_KIT.md](PROMPT_SPEC_KIT.md) |
| Spec S01 | [specs/001-alcance-auditoria/spec.md](../specs/001-alcance-auditoria/spec.md) |
| Quickstart S01 | [specs/001-alcance-auditoria/quickstart.md](../specs/001-alcance-auditoria/quickstart.md) |
| Plataforma | [platform/README.md](../platform/README.md) |
| Constitución | [.specify/memory/constitution.md](../.specify/memory/constitution.md) |
| Spec Kit (upstream) | https://github.com/github/spec-kit |

---

## 11. Criterios de aceptación de esta guía (#91)

- [x] Guía del taller versionada en el repositorio (esta ruta).
- [x] Enlace desde la issue #91 (comentario al publicar).
- [ ] Incorporación automática o manual al Project #7 (verificar en el tablero).
- [ ] Validación con un estudiante en entorno de prueba (acción humana del docente).

**Nota sobre el PDF de 9 páginas:** la fuente de verdad es este Markdown. Si se requiere PDF para impresión, generarlo desde este archivo y adjuntarlo sin sustituir la versión Git.
