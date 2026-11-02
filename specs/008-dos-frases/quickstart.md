# Quickstart: S08 — Las dos frases

Validación de punta a punta con fixtures sintéticos y luego con el producto real. Sin red.

## 1. Línea base

Desde `platform/`: `python -m unittest discover -s tests -p "test_*.py"`.

## 2. Sin encargo

Sin `01_plan/encargo_s07.json`, `frases abrir --raiz <raiz>` termina con 2 y no crea archivos en
`04_informe/` (FR-001).

## 3. Abrir con el encargo sintético

Con `tests/frases_fixtures.py` («FIXTURE SINTÉTICO — no es el ejercicio»; 3 riesgos y 2 vacíos):

```text
frases abrir --raiz <raiz_fixture> --fecha 2026-10-26T10:00:00Z
```

Esperado: dos frases con 3 riesgos y 2 vacíos, cada vacío con la misma causa en ambos registros; la de
gerencia sin identificadores de controles ni rutas; la técnica con la huella del encargo y las
condiciones por dominio. Repetir `abrir` produce bytes idénticos (SC-007).

## 4. Corregir, revisar y firmar

```text
frases corregir --raiz <raiz_fixture> --frase gerencia --valor "..." --motivo "..." --autor "..."
frases revisar  --raiz <raiz_fixture> --autor "..." --motivo "..."
frases firmar   --raiz <raiz_fixture> --firmante "..." --motivo "..."
```

Una corrección que cambia «3 riesgos» por «2 riesgos» se rechaza con la dimensión (`riesgos`).

## 5. Verificar y entregar

```text
frases verificar --raiz <raiz_fixture>          # 0 · 3 huella o inconsistencia · 4 encargo cambiado
frases entregar  --raiz <raiz_fixture> --json   # dos frases para S09 (3 si hay inconsistencias)
```

## 6. Producto real (sin firmar)

```text
python -m c4a frases abrir --raiz ..
```

Comprobar que `04_informe/frases_s08*` y `frase-*.md` no contienen estados de cumplimiento, direcciones
de red, puertos, comandos ni credenciales, y que la gerencia no lleva identificadores de controles.

## Resultado de la validación (2026-11-02)

- Pasos 1–5: `tests/test_frases_us1.py` … `test_frases_us4.py` y `test_frases_cli.py` (32 pruebas, en verde).
- Paso 6: ver `tasks.md` → Notes.
