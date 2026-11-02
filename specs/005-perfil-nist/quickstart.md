# Quickstart: S05 — El perfil

Validación de punta a punta con fixtures sintéticos rotulados como tales, y luego con el producto real.
Ningún paso toca la red ni el objetivo. Comandos desde `platform/`.

## 1. Línea base

```text
python -m unittest discover -s tests -p "test_*.py"
```

## 2. Sin entrega de S04

Con un repositorio sin `03_hallazgos/citas_s04.json`, `perfil abrir --raiz <raiz>` termina con código 2 y
no crea archivos (FR-001; `contracts/cli-perfil.md`).

## 3. Abrir con una entrega sintética

Con `tests/perfil_fixtures.py` («FIXTURE SINTÉTICO — no es el ejercicio»: 3 citas, 2 vacíos):

```text
perfil abrir --raiz <raiz_fixture> --fecha 2026-10-26T10:00:00Z
```

Esperado: seis secciones en el orden de la constitución; Identificar con 2 riesgos, Proteger con 1; Gobernar
«no consta» por solicitud documental; el vacío del activo como un todo en «vacíos sin función derivable»;
`perfil_s05.json`, `.md` y seis fichas. Repetir el comando produce bytes idénticos (SC-007).

## 4. Corregir, asignar, revisar y firmar

```text
perfil asignar  --raiz <r> --cita <C-…> --funcion Detectar --motivo "..." --autor "..."
perfil asignar  --raiz <r> --cita <C-…> --funcion Identificar --adicional --motivo "..." --autor "..."
perfil corregir --raiz <r> --funcion Gobernar --campo sintesis --valor "..." --motivo "..." --autor "..."   (×6)
perfil revisar  --raiz <r> --autor "..." --motivo "..."
perfil firmar   --raiz <r> --firmante "..." --motivo "..."
```

Esperado: cada cambio queda en el historial con valor anterior y nuevo; la firma exige las seis síntesis
del auditor; cambiar algo después elimina la firma (`firma_anulada`).

## 5. Verificar integridad

`perfil verificar --raiz <r>`: alterar un byte de `perfil_s05.json` o de una copia de evidencia citada da
código 3; descartar una cita en S04 da código 4 (riesgo no vigente, origen cambiado).

## 6. Entregar a S06

`perfil entregar --raiz <r> --json`: seis secciones con riesgos vigentes (con marco e identificador, dominio
y hecho), vacíos con motivo, huellas de evidencias y `firmado`.

## 7. Producto real

`python -m c4a perfil abrir --raiz ..`. Registrar en `tasks.md` → Notes los conteos y la búsqueda SC-003.
El auditor mide SC-008 y un tercero hace SC-012 (acción humana).

## Resultado de la validación (2026-11-02)

| Paso | Cómo se comprobó | Resultado |
|---|---|---|
| 1. Línea base | Suite completa (ver `tasks.md` → Notes) | Ver Notes |
| 2. Sin entrega de S04 | `test_perfil_us1` (FR-001) y `test_perfil_cli` (código 2) | Código 2, ningún archivo nuevo |
| 3. Abrir | `test_perfil_us1`: seis secciones, 3 citas, 2 vacíos, asignación por dominio y por NIST, determinismo en dos raíces | OK |
| 4. Corregir y firmar | `test_perfil_us2` y `test_perfil_cli`: historial con anterior y nuevo, función adicional, «no asignado», firma solo con seis síntesis del auditor, `firma_anulada` | OK |
| 5. Verificar | `test_perfil_us4` y `test_perfil_cli`: código 3 (JSON o evidencia), 4 (cita cambiada), «firmado con evidencia alterada» | OK |
| 6. Entregar | `test_perfil_us4`: solo riesgos vigentes, contados, `firmado` | OK |
| 7. Producto real | `python -m c4a perfil abrir --raiz ..` | Ver `tasks.md` → Notes (T040) |
