# Quickstart: S07 — El encargo

Validación de punta a punta con fixtures sintéticos rotulados como tales, y luego con el producto real.
Ningún paso toca la red ni el objetivo. Ningún paso firma: el encargo no se firma.

## 1. Línea base

Desde `platform/`:

```text
python -m unittest discover -s tests -p "test_*.py"
```

## 2. Sin la lista de S06 (o sin una entrega intermedia)

Con un repositorio sin `03_hallazgos/lista_s06.json` (o sin `03_hallazgos/enunciados_s03.json`),
`encargo abrir --raiz <raiz>` termina con código 2, nombra el archivo que falta y no crea archivos
`01_plan/encargo*` (FR-001).

## 3. Abrir con la cadena sintética

Con `tests/encargo_fixtures.py` (cadena S01–S06 sintética, «FIXTURE SINTÉTICO — no es el ejercicio»):

```text
encargo abrir --raiz <raiz_fixture> --fecha 2026-10-26T10:00:00Z
```

Esperado: un paso por sprint S01, S03–S06 y un paso S02 por dominio (más «el activo como un todo» si
tiene vacíos), cada uno con la huella de su entrega; una condición por vacío de S03 con su motivo;
`encargo_s07.json`, `.integridad.json`, `.md` y una ficha por paso. Repetir `abrir` produce bytes
idénticos (SC-005).

## 4. Corregir, condicionar, excluir y revisar (sin firma)

```text
encargo corregir    --raiz <raiz_fixture> --paso <E-…> --campo descripcion --valor "..." --motivo "..." --autor "..."
encargo condicionar --raiz <raiz_fixture> --paso <E-…> --condicion "..." --motivo "..." --autor "..."
encargo excluir     --raiz <raiz_fixture> --paso <E-…> --motivo "..." --autor "..."
encargo revisar     --raiz <raiz_fixture> --autor "..." --motivo "..."
```

Esperado: cada acción queda en el historial con autor, fecha y motivo; la integridad toma el autor y
la fecha del último evento; no existe archivo de firma.

## 5. Verificar y entregar

```text
encargo verificar --raiz <raiz_fixture>          # 0 íntegro · 3 integridad · 4 origen alterado
encargo entregar  --raiz <raiz_fixture> --json   # encargo completo para S08
```

Alterar un byte del JSON, de la vista o de una ficha → código 3. Cambiar la huella de una entrega
de origen → código 4 y el paso de ese sprint aparece con «origen alterado»; `abrir` termina con 4 sin
escribir hasta que el auditor decide con `--autor` y `--motivo`.

## 6. Producto real (sin firmar)

```text
python -m c4a encargo abrir --raiz ..
```

Comprobar con una búsqueda que `01_plan/encargo*` no contiene estados de cumplimiento, direcciones de
red, formas de puerto, comando ni credencial, y registrar los conteos en `tasks.md` → Notes.

## Resultado de la validación (2026-11-02)

- Pasos 1–5: cubiertos por `tests/test_encargo_us1.py` … `test_encargo_us4.py` y
  `test_encargo_cli.py` (39 pruebas, en verde).
- Paso 6: ver `tasks.md` → Notes (T037).
