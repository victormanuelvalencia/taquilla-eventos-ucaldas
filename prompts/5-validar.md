# Fase 5: Validar

## Entrada

- `AGENTS.md` y `docs/arquitectura.md`.
- `specs/<NNN-nombre>/spec.md`, `plan.md` y `tasks.md`.
- El código implementado, el script de datos de demostración y el reloj controlable.

## Produce

`specs/<NNN-nombre>/validacion.md` con estas dos secciones:

```markdown
# Validación: <NNN> <nombre>

## Validación funcional

| Escenario | Resultado | Evidencia |
|-----------|-----------|-----------|
| <nombre del escenario> | Cumple o No cumple | <pasos ejecutados en interfaz web / datos de demo / reloj controlable y archivo, clase o método que lo demuestra> |

## Validación arquitectónica

- Regla de dependencia: <cumple o no; si no, listar los imports que la violan en el núcleo>.
- Cambio por configuración (si aplica a pasarela/mensajería): <cumple o no; confirmar 0 cambios en el núcleo>.
- Puerto de reloj y persistencia relacional (si aplica): <dónde se evidencian en el código>.
- ADR citados en `plan.md`: <dónde se ve cada uno en el código>.
- Convenciones de `AGENTS.md` (Clean Code y SOLID): <cumple o no, con ejemplos>.
```

## Reglas

- Revisar escenario por escenario. Un escenario sin evidencia concreta se marca "No cumple".
- No corregir nada en esta fase: solo reportar.
- Para cada "No cumple", indicar si el problema está en el código o en la especificación.
- Al terminar, detenerse y esperar revisión.