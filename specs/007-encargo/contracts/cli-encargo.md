# Contrato: subcomando `encargo` de C4A

Se invoca desde `platform/`. Opción común `--raiz` (por defecto `..`). Ningún subcomando toca la red,
escribe fuera de `01_plan/` ni modifica archivos previos de esa carpeta. Ninguno firma: el encargo es
trabajo escrito para repetir (spec, clarificaciones).

| Subcomando | Argumentos | Efecto |
|---|---|---|
| `abrir` | `[--fecha] [--autor --motivo]` | Deriva el encargo de la cadena S01–S06 y escribe `encargo_s07.json`, `.integridad.json`, `.md` y una ficha por paso. Si la cadena cambió desde la versión anterior, exige `--autor` y `--motivo` (decisión del auditor, evento `actualizacion_origen`); sin ellos termina con 4 y no escribe |
| `corregir` | `--paso ID --campo {descripcion,entrada,salida_esperada} --valor --motivo --autor [--fecha]` | Corrige la redacción de un paso; el paso pasa a «revisado» |
| `anadir` | `--descripcion --entrada --salida --motivo --autor [--fecha]` | Añade un paso a mano (`sprint: MAN`); rechaza un paso con la misma descripción |
| `condicionar` | `--paso ID --condicion --motivo --autor [--fecha]` | Añade una condición del auditor; el paso pasa a «condicionada» |
| `excluir` | `--paso ID --motivo --autor [--fecha]` | Marca el paso «no repetible» (no se borra) |
| `incluir` | `--paso ID --motivo --autor [--fecha]` | Revierte la exclusión (no aplica a un paso con origen retirado) |
| `revisar` | `--autor --motivo [--fecha]` | Marca el encargo «revisado» |
| `verificar` | — | Recalcula la integridad (JSON, vista y fichas), la cadena S01–S06 y las evidencias del registro; informa los pasos con «origen alterado» |
| `entregar` | `[--json]` | Encargo completo para S08 |

Todos los textos libres pasan el filtro de S02: se rechazan estados de cumplimiento, puertos, formas de
comando y de credencial; las direcciones de red se reemplazan con la remisión fija.

## Códigos de salida

| Código | Significado |
|---|---|
| 0 | Hecho (en `verificar`: íntegro y con la cadena vigente) |
| 1 | Rechazado por regla de edición |
| 2 | Falta una entrega de la cadena S01–S06, el encargo o un argumento |
| 3 | La integridad no corresponde a los bytes guardados |
| 4 | La cadena de origen cambió: `abrir` sin decisión del auditor, acción del auditor o `verificar` con origen alterado |

## API de Python (para S08)

- `encargo.cargar(raiz)`, `encargo.entregar(raiz) -> dict`, `encargo.verificar(raiz) -> dict`,
  `encargo.estado_efectivo(raiz) -> str`.
- `entregar` devuelve `{producto, integro, estado, cadena, pasos, resumen, contados, nota, condiciones,
  exclusiones, pasos_alterados, codigo_verificacion}` (ver `data-model.md`).
