# Plan de remediación

Ordenado por prioridad combinada (severidad técnica + obligación legal).

| Prioridad | ID | Hallazgo | Componente | Acción | Responsable sugerido | Plazo sugerido |
|---|---|---|---|---|---|---|
| 6,9 | F-daa6154f80 | Archivo de entorno presente: .env | `.env` | Sacar el .env del control de versiones, rotar cualquier secreto expuesto y usar un gestor de secretos. | Rol Técnico de Investigación | 30 días |