# Fase 4: Implementar

## Entrada

- `AGENTS.md` y `docs/arquitectura.md`.
- `specs/<NNN-nombre>/spec.md`, `plan.md` y `tasks.md`.
- La tarea indicada en el mensaje de arranque: `<CU-xx>-T<yy>`.

## Produce

El código de esa única tarea (una sesión por tarea).

## Reglas

- Implementar solo la tarea indicada. No adelantar otras tareas ni modificar código ajeno a ella.
- Tocar solo los archivos que lista la tarea. Si hace falta otro archivo, detenerse y preguntar antes de editarlo.
- Respetar estrictamente la regla de dependencia (ningún archivo del núcleo importa un adaptador), Clean Code, SOLID y las convenciones de `AGENTS.md`.
- Si la tarea agrega o cambia un adaptador de pasarela de pago o servicio de mensajería, verificar que no se modifique ningún archivo del núcleo y que el cambio se controle por configuración.
- No usar librerías ni tecnologías que no estén justificadas en un ADR o en `plan.md`.
- Si durante la implementación cambia algún comportamiento acordado, actualizar `spec.md` en el mismo commit.
- Si la especificación es ambigua, preguntar en vez de suponer.
- Al terminar:
  1. Marcar la casilla de la tarea en `tasks.md` (`[X]`).
  2. Listar los archivos creados o modificados y confirmar explícitamente que se respetó la regla de dependencia.
  3. Sugerir el mensaje de commit en formato Conventional Commits: `<tipo>(<ambito>): [<CU-xx>-T<yy>] <descripción corta en imperativo>` (usando `feat`, `fix`, `refactor`, `chore`, `docs` o `style`, según corresponda) y recordar incluir `Closes #<numero-del-sub-issue>` en la descripción del Pull Request.
  4. Detenerse y esperar revisión humana de un integrante distinto del autor.