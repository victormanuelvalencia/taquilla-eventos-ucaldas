# Fase 3: Descomponer

## Entrada

- `AGENTS.md` y `docs/arquitectura.md` (o `docs/drivers.md` y `docs/adr/` si `arquitectura.md` aún no está cerrado).
- `specs/<NNN-nombre>/spec.md` y `plan.md`, ya aprobados.

## Produce

`specs/<NNN-nombre>/tasks.md` con este formato:

```markdown
# Tareas: <NNN> <nombre>

- [ ] <CU-xx>-T01 <Título corto>
      Estimación: <2 a 4> h
      Archivos: <rutas que se crean o cambian>
      Escenarios: <números de los escenarios de spec.md que atiende>
      Depende de: <<CU-xx>-Tyy o "ninguna">

- [ ] <CU-xx>-T02 ...
```

## Reglas

- **Granularidad por capa:** Genera entre **4 y 8 tareas** por caso de uso (hasta 9 solo si es el primer caso de uso que crea el andamiaje base). Cada tarea debe estimarse entre **2 y 4 horas** (nunca superar 4 h) y corresponder a una unidad funcional cohesiva y revisable en una sola sesión.
- **Agrupar archivos pequeños:** No crees tareas separadas de 1 hora para archivos individuales pequeños (enums, excepciones, DTOs simples, `package.json`, `tsconfig.json`, `index.html`, `.env.example`, etc.); agrúpalos dentro de la tarea de su misma capa.
- **Orden arquitectónico:** Ordenar de adentro hacia afuera según las capas: dominio, puertos y aplicación, adaptadores/infraestructura, frontend/composición y validación.
- **Cobertura completa:** Todo escenario de `spec.md` debe aparecer en al menos una tarea.
- **Calidad:** Incluir consideraciones de seguridad, concurrencia y manejo de errores dentro de las tareas de la capa donde apliquen.
- **Validación final:** La última tarea siempre es la validación funcional y arquitectónica, que produce `validacion.md`.
- **Sin código:** No escribir código fuente en esta fase.
- Al terminar:
  1. Proponer el mensaje de commit: `docs(specs): [S0-08][<CU-xx>] generar spec, plan y tasks de <nombre>`.
  2. Detenerse y esperar revisión.