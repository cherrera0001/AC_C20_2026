# Contrato: subcomando `cita` de C4A

Se invoca desde `platform/`. Opción común `--raiz` (por defecto `..`). Ningún subcomando toca la red,
escribe fuera de `03_hallazgos/` ni modifica archivos previos de esa carpeta.

| Subcomando | Argumentos | Efecto |
|---|---|---|
| `abrir` | `[--fecha AAAA-MM-DDThh:mm:ssZ]` | Deriva la cita de la entrega de S03 y escribe `citas_s04.json`, `.md` y una ficha `cita-<id>.md` por cita. `--fecha` solo se usa en el historial |
| `corregir` | `--cita ID --campo {marco,control,fundamento,fuente} --valor --motivo --autor [--fecha]` | Registra la corrección; anula una firma previa. `marco` solo admite los valores de `MARCOS`; `control` con el valor `pendiente-confirmar` deja la cita sin control; `fuente` registra la fuente que declara el auditor |
| `agregar` | `--cita ID --marco --control --fundamento [--fuente] --motivo --autor [--fecha]` | Añade una correspondencia adicional del auditor. Un marco fuera de la constitución se registra como `aporte del auditor` con el nombre escrito y estado `pendiente-confirmar` |
| `descartar` | `--cita ID --motivo --autor [--fecha]` | Marca la cita descartada; no la borra |
| `restablecer` | `--cita ID --motivo --autor [--fecha]` | Revierte un descarte |
| `revisar` | `--autor --motivo [--fecha]` | Marca el producto «revisado» |
| `firmar` | `--firmante --motivo [--fecha]` | Requiere «revisado», marco en cada cita vigente y fuente en cada `aporte del auditor`; escribe la firma con la huella de los bytes guardados |
| `verificar` | — | Recalcula la huella del producto, la de la entrega de S03 y la de cada evidencia citada |
| `entregar` | `[--json]` | Lista para S05: citas vigentes con sus campos, estado del identificador y huellas; vacíos heredados; si está firmado |

## Códigos de salida

| Código | Significado |
|---|---|
| 0 | Hecho (en `verificar`: íntegro) |
| 1 | Rechazado por regla de edición |
| 2 | Falta la entrega de S03, el producto o un argumento |
| 3 | Una huella no corresponde a los bytes guardados (producto firmado o evidencia citada) |
| 4 | La entrega de S03 cambió: se advierte y no se escribe (en `verificar`: entrega cambiada o riesgo no vigente) |

## API de Python (para S05)

- `cita.cargar(raiz)`, `cita.entregar(raiz) -> dict`, `cita.estado_efectivo(raiz) -> str`,
  `cita.verificar(raiz) -> dict`.
- `entregar` devuelve `{producto, firmado, estado, entrega, citas, vacios, pendientes}`; cada cita con
  `id`, `riesgo {id, condicion}`, `marco` (o `null`), `control` (o `null`), `identificador {estado, fuente}`,
  `fundamento`, `correspondencias_adicionales`, `evidencias` y `marcas` (`CAMPOS_ENTREGA`).

## Ajustes de la implementación (2026-11-02)

- `corregir --campo` usa `fuente` en lugar de `motivo`: la cita no tiene campo `motivo` (el motivo de
  cada corrección ya es obligatorio), y US3 escenario 2 y T023 piden registrar la fuente que aporta el
  auditor.
- `agregar` admite `--fuente` opcional, para la fuente declarada del identificador.
- `verificar` termina con 3 o 4 según la causa (antes solo se describía el 3).
