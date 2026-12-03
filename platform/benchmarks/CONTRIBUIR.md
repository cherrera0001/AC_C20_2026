# Cómo aportar un caso de evaluación (para un segundo autor)

Un caso medido por su propio autor sobrestima los detectores. Un caso nuevo debería escribirlo alguien que
**no** vea el código del detector, a partir de la descripción del riesgo.

1. Crea `sinteticos/<nombre>/caso.json` y `sinteticos/<nombre>/objetivo/`.
2. `caso.json`: `id`, `rotulo` exacto «FIXTURE SINTÉTICO — no es el ejercicio», `detectores` (ids de
   `c4a catalog`) y `esperado`: lista de `{detector, archivo}` que DEBEN marcarse. Todo archivo de
   `objetivo/` que no figure se considera negativo (un hallazgo allí es un falso positivo).
3. Incluye siempre negativos plausibles (código saneado, comentado, constante), no solo positivos.
4. Escribe la verdad esperada **antes** de ejecutar. No ajustes el caso para que pase; un FN/FP es un dato.
5. Sin secretos reales, IP, credenciales ni procedimientos de explotación (principio V).
6. Evita detectores que dependan del sistema de archivos (`permissions` marca todo como 777 en `/mnt/c`).
7. Ejecuta `python3 -m c4a bench ejecutar` y `python3 -m unittest tests.test_bench` (actualiza los totales).
