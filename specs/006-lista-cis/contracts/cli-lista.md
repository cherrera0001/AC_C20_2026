# Contrato: subcomando `lista` de C4A

Se invoca desde `platform/`. Opción común `--raiz` (por defecto `..`). Ningún subcomando toca la red,
escribe fuera de `03_hallazgos/` ni modifica archivos previos de esa carpeta.

| Subcomando | Argumentos | Efecto |
|---|---|---|
| `abrir` | `[--fecha AAAA-MM-DDThh:mm:ssZ]` | Deriva la lista de la entrega de S05 y escribe `lista_s06.json`, `.md` y una ficha `lista-<id>.md` por fila. `--fecha` solo se usa en el historial |
| `corregir` | `--fila ID --campo justificacion --valor --motivo --autor [--fecha]` | Corrige la justificación; la fila queda «revisado»; anula una firma previa |
| `anadir` | `--control --identificador --justificacion --fuente --motivo --autor [--fecha]` | Alta a mano, «seleccionado». Confirmación: `confirmado` si el id consta en el catálogo y no es documental; `pendiente-documental` si es documental; `pendiente-confirmar` si no consta |
| `descartar` | `--fila ID --motivo --autor [--fecha]` | La fila deja de estar seleccionada; no se borra |
| `recuperar` | `--fila ID --motivo --autor [--fecha]` | Revierte un descarte (solo sobre una descartada) |
| `revisar` | `--autor --motivo [--fecha]` | Marca el producto «revisado» |
| `firmar` | `--firmante --motivo [--fecha]` | Requiere «revisado», justificación en cada fila seleccionada y el perfil de origen sin cambios; firma con la huella de los bytes guardados. No abre la compuerta |
| `verificar` | — | Recalcula la huella del producto, la del perfil de origen y la de cada evidencia ancla |
| `entregar` | `[--json]` | Controles seleccionados para S07, con justificación, estado de confirmación y huellas; si está firmado |

## Códigos de salida

| Código | Significado |
|---|---|
| 0 | Hecho (en `verificar`: íntegro) |
| 1 | Rechazado por regla de edición (motivo vacío, texto prohibido, campo no válido, fila inexistente o duplicada, firma sin requisitos) |
| 2 | Falta la entrega de S05, el producto o un argumento |
| 3 | Una huella no corresponde a los bytes guardados (producto firmado o evidencia ancla) |
| 4 | El perfil de origen cambió: se advierte y no se escribe (en `verificar`: origen cambiado o ancla no vigente) |

## API de Python (para S07–S10)

- `lista.cargar(raiz)`, `lista.abrir(raiz, fecha=None)`, `lista.corregir(...)`, `lista.anadir(...)`,
  `lista.descartar(...)`, `lista.recuperar(...)`, `lista.revisar(...)`, `lista.firmar(...)`,
  `lista.verificar(raiz) -> dict`, `lista.estado_efectivo(raiz) -> str`, `lista.entregar(raiz) -> dict`,
  `lista.ruta_ficha(id)`, `lista.ListaError(mensaje, codigo)`.
- `entregar` devuelve `{producto, firmado, estado, origen, catalogo, controles, contados}`
  (ver `data-model.md`).

## Ajustes de la implementación (2026-11-02)

- Campos agregados (sin renombrar): `catalogo`, `vacios`, `candidatos_alcance` en el JSON; `por`,
  `nota_documental` por fila; anclajes con `funcion`, `cita`, `riesgo`, `dominio`; `fuente` con valor
  también en las propuestas; `catalogo`, `contados.pendiente_documental`, `pendiente_confirmar` y
  `fuera_de_la_entrega` en la entrega; `codigo`, `marcas_por_fila` en `verificar`.
- Los anclajes de tipo `vacio` dejaron de existir (FR-003): los vacíos se declaran aparte.
