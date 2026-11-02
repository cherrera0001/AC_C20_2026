# Contrato: subcomando `borrador` de C4A

Se invoca desde `platform/`. Opción común `--raiz` (por defecto `..`). Ningún subcomando toca la
red, escribe fuera de `04_informe/` ni modifica archivos previos de esa carpeta.

| Subcomando | Argumentos | Efecto |
|---|---|---|
| `abrir` | `[--fecha] [--autor --motivo]` | Ensambla el borrador desde la entrega de S08 y escribe `borrador_s09.json` y `borrador-informe-cierre.md`. `--fecha` solo va al historial. `--autor`/`--motivo` solo sirven para rehacer un borrador firmado cuyo origen cambió (anulan la firma de forma explícita) |
| `corregir` | `--seccion NOMBRE --valor --motivo --autor [--fecha]` | Corrige la redacción de una sección (o un aporte). Se rechaza si omite un ancla del texto propuesto, introduce un conteo que no consta o añade responsables o fechas |
| `agregar` | `--titulo --valor --motivo --autor [--fecha]` | Añade una sección `aporte-<slug>` del auditor, con el mismo filtro |
| `revisar` | `--autor --motivo [--fecha]` | Marca el producto «revisado» |
| `firmar` | `--firmante --motivo [--fecha]` | Requiere «revisado», las seis secciones completas y consistentes y el anexo verificando; escribe la firma |
| `verificar` | — | Recalcula producto, entrega de S08, cadena, origen por sección y cada enlace |
| `entregar` | `[--json]` | El borrador completo para S10 |

## Códigos de salida

| Código | Significado |
|---|---|
| 0 | Hecho (en `verificar`: íntegro) |
| 1 | Rechazado por regla |
| 2 | Falta la entrega de S08 (o S08 no la entrega), el producto o un argumento |
| 3 | Una huella no corresponde: producto firmado, ficha o evidencia del anexo |
| 4 | Cambió el origen: frases de S08 o una entrega intermedia; borrador firmado no se rehace solo |

## API de Python (para S10)

- `borrador.cargar(raiz)`, `entregar(raiz)`, `verificar(raiz)`, `estado_efectivo(raiz)`.
- `entregar` → `{producto, firmado, estado, huella, cliente, origen, cadena, secciones, enlaces,
  conteos, inconsistencias, anexo_rotos}`.
- Utilidades reutilizadas por S10: `texto_seccion`, `contradicciones`, `anclas`,
  `comprobar_enlace`, `NOTA_SIN_COPIA`.
