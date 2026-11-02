# Contrato: subcomando `perfil` de C4A

Se invoca desde `platform/`. Opción común `--raiz` (por defecto `..`). Ningún subcomando toca la red,
escribe fuera de `03_hallazgos/` ni modifica archivos previos de esa carpeta.

| Subcomando | Argumentos | Efecto |
|---|---|---|
| `abrir` | `[--fecha AAAA-MM-DDThh:mm:ssZ]` | Deriva el perfil de la entrega de S04 y escribe `perfil_s05.json`, `.md` y las seis fichas `perfil-<funcion>.md`. `--fecha` solo se usa en el historial |
| `corregir` | `--funcion F --campo sintesis --valor --motivo --autor [--fecha]` | Corrige la síntesis; la sección queda «revisado» y la síntesis cuenta como del auditor; anula una firma previa |
| `asignar` | `--cita ID [--funcion F] [--adicional] --motivo --autor [--fecha]` | Sin `--adicional`: mueve el riesgo citado a `F` (sin `--funcion`: «no asignado»). Con `--adicional`: agrega `F` a las funciones que ya informa |
| `revisar` | `--autor --motivo [--fecha]` | Marca el producto «revisado» |
| `firmar` | `--firmante --motivo [--fecha]` | Requiere «revisado», las seis síntesis del auditor y la cita de origen sin cambios; escribe la firma con la huella de los bytes guardados. No abre la compuerta |
| `verificar` | — | Recalcula la huella del producto, la de la cita de origen y la de cada evidencia citada |
| `entregar` | `[--json]` | Seis secciones para S06 con sus riesgos vigentes, vacíos, evidencias y si está firmado |

`F` ∈ {Gobernar, Identificar, Proteger, Detectar, Responder, Recuperar}.

## Códigos de salida

| Código | Significado |
|---|---|
| 0 | Hecho (en `verificar`: íntegro) |
| 1 | Rechazado por regla de edición (motivo vacío, texto prohibido, campo o función no válidos, firma sin requisitos) |
| 2 | Falta la entrega de S04, el producto o un argumento |
| 3 | Una huella no corresponde a los bytes guardados (producto firmado o evidencia citada) |
| 4 | La cita de origen cambió: se advierte y no se escribe (en `verificar`: origen cambiado o riesgo no vigente) |

## API de Python (para S06–S10)

- `perfil.cargar(raiz)`, `perfil.abrir(raiz, fecha=None)`, `perfil.corregir(...)`, `perfil.reasignar(raiz,
  cita_id, funcion|None, motivo, autor, fecha=None)`, `perfil.agregar_funcion(raiz, cita_id, funcion, motivo,
  autor, fecha=None)`, `perfil.revisar(...)`, `perfil.firmar(...)`, `perfil.verificar(raiz) -> dict`,
  `perfil.estado_efectivo(raiz) -> str`, `perfil.entregar(raiz) -> dict`, `perfil.ruta_ficha(funcion)`,
  `perfil._slug` (lo usa `cierre.py`), `perfil.PerfilError(mensaje, codigo)`.
- `entregar` devuelve `{producto, firmado, estado, origen, secciones, sin_asignar, vacios_comunes, contados}`
  (ver `data-model.md`). Cada riesgo trae `cita`, `riesgo`, `marco`, `control`, `identificador`, `dominio`,
  `hecho`, `evidencias` (ids) y `asignacion`.

## Ajustes de la implementación (2026-11-02)

- Campos agregados (sin renombrar): `sintesis_por`, `no_consta`, `marcas` persistido, `riesgos[].dominio`,
  `riesgos[].hecho`, `riesgos[].evidencias`, `riesgos[].asignacion`, `citas_excluidas`, `contados` en la
  entrega; `verificar` agrega `codigo`, `riesgos_alterados`, `secciones_no_vigentes`, `marcas_por_seccion`.
- `asignar --adicional` y `perfil.agregar_funcion` son nuevos.
