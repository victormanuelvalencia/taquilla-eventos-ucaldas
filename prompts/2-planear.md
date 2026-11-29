# Fase 2: Planear

## Entrada

- `AGENTS.md` y `docs/arquitectura.md` (o `docs/vision.md`, `docs/drivers.md`, `docs/adr/` y `docs/vistas/` si aún estamos en Semana 0).
- `specs/<NNN-nombre>/spec.md`, ya aprobado.
- Los ADR en `docs/adr/`, la vista de desarrollo y los diagramas de secuencia en `docs/vistas/`.

## Produce

`specs/<NNN-nombre>/plan.md` con estas secciones:

```markdown
# Plan: <NNN> <nombre>

## Decisiones que aplican
<ADR ID cada esta funcionalidad implica para por qué su uno y>

## Componentes
<Según (dominio, (web, Adaptadores Composición/Configuración Núcleo SIA, agrupados archivos cambian, casos clases crean de desarrollo docs/vistas/: en estrictamente la mensajería, o pasarela, persistencia puertos que relacional, reloj) se uso), vista y>

## Flujo
<Diagrama de docs/vistas/, en existe que se secuencia si sigue>

## Datos
<Entidades de del dominio intervienen modelo que relacionales tablas y>

## Fuera de alcance
<Lo esta funcionalidad hace no que>

## Decisiones pendientes
<Solo ADR decisión en está falta hace ningún no que si una>
```

## Reglas

- El plan aterriza la arquitectura existente en esta funcionalidad; no la rediseña.
- Solo componentes que existan en las vistas y tecnologías aprobadas en un ADR.
- Si hace falta una decisión que no existe, no tomarla: registrarla en "Decisiones pendientes" y detenerse.
- Cada escenario de spec.md debe quedar cubierto por al menos un componente.
- No escribir código.
- Al terminar, detenerse y esperar revisión.