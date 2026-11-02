# Quickstart: S10 — El cierre

Validación de punta a punta con la cadena sintética de `tests/borrador_fixtures.py` («FIXTURE
SINTÉTICO — no es el ejercicio») y luego con el producto real. Ningún paso toca la red.

## Pasos

1. Línea base: suite completa desde `platform/` en verde.
2. Sin borrador: `cierre abrir` → 2, nada escrito.
3. Borrador sin firmar: `cierre abrir` → 5, nada escrito.
4. Borrador firmado: `cierre abrir` → secciones del borrador, tabla con una entrada por
   afirmación, todas `verifica`, registro en blanco. Repetir → bytes idénticos.
5. Alterar un byte de una evidencia citada: `cierre verificar` → 3 con la ficha y la huella
   esperada; `cierre abrir` la marca `no-verifica`; `firmar` se rechaza.
6. `cierre resolver --modo declarar` (o restaurar los bytes y `--modo corregir`), `concluir`,
   `revisar`, `firmar`.
7. El tercero recorre el informe firmado y se registra con `cierre registrar`; la firma no cambia;
   `cierre verificar` → 0.
8. Producto real: `cierre abrir --raiz ..` exige el borrador real firmado.

## Resultado de la validación (2026-11-02)

Demostración por la CLI sobre la cadena sintética (FIXTURE SINTÉTICO):

| Paso | Resultado |
|---|---|
| 2 | `cierre abrir` → 2 («falta el producto anterior de S09») |
| 3 | `borrador abrir` → 0 (6 secciones, 3 partes «no consta», 39 enlaces); `cierre abrir` → 5 |
| 4 | `borrador revisar`/`firmar` → 0; `cierre abrir` → 0: 39 entradas, 39 verifican |
| 5 | Un byte de una evidencia: `cierre verificar` → 3; `cierre abrir` → 38 verifican, 1 sin resolver |
| 6 | `resolver` (declarar) → `declarado`; `concluir` → conclusión `K-…` del auditor; `revisar`, `firmar` → 0 |
| 7 | `registrar` (recorridos 12, verificados 11, 1 no verificado, entendido sí) → 0, sin anular la firma; `verificar` → 0 «firmado» |
| Búsqueda SC-003 | En `cierre_s10.json`, `informe-cierre.md` y `cierre_s10.recorrido.json`: cero estados de cumplimiento y cero direcciones de red |
| 8 | Con el borrador real regenerado y sin firmar, `cierre abrir --raiz ..` → 5, nada escrito. Dependencia humana: el auditor firma el borrador (S09 T036) y abre el cierre (S10 T035) |

Pruebas automáticas que cubren los mismos pasos: `test_cierre_us1`–`us4` y `test_cierre_cli`.
El recorrido real por un tercero (SC-002, SC-010, SC-012) es humano.
