# Retrospectiva de la iteración 1

Fecha: 05/12/2026, 8:00 p. m.

Asistentes: Andrei Carro Flores (`@Kippie01PW`), Juan José Hernández Velásquez (`@JuaanJoH`), Marita Costilla (`@MaritaCostilla`), Víctor Manuel Valencia Álvarez (`@victormanuelvalencia`)

Modera: Andrei Carro Flores (gerente de calidad y proceso)

Formato: Bien, mejorar, acciones

## Datos de la iteración

| Dato | Valor |
|---|---|
| Horas planeadas | 30 h |
| Horas reales | 23 h |
| Ítems terminados | 5 de 6 |

## Qué salió bien

- El tablero se mantuvo actualizado conforme en lo que se iba trabajando
- Se respetó la arquitectura hexagonal 
- Todos respondieron por su rol
- Si se rechazaba un Pull Request por conflicto en los archivos este se resolvía en menos de 4 horas
- Si había preguntas o se tenían que hacer aclaraciones todo el equipo participaba 

## Qué se puede mejorar

- No se llegó a cubrir el CU-06 por lo que este se tuvo que pasar a la siguiente iteración 
- Las tareas estaban repartidas por un caso de uso por persona, por lo que algunos integrantes no pudieron programar conforme a lo que les tocaba
- Se tuvieron que hacer modificaciones en la asignación de los issues
- Se enviaba un Pull Request para varias tareas, siendo que la regla es un Pull Request por cada tarea

## Acciones

| Acción | Responsable | Verificación | Issue |
|---|---|---|---|
| Mejorar la distribución de tareas en los casos de uso de la iteración 2 y gestionar el backlog en paralelo | @MaritaCostilla | Ningún caso de uso es asignado completamente a un solo integrante y ningún sub-issue supera 4 h | #155 |
| Realizar un Pull Request por cada tarea aplicando la plantilla de PR y auditoría de calidad/dependencias | @victormanuelvalencia (auditoría) y todo el equipo | Cada PR corresponde a una sola tarea (`Closes #id`), aplica `.github/pull_request_template.md` y pasa las verificaciones de calidad y arquitectura | #156 |
| Habilitar GitHub Discussions (Daily) y registrar seguimiento diario escrito | @Kippie01PW | Categoría Daily activa, tablero actualizado antes de cada reunión y resumen diario escrito de lunes a sábado en Iteración 2 | #157 |
| Verificar alineación de specs CU-07 a CU-10 con vistas 4+1 y cierre conjunto de CU-06 y CU-08 | @JuaanJoH | Todos los `spec.md` y `plan.md` de Iteración 2 validados frente a ADR y vistas 4+1 antes de implementar, eliminando el puente temporal DT-03 | #158 |

Cada acción entrará en vigor en la siguiente iteración (iteración 2).
