# Quickstart: S06 — La lista

Validación de punta a punta con fixtures sintéticos rotulados como tales, y luego con el producto real.
Ningún paso toca la red ni el objetivo. Comandos desde `platform/`.

## 1. Línea base

`python -m unittest discover -s tests -p "test_*.py"`.

## 2. Sin entrega de S05

Sin `03_hallazgos/perfil_s05.json`, `lista abrir --raiz <raiz>` termina con código 2 y no escribe nada.

## 3. Abrir con un perfil sintético

Con `tests/lista_fixtures.py` («FIXTURE SINTÉTICO — no es el ejercicio»): `lista abrir --raiz <r> --fecha
2026-10-26T10:00:00Z`. Esperado: controles 1, 3, 4, 7, 12 y 13 propuestos, cada uno con al menos un hecho
ancla y su sección del perfil; 14, 15 y 17 como «candidatos desde el alcance» (solo los sugiere el vacío de
Gobernar); los dos vacíos declarados. Dos aperturas → bytes idénticos.

## 4. Corregir, descartar, recuperar, añadir, revisar y firmar

```text
lista corregir  --raiz <r> --fila <L-…> --campo justificacion --valor "..." --motivo "..." --autor "..."
lista descartar --raiz <r> --fila <L-…> --motivo "no aplica a este activo" --autor "..."
lista recuperar --raiz <r> --fila <L-…> --motivo "..." --autor "..."
lista anadir    --raiz <r> --control "..." --identificador "..." --justificacion "..." --fuente "..." --motivo "..." --autor "..."
lista revisar   --raiz <r> --autor "..." --motivo "..."
lista firmar    --raiz <r> --firmante "..." --motivo "..."
```

## 5. Documental

Con `incidente_tecnico=True`, el control 17 queda «pendiente-documental» con su nota. Al aportar en S02 un
hecho del dominio documental con evidencia documental y reabrir S03–S06, pasa a «confirmado» y el
historial anota el cambio (`actualizacion`).

## 6. Verificar y entregar

`lista verificar`: un byte del JSON o de una evidencia ancla → 3; perfil cambiado o hecho ancla que sale → 4.
`lista entregar --json`: solo los seleccionados vigentes, con `contados`.

## 7. Producto real

`python -m c4a lista abrir --raiz ..` (después de `perfil abrir`). Registrar conteos en `tasks.md` → Notes.

## Resultado de la validación (2026-11-02)

| Paso | Cómo se comprobó | Resultado |
|---|---|---|
| 1 | Suite completa (ver `tasks.md` → Notes) | Ver Notes |
| 2 | `test_lista_us1`, `test_lista_cli` | Código 2, ningún archivo nuevo |
| 3 | `test_lista_us1`: 6 propuestas con hecho ancla, 3 candidatos, una fila por control, determinismo en dos raíces | OK |
| 4 | `test_lista_us2`, `test_lista_cli` | OK |
| 5 | `test_lista_us3` | OK |
| 6 | `test_lista_us4`, `test_lista_cli` | OK |
| 7 | `python -m c4a lista abrir --raiz ..` | Ver `tasks.md` → Notes (T039) |
