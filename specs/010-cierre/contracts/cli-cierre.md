# Contrato: subcomando `cierre` de C4A

Se invoca desde `platform/`. Opción común `--raiz` (por defecto `..`). Ningún subcomando toca la
red, publica, entrega ni escribe fuera de `04_informe/`.

| Subcomando | Argumentos | Efecto |
|---|---|---|
| `abrir` | `[--fecha] [--autor --motivo]` | Informe de cierre desde el borrador firmado: secciones, tabla de recorrido recalculada, registro en blanco. `--autor`/`--motivo` solo para rehacer un cierre firmado |
| `corregir` | `--entrada ID [--campo {afirmacion,seccion}] --valor --motivo --autor` o `--seccion NOMBRE --valor --motivo --autor` | Corrige una entrada o la redacción de una sección; se rechaza si contradice el borrador firmado |
| `resolver` | `--entrada ID [--modo {declarar,corregir}] --motivo --autor` | Declara un enlace abierto, o lo da por corregido si ya vuelve a verificar |
| `concluir` | `--texto --motivo --autor` | Conclusión del auditor, identificada como su texto |
| `registrar` | `--tercero --recorridos N --verificados N [--no-verifica ID]… [--entendido {si,no}] --observaciones [--fecha]` | Registra el recorrido del tercero sobre el informe firmado, fuera de la firma |
| `revisar` | `--autor --motivo` | Marca «revisado» |
| `firmar` | `--firmante --motivo` | Requiere «revisado» y ningún enlace sin resolver; no publica |
| `verificar` | — | Recalcula producto, borrador de origen y cada enlace |

## Códigos de salida

| Código | Significado |
|---|---|
| 0 | Hecho (en `verificar`: íntegro) |
| 1 | Rechazado por regla |
| 2 | Falta el borrador de S09, el producto o un argumento |
| 3 | Huella del producto que no corresponde o enlace sin resolver |
| 4 | El borrador de origen cambió (cierre firmado no se rehace solo) |
| 5 | El borrador de S09 no está firmado |

## API de Python

`cierre.cargar`, `abrir`, `corregir`, `resolver`, `concluir`, `registrar`, `revisar`, `firmar`,
`verificar`, `estado_efectivo`, `recalcular`, `cargar_recorrido`, `enmascarar`.
