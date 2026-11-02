# Research: S07 — El encargo

Resuelve las incógnitas del plan. Sin NEEDS CLARIFICATION abiertos.

## D1: qué pasos componen el encargo

- **Decision**: un paso por sprint de origen (S01 alcance, S03 enunciado, S04 cita, S05 perfil, S06 lista)
  y un paso S02 por dominio del alcance no excluido, más un paso S02 «el activo como un todo» cuando la
  entrega de S02 o los vacíos de S03 lo nombran. Identificador `short_id("E", sprint, slug)`
  (`E-` + 10 hex), estable ante correcciones. Los pasos a mano del auditor usan el sprint `MAN` y el
  texto completo de la descripción.
- **Rationale**: FR-003 pide «hechos a verificar por dominio»; los demás sprints se repiten como un
  todo. El id determinista sostiene FR-009.
- **Alternatives**: un paso por hecho (descartado: el encargo describe el trabajo, no repite el
  resultado); identificador secuencial (descartado: depende del orden).

## D2: tipo de evidencia esperado por dominio

- **Decision**: `documental` cuando la fila del alcance lleva la observación «no se acredita con una
  prueba técnica» (la misma que usa S02) o algún vacío del dominio tiene el motivo «requiere solicitud
  documental»; si no, `técnica, solo con la compuerta vigente`.
- **Rationale**: la constitución («Marcos, estados y evidencia»): un control de políticas, personas o
  procesos no se acredita con una prueba de red. Se nombra el tipo de evidencia, nunca el procedimiento
  (principio V).

## D3: condiciones de la repetición

- **Decision**: una condición por vacío heredado de la entrega de S03 (`enunciado.entregar()["vacios"]`),
  en el paso de su dominio, con `motivo` heredado y un texto fijo por causa:
  - `compuerta cerrada` → verificar cuando la autorización esté firmada y vigente en la corrida que repite;
  - `requiere solicitud documental` → solicitar la evidencia documental con origen declarado (no una
    prueba técnica);
  - `sin evidencia` → verificar cuando conste evidencia admisible;
  - la marca `alcance pendiente` añade «confirmar antes el dominio en el alcance».
  Un dominio sin hechos ni vacíos recibe una condición derivada (`origen: S02`, motivo `sin evidencia`);
  un dominio pendiente sin vacío recibe una derivada (`origen: S01`, motivo `alcance pendiente`). El
  auditor añade condiciones propias (`origen: auditor`) con `condicionar`.
- **Rationale**: FR-004, SC-007 (el conteo de condiciones heredadas coincide con los vacíos de S03) y
  US3 (el motivo se hereda, no se rellena).
- **Alternatives**: una condición genérica por dominio sin hechos (lo que hacía el código previo;
  descartado: pierde el motivo y no cuadra con S03).

## D4: cambio en la cadena de origen

- **Decision**: `abrir` compara la huella de cada entrega S01–S06 con la registrada. Si cambió y no hay
  decisión del auditor, termina con código 4 y no escribe (FR-013, SC-009). Con `--autor` y `--motivo`,
  registra el evento `actualizacion_origen` (huellas anteriores y nuevas, pasos retirados y condiciones
  resueltas) y vuelve a derivar. Un paso cuyo origen desapareció se conserva como «no repetible» con la
  marca `origen retirado` («ningún paso se borra»); una condición que dejó de constar queda registrada
  en el evento («la historia conserva que fue condición»).
- **Rationale**: el encargo no tiene firma que proteger; lo que se protege es la decisión del auditor de
  repetir sobre otra versión del trabajo.

## D5: integridad y verificación

- **Decision**: `01_plan/encargo_s07.integridad.json` registra la huella SHA-256 del JSON y de cada archivo
  escrito (vista y fichas), con autor y fecha. `verificar` recalcula: integridad (JSON y archivos), cadena
  S01–S06 (por sprint) y evidencias alteradas del registro (`registro.verificar`); informa
  `pasos_alterados` (ids con «origen alterado»). Código 3 si falla la integridad; 4 si solo cambió el
  origen; 0 si todo coincide.
- **Rationale**: FR-008, SC-003 («JSON o cualquier ficha»), principio III. La vista no incluye el
  resultado de `verificar` para no depender de su propio registro de integridad.

## D6: determinismo

- **Decision**: `alcance.serializar` (claves ordenadas, sangría 2, UTF-8, salto final) y escritura binaria;
  la integridad toma autor y fecha del último evento del historial; `--fecha` solo entra en eventos.
- **Rationale**: FR-009, SC-005.

## D7: forma de la entrega a S08

- **Decision**: se conserva `{producto, integro, estado, cadena, pasos, resumen, contados, nota}` y se
  agregan `condiciones`, `exclusiones`, `pasos_alterados` y `codigo_verificacion`; cada paso de la entrega
  lleva `marcas` (con «origen alterado» cuando corresponde) y `contados` agrega `origen_alterado` y
  `condiciones`. `resumen` agrega `condiciones`, `condiciones_heredadas`, `vacios_por_causa` y
  `dominios_condicionados`, que S08 usa para decir los vacíos con su causa.
- **Rationale**: FR-012, FR-015; S08–S10 consumen la entrega y no se rompe su forma (solo se agregan
  campos).
