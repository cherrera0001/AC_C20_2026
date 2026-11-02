# Quickstart: S09 — El borrador

Validación de punta a punta con fixtures sintéticos rotulados («FIXTURE SINTÉTICO — no es el
ejercicio») y luego con el producto real. Ningún paso toca la red ni el objetivo.

## 1. Línea base

Desde `platform/`: `python -m unittest discover -s tests -p "test_*.py"`. Debe quedar en verde.

## 2. Sin entrega de S08

Sin `04_informe/frases_s08.json`, o con S08 reteniendo su entrega, `borrador abrir` termina con
código 2 y no crea archivos (FR-001).

## 3. Abrir con la cadena sintética

Con `tests/borrador_fixtures.py`: `borrador abrir --raiz <raiz> --fecha 2026-10-22T10:00:00Z`.
Esperado: seis secciones con sus huellas de origen; el desarrollo con los 3 riesgos citados, el
perfil y la lista; los 2 vacíos declarados con su causa; anexo con la cadena S01–S08 y un enlace
por afirmación. Repetir produce bytes idénticos (SC-007). Los archivos previos de `04_informe/`
quedan con huella idéntica (SC-008).

## 4. Corregir, agregar, revisar y firmar

`borrador corregir --seccion resumen --valor "…" --motivo "…" --autor "…"`; `borrador agregar
--titulo "…" --valor "…" …`; `borrador revisar …`; `borrador firmar --firmante "…" --motivo "…"`.
Esperado: una corrección que omite un riesgo o cambia un conteo se rechaza con la huella que lo
decide; las acciones con «Responsable:» o un plazo se rechazan; la firma solo tras «revisado».

## 5. Verificar

Alterar un byte del JSON firmado → código 3; de una evidencia citada → código 3 con la ficha y la
huella esperada; de una entrega intermedia → código 4 con «origen alterado» por sección.

## 6. Entregar a S10

`borrador entregar --json`: secciones, enlaces, cadena S01–S08, conteos e inconsistencias.

## 7. Producto real

`python -m c4a borrador abrir --raiz ..` desde `platform/`. Ver el resultado abajo.

## Resultado de la validación (2026-11-02)

| Paso | Cómo se comprobó | Resultado |
|---|---|---|
| 1 | Suite completa | 589 pruebas, OK |
| 2 | `test_borrador_us1` (FR-001), `test_borrador_cli` (código 2) | Código 2, nada escrito |
| 3 | `test_borrador_us1`: 3 riesgos, 2 vacíos, 6 secciones con huellas, 42 enlaces (3 evidencias); determinismo; previos intactos | OK |
| 4 | `test_borrador_us2`, `test_borrador_cli` | OK |
| 5 | `test_borrador_us4`, `test_borrador_cli` (códigos 3 y 4) | OK |
| 6 | `test_borrador_us4` (entrega completa, sin inconsistencias) | OK |
| 7 | `python -m c4a borrador abrir --raiz ..` | Primer intento: 2 y luego 4 (S08 en reconstrucción por otra sesión). Tras la suite: **0**, 6 secciones, 5 partes «no consta», 27 enlaces, sin firmar; `borrador verificar` → 0; SC-003 y SC-008 comprobados sobre el producto real |
