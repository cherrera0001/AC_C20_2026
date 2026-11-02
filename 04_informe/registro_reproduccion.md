# Registro de reproducción

Ejecución RUN-20261102T212800Z-77e3 · hash de resultado `9907122977c16967…`

Cómo reproducir la auditoría completa:

```
python3 -m c4a run --config audit.example.json
python3 -m c4a reproduce --run RUN-20261102T212800Z-77e3
```

La reproducción re-ejecuta la auditoría y compara cada hallazgo por id determinista y por hash de evidencia. Estados posibles: reproducido, parcial, no reproducido.

| ID | Estado | Comando de verificación |
|---|---|---|
| F-daa6154f80 | detected | `test -f ".env" && echo PRESENTE` |