# Contrato: subcomando `frases` de C4A

Se invoca desde `platform/`. Opción común `--raiz` (por defecto `..`). Ningún subcomando toca la red,
escribe fuera de `04_informe/` ni modifica los productos previos de esa carpeta.

| Subcomando | Argumentos | Efecto |
|---|---|---|
| `abrir` | `[--fecha]` | Propone las dos frases desde `encargo.entregar` y escribe `frases_s08.json`, `.md` y las dos fichas. Sin encargo: 2. Encargo cambiado: aviso; si las frases están firmadas, 4 sin escribir |
| `corregir` | `--frase {gerencia,tecnica} --valor --motivo --autor [--fecha]` | Corrige la redacción; se rechaza (1) si rompe la consistencia, con el detalle por dimensión, o si el texto es prohibido o favorable; anula una firma previa |
| `revisar` | `--autor --motivo [--fecha]` | Marca el producto «revisado» |
| `firmar` | `--firmante --motivo [--fecha]` | Requiere «revisado», ambas frases completas y consistentes, y el encargo sin cambios ni «origen alterado»; escribe la firma con la huella de los bytes guardados. No abre la compuerta |
| `verificar` | — | Recalcula la huella contra la firma, la de la entrega de S07 y la consistencia por dimensión |
| `entregar` | `[--json]` | Las dos frases para S09 con conteos verificados, huella de S07 y estado de firma |

## Códigos de salida

| Código | Significado |
|---|---|
| 0 | Hecho (en `verificar`: íntegro, consistente y con el encargo vigente) |
| 1 | Rechazado por regla de edición |
| 2 | Falta el encargo de S07, el producto o un argumento |
| 3 | Huella que no corresponde a los bytes guardados, o inconsistencia entre frases (`verificar`, `entregar`) |
| 4 | El encargo de S07 cambió (o tiene pasos con «origen alterado»): `abrir` firmado, acción del auditor o `verificar` |

## API de Python (para S09)

- `frases.cargar(raiz)`, `frases.entregar(raiz) -> dict`, `frases.verificar(raiz) -> dict`,
  `frases.estado_efectivo(raiz) -> str`, `frases.contar(texto, frase) -> dict`.
- `entregar` devuelve `{producto, firmado, estado, origen, gerencia, tecnica, conteos, inconsistencias,
  integro, marcas, pasos_origen_alterado}` (ver `data-model.md`).
