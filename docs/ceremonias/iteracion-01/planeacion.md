# Acta de Planeación — Iteración 1

> **Proyecto:** Sistema de boletería para eventos culturales universitarios (**Taquilla Eventos UCaldas**)  
> **Repositorio:** [`victormanuelvalencia/taquilla-eventos-ucaldas`](https://github.com/victormanuelvalencia/taquilla-eventos-ucaldas) · **Tablero:** GitHub Projects `#4`  
> **Issue asociado:** `#9` — `[S0-10] Registrar acta de planeación de la Iteración 1`

---

## 1. Encabezado de ceremonia

| Campo | Detalle |
|-------|---------|
| **Ceremonia** | Planeación de la Iteración 1 (cierre de Semana 0 e inicio de construcción) |
| **Fecha de registro** | 30 de noviembre de 2026 |
| **Ventana de la Iteración 1** | 28 de noviembre – 4 de diciembre de 2026 *(6 días hábiles: sábado 28 nov y lunes 30 nov – viernes 4 dic; domingo 29 nov de descanso según [`normas.md`](../../equipo/normas.md))* |
| **Cierre interno objetivo** | 2 – 3 de diciembre de 2026 *(1 a 2 días antes de la entrega oficial del 4 de diciembre, según [`normas.md`](../../equipo/normas.md))* |
| **Modalidad** | Virtual vía Google Meet |
| **Moderador** | Juan José Hernández Velásquez (`@JuaanJoH`) — *Líder de equipo* ([`roles.md`](../../equipo/roles.md)) |
| **Responsable de tablero y capacidad** | Marita Costilla (`@MaritaCostilla`) — *Gerente de planeación* |
| **Redacción del acta** | Conjunta entre Juan José Hernández Velásquez (`@JuaanJoH`, *Líder de equipo*, responsable de actas según [`roles.md`](../../equipo/roles.md)) y Marita Costilla (`@MaritaCostilla`, *Gerente de planeación*, co-asignada en `#9`) |
| **Participantes** | Andrei Carro Flores (`@Kippie01PW`), Juan José Hernández Velásquez (`@JuaanJoH`), Marita Costilla (`@MaritaCostilla`), Víctor Manuel Valencia Álvarez (`@victormanuelvalencia`) |

### Estado previo al arranque (cierre de Semana 0)

- **Ítems de Semana 0 completados (`Hecho`):** `#1` (`[S0-01]`), `#2` (`[S0-02]`), `#3` (`[S0-03]`), `#4` (`[S0-04]`), `#5` (`[S0-05]`), `#6` (`[S0-06]`), `#7` (`[S0-07]`), `#8` (`[S0-08]`) y `#38` (`[S0-09]`).
- **Único ítem pendiente de Semana 0:** `#9` (`[S0-10] Registrar acta de planeación de la Iteración 1`, estado `En curso`, asignado a `@JuaanJoH` y `@MaritaCostilla`), el cual se cierra con la aprobación de esta acta.
- **Estado del tablero `#4`:** `60` ítems totales (`10` de Semana 0, `6` CUs padre + `40` *sub-issues* de Iteración 1 y `4` CUs primarios en `Backlog` para Iteración 2). Los duplicados y *issues* agrupados residuales (`#42`–`#45`) ya fueron cerrados como *not planned* y depurados del tablero.

---

## 2. Objetivo de la Iteración 1

Construir el andamiaje completo de **Arquitectura Hexagonal** (`backend/src/core/` en Python 3.12+ stdlib pura, PostgreSQL + `psycopg` v3, FastAPI y Frontend dual en Vue 3 + TypeScript + Vite) y entregar un **flujo funcional de extremo a extremo** que permita:

1. **Al Organizador:** registrar y editar eventos en estado `borrador` con localidades, aforos y precios en COP (`CU-01`), y publicarlos en cartelera bloqueando la edición posterior de localidades (`CU-02`).
2. **Al Comprador (sin cuentas ni contraseñas):** consultar la cartelera pública ordenada cronológicamente y verificar disponibilidad con apoyo del puerto `Reloj` (`RelojSistema` / `RelojControlable`) (`CU-03`), crear una reserva temporal de 10 minutos con control de concurrencia para garantizar **0% de sobreventa** (`CU-04`, **primario**), aplicar automáticamente el descuento institucional vía `ServicioSIA` simulado (`CU-05`), y procesar o reintentar el pago —o confirmar reservas gratuitas de `0 COP`— sobre dos pasarelas intercambiables por configuración previniendo cobros duplicados (`CU-06`, **primario**).

Al cierre de la iteración, cada caso de uso (`CU-01` a `CU-06`) deberá contar con su reporte de validación escenario por escenario (`specs/*/validacion.md`), verificación estática limpia y despliegue local reproducible desde cero, junto con la consolidación de los artefactos arquitectónicos pendientes de la Iteración 1 (aceptación de ADRs y vistas restantes) y la publicación de la etiqueta **`v0.1`** en Git al cierre del 4 de diciembre.

---

## 3. Capacidad real del equipo

Conforme a [`docs/equipo/normas.md`](../../equipo/normas.md), la capacidad proyectada del equipo para la iteración es de **36.00 horas totales**, distribuidas así:

| Concepto | Horas | Porcentaje | Criterio operativo (`normas.md`) |
|----------|------:|-----------:|----------------------------------|
| **Trabajo efectivo comprometido** | **30.00 h** | 83.3% | Suma exacta de los 40 *sub-issues* (`#46`–`#85`) en GitHub Projects `#4` |
| **Reserva para imprevistos** | **6.00 h** | 16.7% | Reservada exclusivamente para bloqueos técnicos, correcciones de revisión o contingencias |
| **Capacidad total proyectada** | **36.00 h** | 100.0% | Ventana de 6 días hábiles (`28 nov – 4 dic 2026`, sin domingo `29 nov`), ~`2 h`/día |

### Distribución de carga por integrante en GitHub Projects `#4`

| Integrante | Usuario GitHub | Rol TSPi en Iteración 1 | Casos de uso asignados | Sub-issues | Carga efectiva | % de carga efectiva |
|------------|----------------|-------------------------|------------------------|-----------:|---------------:|--------------------:|
| **Víctor Manuel Valencia Álvarez** | `@victormanuelvalencia` | Gerente de desarrollo y Gerente de soporte *(doble asignación)* | `CU-01` (`7.00 h`) | 9 | **7.00 h** | 23.3% |
| **Marita Costilla** | `@MaritaCostilla` | Gerente de planeación | `CU-02` (`3.00 h`) + `CU-05` (`3.00 h`), gestión de tablero `#4` y cierre de `[S0-10]` (`#9`) | 11 | **6.00 h** | 20.0% |
| **Juan José Hernández Velásquez** | `@JuaanJoH` | Líder de equipo | `CU-03` (`4.00 h`) + `CU-04` (`6.00 h`) | 13 | **10.00 h** | 33.3% |
| **Andrei Carro Flores** | `@Kippie01PW` | Gerente de calidad y proceso | `CU-06` (`7.00 h`) y control de calidad/PRs | 7 | **7.00 h** | 23.3% |
| **Total equipo** | — | — | `CU-01` a `CU-06` | **40** | **30.00 h** | **100.0%** |

> **Nota de capacidad:** Todos los integrantes desarrollan código y documentación conforme a [`roles.md`](../../equipo/roles.md); la distribución equilibra la carga técnica (`7.00 h`, `6.00 h`, `10.00 h` y `7.00 h`) considerando los roles transversales de Gerencia de desarrollo/soporte (`@victormanuelvalencia`) y Gerencia de planeación (`@MaritaCostilla`). Dado que el Líder de equipo (`@JuaanJoH`) concentra `10.00 h` efectivas (`CU-03` + `CU-04`) además de sus funciones de coordinación y actas, algunos de sus *sub-issues* podrán redistribuirse entre otros integrantes del equipo (apoyándose en el seguimiento diario y la reserva de `6.00 h`) si surgen problemas con los tiempos. Ningún *sub-issue* supera `1.50 h` (cumpliendo holgadamente la restricción `RN-02` / `AGENTS.md` de *sub-issues* ≤ `4 h`). Las `6.00 h` de reserva respaldan la revisión cruzada de Pull Requests, pruebas de concurrencia/modificabilidad, consolidación de ADRs y resolución de bloqueos entre cadenas dependientes.

---

## 4. Roles TSPi vigentes y plan de rotación

De acuerdo con [`docs/equipo/roles.md`](../../equipo/roles.md), al ser un equipo de 4 integrantes se documenta explícitamente la doble asignación del rol de **Gerente de soporte**.

| Rol TSPi | Responsable en Semana 0 e Iteración 1 *(hasta 4 dic 2026)* | Rotación prevista — Iteración 2 *(desde sábado 5 dic 2026)* |
|----------|-----------------------------------------------------------|------------------------------------------------------------|
| **Líder de equipo** | Juan José Hernández Velásquez (`@JuaanJoH`) | Andrei Carro Flores (`@Kippie01PW`) |
| **Gerente de desarrollo** | Víctor Manuel Valencia Álvarez (`@victormanuelvalencia`) | Juan José Hernández Velásquez (`@JuaanJoH`) |
| **Gerente de planeación** | Marita Costilla (`@MaritaCostilla`) | Marita Costilla (`@MaritaCostilla`) |
| **Gerente de calidad y proceso** | Andrei Carro Flores (`@Kippie01PW`) | Víctor Manuel Valencia Álvarez (`@victormanuelvalencia`) |
| **Gerente de soporte** *(doble asignación)* | Víctor Manuel Valencia Álvarez (`@victormanuelvalencia`) | Marita Costilla (`@MaritaCostilla`) |

---

## 5. Ítems seleccionados para la Iteración 1 y orden por dependencias

### Resumen de casos de uso comprometidos

| Issue padre | ID | Caso de uso | Actor | ¿Primario? (`drivers.md`) | Especificación (`specs/`) | Sub-issues | Estimación (h) | Responsable | Estado |
|---|---|---|---|---|---|---:|---:|---|---|
| `#18` | **CU-01** | Registrar y editar evento en borrador | Organizador | No *(habilitante)* | [`001-registrar-evento`](../../../specs/001-registrar-evento/spec.md) | 9 | 7.00 h | `@victormanuelvalencia` | Por hacer |
| `#19` | **CU-02** | Publicar evento en cartelera | Organizador | No *(habilitante)* | [`002-publicar-evento`](../../../specs/002-publicar-evento/spec.md) | 6 | 3.00 h | `@MaritaCostilla` | Por hacer |
| `#20` | **CU-03** | Consultar cartelera pública y disponibilidad | Comprador | No *(habilitante)* | [`003-consultar-cartelera`](../../../specs/003-consultar-cartelera/spec.md) | 7 | 4.00 h | `@JuaanJoH` | Por hacer |
| `#21` | **CU-04** | Crear reserva temporal de boletas | Comprador | **Sí (Primario)** | [`004-crear-reserva`](../../../specs/004-crear-reserva/spec.md) | 6 | 6.00 h | `@JuaanJoH` | Por hacer |
| `#22` | **CU-05** | Consultar SIA y aplicar descuento institucional | Comprador | No *(regla crítica)* | [`005-aplicar-descuento-sia`](../../../specs/005-aplicar-descuento-sia/spec.md) | 5 | 3.00 h | `@MaritaCostilla` | Por hacer |
| `#41` | **CU-06** | Procesar y reintentar pago de reserva | Comprador | **Sí (Primario)** | [`006-procesar-pago`](../../../specs/006-procesar-pago/spec.md) | 7 | 7.00 h | `@Kippie01PW` | Por hacer |
| **Total** | — | **6 Casos de uso** *(2 primarios, 4 habilitantes)* | — | — | — | **40** | **30.00 h** | — | — |

### Justificación de la priorización y cadena de dependencias

Según la matriz de priorización en [`docs/drivers.md`](../../drivers.md#5-matriz-de-priorización), **`CU-04`** y **`CU-06`** son **casos de uso primarios** ubicados en el cuadrante *Atender primero (Zona de riesgo)* por atacar directamente los atributos críticos de cero sobreventa (`EAC-01`), modificabilidad de pasarela (`EAC-02`), testabilidad temporal (`EAC-03`), prevención de doble cobro (`EAC-04`) y compra sin contraseña (`EAC-06`), bajo el cumplimiento estricto de los drivers transversales que rigen la iteración en [`docs/drivers.md`](../../drivers.md) (`RT-01`–`RT-07`, `RN-01`–`RN-02` y `PA-01`–`PA-06`). Sin embargo, requieren los habilitantes `CU-01`, `CU-02`, `CU-03` y `CU-05` para conformar el recorrido completo:

```text
CU-01 (Andamiaje + Evento en borrador)
  ├──▶ CU-02 (Publicar evento e inmutabilidad de localidades)
  └──▶ CU-03 (Puerto Reloj + Migración 002 + Cartelera pública)
         └──▶ CU-04 [PRIMARIO] (Reserva temporal 10 min + Bloqueos PostgreSQL)
                ├──▶ CU-05 (Puerto ServicioSIA + Descuento 50%/30% en CrearReserva)
                └──▶ CU-06 [PRIMARIO] (Máquina de estados de Pago + 2 Pasarelas + Emisión post-commit)
```

1. **`CU-01` (Ruta crítica inicial):** Crea la estructura de `backend/src/core/`, el entorno Docker con PostgreSQL, `import-linter`/`ruff`/`mypy`, la migración `001_esquema_inicial.sql`, el *Composition Root* (`bootstrap.py`), el andamiaje Vue 3 + TypeScript y el **Módulo Web Organizador**. Desbloquea a todo el equipo desde `[CU-01-T01]` (`#46`).
2. **`CU-02`:** Habilita pasar eventos de `borrador` a `publicado` bloqueando cambios en localidades, condición indispensable para que aparezcan en cartelera.
3. **`CU-03`:** Introduce el puerto `Reloj` (`RelojSistema` y `RelojControlable` + `AdaptadorDemoReloj`), la migración `002_reservas_pagos_boletas.sql` y la base del **Módulo Web Comprador**.
4. **`CU-04` (*Primario*):** Sobre `CU-01` y `CU-03`, implementa identificación sin contraseña, vigencia de 10 minutos, tope acumulado de 4 boletas por documento/evento y bloqueo pesimista (`pg_advisory_xact_lock` + `SELECT ... FOR UPDATE`) para garantizar **0% de sobreventa (`EAC-01`)**.
5. **`CU-05`:** Añade `EstadoVinculacionSIA` (redondeo bancario `ROUND_HALF_EVEN`), el puerto `ServicioSIA` y `SIASimulado`, integrándose en `CrearReserva` para fijar el `monto_total_cop` con descuento institucional (50% estudiante, 30% egresado, 50% ambos en máximo 1 boleta por evento).
6. **`CU-06` (*Primario*):** Cierra el flujo de compra con `Pago` (`pendiente`, `rechazado`, `aprobado`, `reembolsado`), prevención de doble cobro (`EAC-04`), confirmación directa de localidades gratuitas (`0 COP`), dos adaptadores intercambiables de `PasarelaPago` (`PasarelaSimuladaA` y `PasarelaSimuladaB`, `EAC-02`) e invocación post-*commit* de `EmitirYEntregarBoletasPort` (mediante adaptador puente temporal `DT-03` hasta construir `CU-08`).

### Ítems reservados en `Backlog` para la Iteración 2

Quedan en estado `Backlog` para especificarse, planearse y descomponerse al cierre de la Iteración 1:
- `#24` **`[CU-07]`** Procesar confirmación tardía de pago *(Primario)*
- `#31` **`[CU-08]`** Emitir y entregar boletas con código QR *(Primario)*
- `#26` **`[CU-09]`** Liberar reservas vencidas y cerrar ventas *(Primario)*
- `#27` **`[CU-10]`** Cancelar evento cultural *(Primario)*

---

## 6. Desglose completo de tareas de la Iteración 1 (40 sub-issues)

Todas las estimaciones, dependencias y estados iniciales corresponden al estado oficial de **GitHub Projects `#4`**. Los `assignees` de los **40 *sub-issues* (`#46`–`#85`)** ya se encuentran sincronizados en GitHub Projects `#4` con el responsable vigente de su caso de uso padre (`#18`–`#22`, `#41`).

### CU-01 — Registrar y editar evento en borrador (`#18` · 9 sub-issues · `7.00 h`)

| Sub-issue | ID y título | Responsable | Est. (h) | Dependencia | Estado |
|---|---|---|---:|---|---|
| `#46` | `[CU-01-T01]` Definir entidades e invariantes de dominio para eventos en borrador | `@victormanuelvalencia` | 0.75 | Ninguna *(andamiaje inicial del dominio)* | Por hacer |
| `#49` | `[CU-01-T02]` Crear puertos y caso de uso RegistrarEvento en el núcleo | `@victormanuelvalencia` | 0.75 | `CU-01-T01` | Por hacer |
| `#50` | `[CU-01-T03]` Configurar entorno Docker PostgreSQL, migración inicial y herramientas del backend | `@victormanuelvalencia` | 0.75 | `CU-01-T02` | Por hacer |
| `#60` | `[CU-01-T04]` Implementar adaptador de persistencia RepositorioEventosPostgres | `@victormanuelvalencia` | 0.75 | `CU-01-T03` | Por hacer |
| `#68` | `[CU-01-T05]` Implementar adaptador HTTP AdaptadorWebOrganizador y DTOs OpenAPI | `@victormanuelvalencia` | 0.75 | `CU-01-T02` | Por hacer |
| `#69` | `[CU-01-T06]` Implementar Composition Root, script de datos demo y guía de arranque | `@victormanuelvalencia` | 0.75 | `CU-01-T04` y `CU-01-T05` | Por hacer |
| `#70` | `[CU-01-T07]` Crear andamiaje base de Frontend Vue 3, enrutador y cliente OpenAPI | `@victormanuelvalencia` | 0.75 | `CU-01-T06` | Por hacer |
| `#71` | `[CU-01-T08]` Implementar Módulo Web Organizador para eventos y localidades | `@victormanuelvalencia` | 1.25 | `CU-01-T07` | Por hacer |
| `#72` | `[CU-01-T09]` Ejecutar validación funcional y arquitectónica de CU-01 | `@victormanuelvalencia` | 0.50 | `CU-01-T06` y `CU-01-T08` | Por hacer |
| **Subtotal** | **9 tareas** | `@victormanuelvalencia` | **7.00 h** | — | — |

### CU-02 — Publicar evento en cartelera (`#19` · 6 sub-issues · `3.00 h`)

| Sub-issue | ID y título | Responsable | Est. (h) | Dependencia | Estado |
|---|---|---|---:|---|---|
| `#73` | `[CU-02-T01]` Implementar método publicar() e invariantes de publicación en el dominio | `@MaritaCostilla` | 0.50 | Base de dominio de `CU-01-T01` | Por hacer |
| `#74` | `[CU-02-T02]` Definir PublicarEventoPort e implementar caso de uso PublicarEvento | `@MaritaCostilla` | 0.50 | `CU-02-T01` | Por hacer |
| `#75` | `[CU-02-T03]` Soportar persistencia transaccional de publicación en RepositorioEventosPostgres | `@MaritaCostilla` | 0.50 | `CU-02-T02` | Por hacer |
| `#76` | `[CU-02-T04]` Exponer endpoint de publicación en AdaptadorWebOrganizador, composición y datos demo | `@MaritaCostilla` | 0.50 | `CU-02-T03` | Por hacer |
| `#77` | `[CU-02-T05]` Integrar acción de publicar evento y bloqueo visual en Módulo Web Organizador | `@MaritaCostilla` | 0.50 | `CU-02-T04` | Por hacer |
| `#78` | `[CU-02-T06]` Ejecutar validación funcional y arquitectónica de CU-02 | `@MaritaCostilla` | 0.50 | `CU-02-T05` | Por hacer |
| **Subtotal** | **6 tareas** | `@MaritaCostilla` | **3.00 h** | — | — |

### CU-03 — Consultar cartelera pública y disponibilidad (`#20` · 7 sub-issues · `4.00 h`)

| Sub-issue | ID y título | Responsable | Est. (h) | Dependencia | Estado |
|---|---|---|---:|---|---|
| `#79` | `[CU-03-T01]` Implementar reglas de cartelera y cálculo de cupo disponible en el dominio | `@JuaanJoH` | 0.50 | Base de dominio de `CU-01-T01` | Por hacer |
| `#80` | `[CU-03-T02]` Definir puertos de cartelera/reloj e implementar caso de uso ConsultarCartelera | `@JuaanJoH` | 0.50 | `CU-03-T01` | Por hacer |
| `#81` | `[CU-03-T03]` Crear migración de reservas/pagos/boletas e implementar repositorios PostgreSQL de lectura | `@JuaanJoH` | 0.75 | `CU-03-T02` | Por hacer |
| `#82` | `[CU-03-T04]` Implementar adaptadores de tiempo (RelojSistema, RelojControlable) y AdaptadorDemoReloj | `@JuaanJoH` | 0.50 | `CU-03-T02` | Por hacer |
| `#83` | `[CU-03-T05]` Implementar AdaptadorWebComprador, composición en bootstrap.py y datos demo de cartelera | `@JuaanJoH` | 0.50 | `CU-03-T03` y `CU-03-T04` | Por hacer |
| `#84` | `[CU-03-T06]` Implementar Módulo Web Comprador (cartelera, filtros, detalle y panel reloj demo) | `@JuaanJoH` | 0.75 | `CU-03-T05` | Por hacer |
| `#85` | `[CU-03-T07]` Ejecutar validación funcional y arquitectónica de CU-03 | `@JuaanJoH` | 0.50 | `CU-03-T06` | Por hacer |
| **Subtotal** | **7 tareas** | `@JuaanJoH` | **4.00 h** | — | — |

### CU-04 — Crear reserva temporal de boletas (`#21` · Primario · 6 sub-issues · `6.00 h`)

| Sub-issue | ID y título | Responsable | Est. (h) | Dependencia | Estado |
|---|---|---|---:|---|---|
| `#47` | `[CU-04-T01]` Implementar entidades e invariantes de comprador y reserva temporal en el dominio | `@JuaanJoH` | 1.00 | Base de dominio de `CU-01-T01` y `CU-03-T01` | Por hacer |
| `#48` | `[CU-04-T02]` Definir puertos de reserva/transacciones e implementar caso de uso CrearReserva | `@JuaanJoH` | 1.00 | `CU-04-T01` y puertos base de `CU-03-T02` | Por hacer |
| `#51` | `[CU-04-T03]` Crear migración de restricciones e implementar GestorTransaccionesPostgres y repositorios transaccionales | `@JuaanJoH` | 1.50 | `CU-04-T02` y base de `CU-03-T03` | Por hacer |
| `#52` | `[CU-04-T04]` Exponer creación de reservas en AdaptadorWebComprador, ensamblar bootstrap.py y ampliar datos demo | `@JuaanJoH` | 0.75 | `CU-04-T03` y `CU-03-T05` | Por hacer |
| `#53` | `[CU-04-T05]` Implementar flujo de reserva sin contraseña en el Módulo Web Comprador | `@JuaanJoH` | 1.00 | `CU-04-T04` y `CU-03-T06` | Por hacer |
| `#54` | `[CU-04-T06]` Ejecutar validación funcional, de concurrencia (EAC-01) y temporal (EAC-03) de CU-04 | `@JuaanJoH` | 0.75 | `CU-04-T05` | Por hacer |
| **Subtotal** | **6 tareas** | `@JuaanJoH` | **6.00 h** | — | — |

### CU-05 — Consultar SIA y aplicar descuento institucional (`#22` · 5 sub-issues · `3.00 h`)

| Sub-issue | ID y título | Responsable | Est. (h) | Dependencia | Estado |
|---|---|---|---:|---|---|
| `#55` | `[CU-05-T01]` Implementar objeto de valor EstadoVinculacionSIA y redondeo bancario del descuento en el dominio | `@MaritaCostilla` | 0.50 | `CU-04-T01` | Por hacer |
| `#56` | `[CU-05-T02]` Definir ServicioSIA y ConsultarDescuentoSIAPort, implementar ConsultarDescuentoSIA e integrarlo en CrearReserva | `@MaritaCostilla` | 1.00 | `CU-05-T01` y `CU-04-T02` | Por hacer |
| `#57` | `[CU-05-T03]` Implementar SIASimulado, consultas SQL de ocupación SIA, composición y datos demo SIA | `@MaritaCostilla` | 0.50 | `CU-05-T02`, `CU-04-T03` y `CU-04-T04` | Por hacer |
| `#58` | `[CU-05-T04]` Exponer detalle de descuento y advertencia SIA en AdaptadorWebComprador y Módulo Web Comprador | `@MaritaCostilla` | 0.50 | `CU-05-T03`, `CU-04-T04` y `CU-04-T05` | Por hacer |
| `#59` | `[CU-05-T05]` Ejecutar validación funcional, de concurrencia (EAC-01) y arquitectónica de CU-05 | `@MaritaCostilla` | 0.50 | `CU-05-T04` | Por hacer |
| **Subtotal** | **5 tareas** | `@MaritaCostilla` | **3.00 h** | — | — |

### CU-06 — Procesar y reintentar pago de reserva (`#41` · Primario · 7 sub-issues · `7.00 h`)

| Sub-issue | ID y título | Responsable | Est. (h) | Dependencia | Estado |
|---|---|---|---:|---|---|
| `#61` | `[CU-06-T01]` Implementar máquina de estados de Pago, confirmación en Reserva y excepciones de pago en el dominio | `@Kippie01PW` | 1.00 | Base de dominio de `CU-01-T01`, `CU-03-T01` y `CU-04-T01` | Por hacer |
| `#62` | `[CU-06-T02]` Definir puertos puros de pago/pasarela/emisión e implementar caso de uso ProcesarPago con emisión post-commit | `@Kippie01PW` | 1.50 | `CU-06-T01`, `CU-03-T02` y `CU-04-T02` | Por hacer |
| `#63` | `[CU-06-T03]` Crear migración de índices de pagos e implementar RepositorioPagosPostgres y actualización transaccional de reservas | `@Kippie01PW` | 1.00 | `CU-06-T02`, `CU-03-T03` y `CU-04-T03` | Por hacer |
| `#64` | `[CU-06-T04]` Implementar dos adaptadores intercambiables de PasarelaPago (PasarelaSimuladaA y PasarelaSimuladaB) | `@Kippie01PW` | 1.00 | `CU-06-T02` | Por hacer |
| `#65` | `[CU-06-T05]` Exponer endpoints de pago en AdaptadorWebComprador, ensamblar bootstrap.py y ampliar datos demo | `@Kippie01PW` | 0.75 | `CU-06-T03`, `CU-06-T04` y `CU-04-T04` | Por hacer |
| `#66` | `[CU-06-T06]` Implementar flujo de pago, confirmación gratuita, reintento y consulta de estado en el Módulo Web Comprador | `@Kippie01PW` | 1.00 | `CU-06-T05` y `CU-04-T05` | Por hacer |
| `#67` | `[CU-06-T07]` Ejecutar validación funcional, de concurrencia (EAC-04), modificabilidad (EAC-02) y temporal (EAC-03) de CU-06 | `@Kippie01PW` | 0.75 | `CU-06-T06` | Por hacer |
| **Subtotal** | **7 tareas** | `@Kippie01PW` | **7.00 h** | — | — |

### Resumen consolidado

| Caso de uso | Sub-issues | Total (h) |
|---|---:|---:|
| `CU-01` (`#18`) | 9 | 7.00 h |
| `CU-02` (`#19`) | 6 | 3.00 h |
| `CU-03` (`#20`) | 7 | 4.00 h |
| `CU-04` (`#21`, Primario) | 6 | 6.00 h |
| `CU-05` (`#22`) | 5 | 3.00 h |
| `CU-06` (`#41`, Primario) | 7 | 7.00 h |
| **Total Iteración 1** | **40** | **30.00 h** |

---

## 7. Definición de Terminado (Definition of Done — DoD)

Un *sub-issue* o caso de uso de la Iteración 1 se considera **Terminado (`Hecho`)** únicamente cuando cumple todos los criterios establecidos en [`AGENTS.md`](../../../AGENTS.md), [`prompts/4-implementar.md`](../../../prompts/4-implementar.md) y [`prompts/5-validar.md`](../../../prompts/5-validar.md):

1. **Regla de dependencia hexagonal intacta:** `backend/src/core/` usa exclusivamente Python 3.12+ stdlib, sin importar adaptadores, FastAPI, Pydantic ni `psycopg`; verificado automáticamente mediante `import-linter` (`lint-imports`) con 0 contratos rotos.
2. **Calidad estática y compilación limpias:** ejecución sin errores ni advertencias bloqueantes de `ruff` (incluyendo prohibición de `datetime.now`/`datetime.utcnow`/`time.time` en `core/`), `mypy` en backend y `vue-tsc` + `npm run build` en frontend.
3. **Disciplina SDD y Clean Code / SOLID:**
   - Implementación estricta de **una tarea (`sub-issue`) por sesión**, tocando solo los archivos declarados en `specs/*/tasks.md`.
   - Casilla marcada (`[X]`) en el `tasks.md` correspondiente y sincronización de `spec.md` en el mismo *commit* si algún comportamiento acordado cambia.
   - Vocabulario de dominio alineado (`Evento`, `Localidad`, `Comprador`, `Reserva`, `Pago`, `Reloj`, `PasarelaPago`, `ServicioSIA`) y respeto a principios Clean Code y SOLID.
4. **Revisión humana obligatoria por Pull Request:** todo cambio entra a `main` mediante PR revisado por un integrante distinto del autor y verificado por el **Gerente de calidad y proceso** (`@Kippie01PW`) respecto a regla de dependencia y checklist de calidad, usando Conventional Commits y `Closes #<numero-del-issue>` en la descripción del PR.
5. **Validación funcional y arquitectónica escenario por escenario (`validacion.md`):** sin suite de pruebas automatizadas (`AGENTS.md`), cada caso de uso valida el 100% de los escenarios de su `spec.md` en `specs/*/validacion.md` usando la interfaz web/OpenAPI, `scripts/datos_demo.py`, `RELOJ_MODO=controlable` (`EAC-03`), pruebas de concurrencia (`EAC-01`, `EAC-04`) e intercambio de pasarela sin tocar `core/` (`EAC-02`).
6. **Entorno reproducible y documentación al día:** `scripts/datos_demo.py` idempotente actualizado para el caso de uso y `README.md` ejecutable desde cero, además del registro de uso de IA en `docs/USO_IA.md` y la actualización de estado en GitHub Projects `#4`.

---

## 8. ADRs que aplican en la Iteración 1

Todos los ADRs definidos en Semana 0 aplican directamente en esta iteración. Para resolver su consolidación sin ambigüedades, `@victormanuelvalencia` (*Gerente de desarrollo*) actualiza **`ADR-002` a `ADR-007`** a estado `Aceptado` al inicio de la Iteración 1 y consolida **`ADR-001`** a estado `Aceptado` tras la clase de arquitectura hexagonal, reflejando ambos cambios en [`docs/arquitectura.md`](../../arquitectura.md):

| ADR | Título | Aplicación directa en Iteración 1 |
|---|---|---|
| [`ADR-001`](../../adr/ADR-001-estilo-arquitectonico.md) | Adopción de Arquitectura Hexagonal (Puertos y Adaptadores) | Estructura `core/` (`domain/`, `ports/`, `application/`), `adapters/` (`in_/`, `out/`) y `config/bootstrap.py` verificada con `import-linter` (`CU-01`–`CU-06`). |
| [`ADR-002`](../../adr/ADR-002-persistencia-relacional-y-bloqueos.md) | Base de datos PostgreSQL y bloqueo pesimista para cero sobreventa | Esquemas SQL (`001`–`004`), `psycopg` v3, `GestorTransaccionesPostgres`, `pg_advisory_xact_lock` + `SELECT ... FOR UPDATE` (`CU-01`, `CU-03`, `CU-04`, `CU-06`). |
| [`ADR-003`](../../adr/ADR-003-puerto-reloj.md) | Modelado del tiempo mediante el puerto `Reloj` | Puerto `Reloj` en UTC, `RelojSistema`, `RelojControlable` (`RELOJ_MODO`) y `AdaptadorDemoReloj`, conversión `America/Bogota` en adaptadores (`CU-01`, `CU-03`, `CU-04`, `CU-06`). |
| [`ADR-004`](../../adr/ADR-004-inyeccion-proveedores-externos.md) | Inyección por configuración de `PasarelaPago`, `ServicioMensajeria` y `ServicioSIA` | *Composition Root* en `bootstrap.py` dirigido por `.env`, `SIASimulado` (`CU-05`) y `PasarelaSimuladaA`/`PasarelaSimuladaB` (`CU-06`) con 0 cambios en el núcleo. |
| [`ADR-005`](../../adr/ADR-005-maquina-estados-pago-y-compensacion.md) | Máquina de estados de `Pago`, idempotencia y compensación | Ciclo `pendiente`/`rechazado`/`aprobado`/`reembolsado`, bloqueo de reintentos con pago `pendiente`, índices únicos parciales y emisión post-*commit* (`CU-06`). |
| [`ADR-006`](../../adr/ADR-006-boletas-qr-y-flujo-sin-cuentas.md) | Generación segura de boletas QR y flujo sin cuentas de usuario | Acceso sin contraseña (`documento`, `correo`, `celular`) desde cartelera hasta pago (`CU-03`–`CU-06`) y contrato `EmitirYEntregarBoletasPort` hacia `CU-08`. |
| [`ADR-007`](../../adr/ADR-007-stack-tecnologico.md) | Selección del stack tecnológico de Backend (FastAPI) y Frontend web (Vue 3) | Python 3.12+, FastAPI + Uvicorn + Pydantic, Vue 3 + TypeScript + Vite + `vue-router` + `Pinia`, Docker Compose y verificación estática (`CU-01`–`CU-06`). |

### Hitos arquitectónicos y de entrega de la Iteración 1

- **Vistas pendientes (`docs/vistas/`):** elaboración de `contexto.puml`, `02-procesos.puml`, `04-fisica.puml` y diagramas de secuencia en `vistas/secuencias/` para los casos de uso primarios de esta iteración (`CU-04` y `CU-06`), bajo custodia de `@victormanuelvalencia` (*Gerente de desarrollo*), gestionados dentro de la carga de rol/gestión sin duplicar las `30.00 h` efectivas de los 40 *sub-issues*.
- **Etiqueta de cierre `v0.1`:** creación y verificación del tag `v0.1` en Git al cierre de la iteración (4 de diciembre) a cargo de `@victormanuelvalencia` (*Gerente de soporte*, según [`roles.md`](../../equipo/roles.md)), junto con las actas de revisión y retrospectiva.

---

## 9. Riesgos de la iteración y plan de mitigación

Tomando como base la sección 9 de [`docs/arquitectura.md`](../../arquitectura.md#9-riesgos-y-deuda-técnica), se priorizan los riesgos específicos de la Iteración 1:

| ID | Riesgo en Iteración 1 | Prob. / Impacto | Plan de mitigación |
|---|---|---|---|
| **RI-01** | Violación accidental de la regla de dependencia hexagonal al construir `core/` o revisar código asistido por IA | Medio / Alto | Ejecutar `lint-imports` y `ruff` en cada tarea, revisar contratos contra `03-desarrollo.puml` y validar todo PR con el Gerente de calidad (`@Kippie01PW`). |
| **RI-02** | Condiciones de carrera o bloqueos cruzados (*deadlocks*) al implementar `CU-04` y `CU-06` bajo concurrencia | Medio / Alto | Aplicar estrictamente el orden determinista `pg_advisory_xact_lock` → `SELECT ... FOR UPDATE` (`ADR-002`) y ejecutar scripts de concurrencia en `CU-04-T06`, `CU-05-T05` y `CU-06-T07`. |
| **RI-04** | Cuello de botella en ruta crítica (`CU-01-T01` → `CU-01-T06`), desviación en la ventana de 6 días hábiles (`30 h` en los 4 integrantes) o concentración de carga en `@JuaanJoH` (`10.00 h` efectivas, 33.3% del total, sumado al rol de Líder de equipo) | Alto / Alto | Priorizar el cierre temprano de `CU-01-T01`..`T03` para desbloquear `CU-02`/`CU-03`, monitorear diariamente la carga de `@JuaanJoH` y, si se detecta riesgo de retraso con ≥ 24 h de anticipación, repartir algunos de sus *sub-issues* entre otros miembros del equipo además de activar horas de la reserva de `6.00 h`. |
| **RI-05** | Posible ajuste estructural al consolidar `ADR-001` de `Propuesto` a `Aceptado` tras la clase de arquitectura hexagonal | Bajo / Medio | Mantener el núcleo (`core/`) estrictamente aislado detrás de puertos desde `CU-01-T01` para acotar cualquier ajuste exclusivamente a los adaptadores externos y el empaquetado. |
| **RI-03 / DT-04** | Desfase entre `specs/*/spec.md`, ADRs en `Propuesto`, vistas pendientes y código durante la implementación | Medio / Medio | Actualizar `spec.md` en el mismo *commit* ante ajustes de comportamiento, completar las vistas pendientes (`contexto`, `02-procesos`, `04-fisica`, `secuencias/`) y consolidar `ADR-002`–`ADR-007` al inicio y `ADR-001` tras la clase de arquitectura hexagonal. |
| **DT-03** | Dependencia temporal de `CU-06` respecto a `EmitirYEntregarBoletasPort` (`CU-08`, planificado para Iteración 2) | Bajo / Medio | Inyectar un adaptador puente temporal desde `bootstrap.py` fuera de la transacción de `ProcesarPago`, dejando `core/` limpio para conectar la implementación real de `CU-08` en Iteración 2. |

> **Nota sobre deuda técnica aceptada:** La deuda técnica restante (`DT-01`: adaptadores externos simulados, `DT-02`: validación funcional manual escenario por escenario sin suite automatizada, y `DT-05`: ausencia de cuentas persistentes/recarga en caliente) permanece aceptada explícitamente y trazada en [`docs/arquitectura.md`](../../arquitectura.md#9-riesgos-y-deuda-técnica).

---

## 10. Seguimiento diario (Daily) y control de proceso

Según [`docs/equipo/normas.md`](../../equipo/normas.md):

- **Reunión diaria (*Daily*):** lunes a sábado de **8:00 p. m. a 9:00 p. m.** por **Google Meet** (duración de 15 a 20 minutos) para revisar avance frente al tablero `#4`, verificar PRs pendientes de revisión y detectar bloqueos tempranos.
- **Canal operativo:** grupo de WhatsApp del equipo para avisos de PR listos y dudas técnicas (respuesta máxima de **4 horas** dentro de la jornada 8:00 a. m. – 8:00 p. m.).
- **Reglas de aviso:** ausencias o cambios de jornada con al menos **2 horas** de anticipación (indicando reposición); riesgo de retraso en *sub-issues* o bloqueos con al menos **24 horas** de anticipación para activar apoyo o horas de reserva.
- **Cierre interno:** todos los *sub-issues* y PRs de `CU-01` a `CU-06` deberán quedar integrados entre el **2 y el 3 de diciembre de 2026**, dejando margen para validación integral y ceremonia de revisión/retrospectiva el **4 de diciembre de 2026**.

---

## 11. Compromiso y firmas del equipo

Al aprobar esta acta, los integrantes confirman su acuerdo con el alcance comprometido (`CU-01` a `CU-06`, `40` *sub-issues*, `30.00 h` efectivas + `6.00 h` de reserva), la Definición de Terminado y las normas de seguimiento de la Iteración 1:

| Integrante | Usuario GitHub | Rol TSPi (Iteración 1) | Compromiso en Iteración 1 | Firma / Aceptación | Fecha |
|---|---|---|---|---|---|
| **Andrei Carro Flores** | `@Kippie01PW` | Gerente de calidad y proceso | `CU-06` (`7.00 h`) y control de calidad/PRs | _Pendiente de revisión y firma en PR_ | 30/11/2026 |
| **Juan José Hernández Velásquez** | `@JuaanJoH` | Líder de equipo | `CU-03` + `CU-04` (`10.00 h`), moderación y coordinación | _Pendiente de revisión y firma en PR_ | 30/11/2026 |
| **Marita Costilla** | `@MaritaCostilla` | Gerente de planeación | `CU-02` + `CU-05` (`6.00 h`), gestión de tablero `#4` y cierre de `#9` | _Pendiente de revisión y firma en PR_ | 30/11/2026 |
| **Víctor Manuel Valencia Álvarez** | `@victormanuelvalencia` | Gerente de desarrollo y Gerente de soporte | `CU-01` (`7.00 h`), custodia arquitectónica y soporte | _Pendiente de revisión y firma en PR_ | 30/11/2026 |
