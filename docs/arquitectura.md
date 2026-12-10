# Documento de arquitectura: Sistema de boletería para eventos culturales universitarios (Taquilla Eventos UCaldas)

> Versión 1.0 (Cierre Iteración 2 — 09/12/2026) | Estado: **Consolidado para etiqueta `v1.0`** (Visión, drivers, 7 ADRs en estado `Aceptado`, contexto C4-1, vistas 4+1 completas [`01-logica` a `04-fisica`], los 6 escenarios `+1` en [`diagramas/secuencias/`](diagramas/secuencias/) y los 10 casos de uso `CU-01` a `CU-10` implementados de principio a fin en `src/backend/` y `src/frontend/`).

Este documento es el mapa del proyecto. Enlaza a los demás archivos y no los copia: un dato escrito en dos lugares termina diciendo dos cosas distintas. Su estructura es una adaptación de arc42.

---

## 1. Introducción y objetivos

El sistema digitaliza la gestión de boletería y el recaudo en línea para los eventos culturales de la Universidad de Caldas (conciertos, obras de teatro y conferencias), atendiendo a estudiantes, egresados y público general. Reemplaza la taquilla presencial basada en efectivo y listas impresas que provoca filas largas, fricción al validar descuentos institucionales y sobreventa por errores de control de aforo. Los cinco objetivos de negocio (`OB-01` a `OB-05`) buscan eliminar al 100% la sobreventa, completar la compra y entrega digital con código QR en menos de 2 minutos, permitir el cambio de pasarela de pago o servicio de mensajería en menos de 1 día hábil sin modificar la lógica de negocio, automatizar el 100% de las reglas críticas (descuentos SIA, expiración de 10 minutos, confirmaciones tardías, cierre al iniciar el evento y reembolsos por cancelación) y centralizar la gestión de cartelera y venta en una plataforma web dual conectada al mismo núcleo.

Detalle: [Visión](vision.md)

Funcionalidades: [Catálogo de casos de uso](drivers.md#1-lista-de-casos-de-uso) (`CU-01` a `CU-10`):
- **Gestión de Eventos (Organizador):** [CU-01](../specs/001-registrar-evento/spec.md), [CU-02](../specs/002-publicar-evento/spec.md), [CU-10](../specs/010-cancelar-evento/spec.md).
- **Cartelera, Reservas y Descuento SIA (Comprador):** [CU-03](../specs/003-consultar-cartelera/spec.md), [CU-04](../specs/004-crear-reserva/spec.md), [CU-05](../specs/005-aplicar-descuento-sia/spec.md).
- **Pagos, Confirmación Tardía y Emisión QR:** [CU-06](../specs/006-procesar-pago/spec.md), [CU-07](../specs/007-confirmacion-tardia/spec.md), [CU-08](../specs/008-emitir-boletas-qr/spec.md).
- **Vigencia Temporal y Cierre de Ventas:** [CU-09](../specs/009-liberar-reservas-cerrar-ventas/spec.md).

*(Nota de estado SDD: `CU-01` a `CU-10` cuentan con los cuatro artefactos SDD —`spec.md`, `plan.md`, `tasks.md` y `validacion.md`— completos e implementación integrada en `src/backend/` y `src/frontend/` para la entrega `v1.0`.)*

---

## 2. Restricciones

Nueve restricciones arquitectónicas fundamentales (siete técnicas y dos de negocio y proceso):
- **Técnicas:** Elección y justificación entre arquitectura hexagonal y Clean Architecture con núcleo completamente aislado sin dependencias externas ([RT-01](drivers.md#3-tabla-de-restricciones)), intercambio de pasarela de pago y servicio de mensajería solo mediante adaptadores y configuración externa con 0 cambios al núcleo en Git ([RT-02](drivers.md#3-tabla-de-restricciones)), persistencia obligatoria en base de datos relacional justificada en ADR ([RT-03](drivers.md#3-tabla-de-restricciones)), justificación formal del stack de backend, frontend y BD frente a los drivers ([RT-04](drivers.md#3-tabla-de-restricciones)), modelado del tiempo como puerto `Reloj` con reloj del sistema y reloj controlable ([RT-05](drivers.md#3-tabla-de-restricciones)), entrega web funcional de principio a fin para administración y usuario sobre el mismo núcleo ([RT-06](drivers.md#3-tabla-de-restricciones)), y aplicación de Clean Code, SOLID, datos de demostración, `README.md` ejecutable desde cero y coherencia documental ([RT-07](drivers.md#3-tabla-de-restricciones)).
- **Negocio y proceso:** Cumplimiento estricto en el núcleo de todas las reglas de boletería (borrador/publicado/cancelado, localidades inmutables tras publicar, cero sobreventa, comprador sin contraseña, precios en COP, 1 a 4 boletas por reserva y tope de 4 por documento/evento, vigencia de 10 minutos aun con pago pendiente, cierre a la hora de inicio, descuentos SIA 50%/30% en 1 boleta por evento, máquina de estados de pago, confirmación tardía, boletas con código aleatorio no consecutivo y `CodigoQR`, y cancelación con reembolso y notificación) ([RN-01](drivers.md#3-tabla-de-restricciones)), y ejecución en Semana 0 más dos iteraciones de una semana con equipo de 4 integrantes bajo roles TSPi (doble asignación de Gerente de soporte), flujo SDD, *sub-issues* ≤ 4 h y registro de uso de IA en [USO_IA.md](USO_IA.md) ([RN-02](drivers.md#3-tabla-de-restricciones)).

Detalle: [Restricciones](drivers.md#3-tabla-de-restricciones), [Normas del equipo](equipo/normas.md) y [Roles TSPi](equipo/roles.md)

---

## 3. Contexto del sistema

El sistema interactúa con dos actores humanos de negocio (**Organizador** de eventos culturales y **Comprador** —estudiante, egresado o público general sin cuenta ni contraseña—, además del actor condicional **Evaluador (Modo Demo)** cuando `RELOJ_MODO=controlable` para operar el control temporal) y con sistemas externos desacoplados mediante puertos de salida: **Pasarela de pago** (al menos dos implementaciones intercambiables por configuración), **Servicio de mensajería** (consola o archivo por configuración), **SIA** (*Sistema de Información Académica*, adaptador simulado con vinculaciones de estudiantes y egresados) y **Puerto de tiempo (`Reloj`)** (hora del sistema o reloj controlable en demostración), apoyados sobre persistencia propia en **PostgreSQL**.

Detalle: [Contexto del sistema](contexto.md) ([diagrama](diagramas/contexto.puml)); frontera externa, actores, contenedores y simuladores documentados en [Visión](vision.md), [Procesos](vistas/02-procesos.md), [Desarrollo](vistas/03-desarrollo.md), [Física](vistas/04-fisica.md) y [Recorrido por vistas](drivers.md#7-recorrido-de-validación-por-las-vistas).

---

## 4. Estrategia de solución

| Driver | Enfoque | ADR |
|--------|---------|-----|
| `RT-01`, `RT-02`, `RT-05`, `RT-06`, `RN-02`, `PA-01`, `PA-05`, `EAC-02`, `RI-01`, `RI-04`, `RI-05` | Arquitectura Hexagonal (Puertos y Adaptadores) con núcleo puro (`domain/`, `ports/`, `application/`) aislado de frameworks, BD y proveedores externos | [ADR-001](adr/ADR-001-estilo-arquitectonico.md) |
| `OB-01`, `RT-03`, `RT-04`, `RN-01`, `PA-02`, `EAC-01`, `SUP-04`, `CU-04`, `CU-07`, `RI-02` | Persistencia en PostgreSQL con transacciones ACID (`READ COMMITTED`), orden determinista de bloqueos (`pg_advisory_xact_lock` + `SELECT ... FOR UPDATE`), `CHECK` e índices únicos parciales | [ADR-002](adr/ADR-002-persistencia-relacional-y-bloqueos.md) |
| `OB-04`, `RT-05`, `RN-01`, `PA-03`, `EAC-03`, `SUP-05`, `CU-04`, `CU-06`, `CU-07`, `CU-09` | Abstracción del tiempo tras el puerto `Reloj` (`ahora() -> datetime` UTC) con adaptadores `RelojSistema` y `RelojControlable` seleccionados vía `RELOJ_MODO` | [ADR-003](adr/ADR-003-puerto-reloj.md) |
| `OB-03`, `RT-02`, `RT-07`, `PA-05`, `EAC-02`, `SUP-01`, `SUP-02`, `CU-05`, `CU-06`, `CU-07`, `CU-08`, `CU-10` | *Composition Root* (`bootstrap.py`) dirigido por variables de entorno para inyectar `PasarelaPago`, `ServicioMensajeria` y `ServicioSIA` con 0 cambios en el núcleo | [ADR-004](adr/ADR-004-inyeccion-proveedores-externos.md) |
| `OB-01`, `OB-04`, `RN-01`, `PA-04`, `EAC-01`, `EAC-04`, `SUP-02`, `SUP-04`, `CU-06`, `CU-07`, `CU-10` | Máquina de estados explícita en `Pago` (`pendiente`, `rechazado`, `aprobado`, `reembolsado`), idempotencia por `(proveedor_pasarela, referencia_externa)` y reembolso automático | [ADR-005](adr/ADR-005-maquina-estados-pago-y-compensacion.md) |
| `OB-02`, `OB-04`, `RN-01`, `PA-06`, `EAC-05`, `EAC-06`, `SUP-04`, `CU-08` | Flujo de compra sin contraseñas, generación de códigos únicos CSPRNG (≥ 128 bits) no consecutivos tras `GeneradorCodigoSeguro` e imagen tras `GeneradorQR` | [ADR-006](adr/ADR-006-boletas-qr-y-flujo-sin-cuentas.md) |
| `OB-02`, `OB-05`, `RT-01`, `RT-04`, `RT-06`, `RT-07`, `RN-02`, `PA-01`, `EAC-02`, `EAC-06`, `RI-01`, `RI-04` | Backend en Python 3.12+ (FastAPI + `psycopg` v3), Frontend dual (Comprador y Organizador) en Vue 3 + TypeScript + Vite (`vue-router`, `Pinia`), verificación estática y Docker Compose | [ADR-007](adr/ADR-007-stack-tecnologico.md) |

---

## 5. Vistas (4+1)

[Contexto](contexto.md) ([`diagramas/contexto.puml`](diagramas/contexto.puml)) | [Lógica](vistas/01-logica.md) ([`diagramas/01-logica.puml`](diagramas/01-logica.puml)) | [Procesos](vistas/02-procesos.md) ([`diagramas/02-procesos.puml`](diagramas/02-procesos.puml)) | [Desarrollo](vistas/03-desarrollo.md) ([`diagramas/03-desarrollo.puml`](diagramas/03-desarrollo.puml)) | [Física](vistas/04-fisica.md) ([`diagramas/04-fisica.puml`](diagramas/04-fisica.puml))

Escenarios (+1) en [`diagramas/secuencias/`](diagramas/secuencias/) (definición y recorrido por vistas en [drivers.md](drivers.md#6-escenarios-1)): [ESC-01 (`CU-04`)](diagramas/secuencias/cu04-crear-reserva.puml) | [ESC-02 (`CU-06`)](diagramas/secuencias/cu06-procesar-pago.puml) | [ESC-03 (`CU-07`)](diagramas/secuencias/cu07-confirmacion-tardia.puml) | [ESC-04 (`CU-08`)](diagramas/secuencias/cu08-emitir-entregar-boletas.puml) | [ESC-05 (`CU-09`)](diagramas/secuencias/cu09-liberar-reservas-cerrar-ventas.puml) | [ESC-06 (`CU-10`)](diagramas/secuencias/cu10-cancelar-evento.puml).

### Matriz de cobertura: drivers y ADR por vista

Ninguna fila vacía: todo driver y todo ADR se ven en al menos una vista (detalle homologado en [drivers.md](drivers.md#8-matriz-de-cobertura-de-drivers-y-adr-por-vista)).

| Driver o ADR | Contexto (marco) | Lógica | Procesos | Desarrollo | Física |
|--------------|:----------------:|:------:|:--------:|:----------:|:------:|
| `CU-01` a `CU-10` (Catálogo; primarios: `CU-04`, `CU-06`, `CU-07`, `CU-08`, `CU-09`, `CU-10`) | ✓ | ✓ | ✓ | ✓ | ✓ |
| `EAC-01`: 0% sobreventa ante concurrencia | | ✓ | ✓ | ✓ | ✓ |
| `EAC-02`: intercambio de pasarela o mensajería en < 1 día con 0 cambios en núcleo | ✓ | | ✓ | ✓ | ✓ |
| `EAC-03`: validación temporal determinista (< 2 min) mediante `RelojControlable` | ✓ | ✓ | ✓ | ✓ | ✓ |
| `EAC-04`: 0% doble cobro y 100% compensación automática por reembolso | ✓ | ✓ | ✓ | ✓ | ✓ |
| `EAC-05`: boletas con códigos únicos CSPRNG no consecutivos e imagen `CodigoQR` | ✓ | ✓ | ✓ | ✓ | ✓ |
| `EAC-06`: flujo completo sin contraseña en < 2 min (< 2 s por operación local) | ✓ | ✓ | ✓ | ✓ | ✓ |
| `RT-01` / `PA-01`: Arquitectura Hexagonal y aislamiento estricto del núcleo | | ✓ | ✓ | ✓ | |
| `RT-02` / `PA-05`: proveedores externos intercambiables por configuración | ✓ | | ✓ | ✓ | ✓ |
| `RT-03` / `PA-02`: persistencia en PostgreSQL con transacciones ACID y bloqueos | | ✓ | ✓ | ✓ | ✓ |
| `RT-04` / `RT-07` / `RN-02`: stack justificado, simuladores, demo y flujo SDD/TSPi | ✓ | | ✓ | ✓ | ✓ |
| `RT-05` / `PA-03`: tiempo modelado tras el puerto `Reloj` (sistema y controlable) | ✓ | ✓ | ✓ | ✓ | ✓ |
| `RT-06`: dos interfaces web (organizador y comprador) conectadas al mismo núcleo | ✓ | | ✓ | ✓ | ✓ |
| `RN-01` / `PA-04` / `PA-06`: reglas de boletería, pagos, SIA, QR y sin contraseñas | ✓ | ✓ | ✓ | ✓ | ✓ |
| `ADR-001`: Adopción de Arquitectura Hexagonal | | ✓ | ✓ | ✓ | |
| `ADR-002`: PostgreSQL y bloqueo pesimista para cero sobreventa | | ✓ | ✓ | ✓ | ✓ |
| `ADR-003`: Puerto `Reloj` (sistema y controlable) | ✓ | ✓ | ✓ | ✓ | ✓ |
| `ADR-004`: Inyección por configuración de proveedores externos | ✓ | | ✓ | ✓ | ✓ |
| `ADR-005`: Máquina de estados de `Pago`, idempotencia y compensación | ✓ | ✓ | ✓ | ✓ | ✓ |
| `ADR-006`: Boletas QR seguras (CSPRNG) y flujo sin cuentas | ✓ | ✓ | ✓ | ✓ | ✓ |
| `ADR-007`: Selección de stack tecnológico (FastAPI + `psycopg` v3 + Vue 3) | | | ✓ | ✓ | ✓ |

---

## 6. Conceptos transversales

| Concepto | Cómo se resuelve | Dónde se ve |
|----------|------------------|-------------|
| **Regla de dependencia e independencia del núcleo** | `src/backend/src/core/` usa exclusivamente Python 3.12+ stdlib; todas las fronteras usan `typing.Protocol` y se verifican con `import-linter` en cada PR | [ADR-001](adr/ADR-001-estilo-arquitectonico.md), [Desarrollo](vistas/03-desarrollo.md) ([`.puml`](diagramas/03-desarrollo.puml)) |
| **Concurrencia, transacciones y cero sobreventa** | Unidad de trabajo `GestorTransacciones` (`READ COMMITTED`) con `pg_advisory_xact_lock` sobre `(evento_id, documento)` seguido de `SELECT ... FOR UPDATE` sobre `localidades` y `reservas`, `CHECK` e índices parciales | [ADR-002](adr/ADR-002-persistencia-relacional-y-bloqueos.md), [Procesos](vistas/02-procesos.md), [Física](vistas/04-fisica.md), [ESC-01](diagramas/secuencias/cu04-crear-reserva.puml), [Plan CU-04](../specs/004-crear-reserva/plan.md) |
| **Tiempo determinista y zonas horarias** | Puerto `Reloj` en UTC (`RelojSistema` / `RelojControlable`), expiración *lazy* (`expira_en > ahora`), prohibición de `datetime.now()`/`datetime.utcnow()`/`time.time()`/`time.monotonic()` en `core/` vía `ruff` (`TID251`) y conversión `America/Bogota` solo en adaptadores | [ADR-003](adr/ADR-003-puerto-reloj.md), [Desarrollo](vistas/03-desarrollo.md), [Física](vistas/04-fisica.md), [ESC-05](diagramas/secuencias/cu09-liberar-reservas-cerrar-ventas.puml) |
| **Proveedores externos intercambiables** | `bootstrap.py` (*Composition Root*) lee `.env` (`PASARELA_PAGO`, `MENSAJERIA_PROVEEDOR`, `SIA_PROVEEDOR`, `RELOJ_MODO`) e inyecta adaptadores agnósticos con 0 cambios en el núcleo | [ADR-004](adr/ADR-004-inyeccion-proveedores-externos.md), [Contexto](contexto.md), [Desarrollo](vistas/03-desarrollo.md), [Física](vistas/04-fisica.md) |
| **Máquina de estados de pago e idempotencia** | Estados `pendiente`, `rechazado`, `aprobado`, `reembolsado` en `Pago`; índices `uq_pago_pendiente_reserva`, `uq_pago_aprobado_reserva` y `(proveedor_pasarela, referencia_externa)`; emisión QR post-*commit* y reembolso por la misma pasarela | [ADR-005](adr/ADR-005-maquina-estados-pago-y-compensacion.md), [Lógica](vistas/01-logica.md), [ESC-02](diagramas/secuencias/cu06-procesar-pago.puml), [ESC-03](diagramas/secuencias/cu07-confirmacion-tardia.puml), [Plan CU-06](../specs/006-procesar-pago/plan.md) |
| **Precisión en COP y beneficio institucional SIA** | Aritmética entera con `decimal.Decimal` y redondeo bancario (`ROUND_HALF_EVEN`) en `EstadoVinculacionSIA` (50%/30% en 1 boleta por evento); reserva del beneficio en BD y respaldo explícito a 0% ante falla técnica del SIA | [ADR-004](adr/ADR-004-inyeccion-proveedores-externos.md), [ADR-007](adr/ADR-007-stack-tecnologico.md), [Lógica](vistas/01-logica.md), [Plan CU-05](../specs/005-aplicar-descuento-sia/plan.md) |
| **Flujo sin contraseñas y seguridad de boletas** | Identificación de `Comprador` solo con `documento`, `correo` y `celular`; código único CSPRNG (≥ 128 bits vía `secrets`) tras `GeneradorCodigoSeguro` e imagen individual tras `GeneradorQR` | [ADR-006](adr/ADR-006-boletas-qr-y-flujo-sin-cuentas.md), [Lógica](vistas/01-logica.md), [ESC-04](diagramas/secuencias/cu08-emitir-entregar-boletas.puml) |
| **Doble módulo web sobre el mismo núcleo** | Vistas independientes en Vue 3 (`Módulo Web Comprador` y `Módulo Web Organizador`) consumiendo endpoints FastAPI (`AdaptadorWebComprador` y `AdaptadorWebOrganizador`) sobre los puertos de entrada | [ADR-001](adr/ADR-001-estilo-arquitectonico.md), [ADR-007](adr/ADR-007-stack-tecnologico.md), [Procesos](vistas/02-procesos.md), [Desarrollo](vistas/03-desarrollo.md) |
| **Entorno reproducible y calidad estática** | PostgreSQL 16 (`postgres:16-alpine`) en Docker Compose, migraciones SQL explícitas (`src/backend/db/migrations/`), carga demo (`src/scripts/datos_demo.py`) y verificación con `import-linter`, `ruff`, `mypy`, `vue-tsc` y `npm run build` | [ADR-002](adr/ADR-002-persistencia-relacional-y-bloqueos.md), [ADR-007](adr/ADR-007-stack-tecnologico.md), [Física](vistas/04-fisica.md) ([`.puml`](diagramas/04-fisica.puml)) |

---

## 7. Decisiones de diseño

| ADR | Decisión | Estado | Drivers |
|-----|----------|--------|---------|
| [ADR-001](adr/ADR-001-estilo-arquitectonico.md) | Adopción de Arquitectura Hexagonal (Puertos y Adaptadores) frente a Clean Architecture | Aceptado | `RT-01`, `RT-02`, `RT-05`, `RT-06`, `RN-02`, `PA-01`, `PA-05`, `EAC-02`, `RI-01`, `RI-04`, `RI-05` |
| [ADR-002](adr/ADR-002-persistencia-relacional-y-bloqueos.md) | Base de datos PostgreSQL (`psycopg` v3) y bloqueo pesimista (`pg_advisory_xact_lock` + `FOR UPDATE`) | Aceptado | `OB-01`, `RT-03`, `RT-04`, `RN-01`, `PA-02`, `EAC-01`, `SUP-04`, `CU-04`, `CU-07`, `RI-02` |
| [ADR-003](adr/ADR-003-puerto-reloj.md) | Modelado del tiempo mediante el puerto `Reloj` (`RelojSistema` y `RelojControlable`) | Aceptado | `OB-04`, `RT-05`, `RN-01`, `PA-03`, `EAC-03`, `SUP-05`, `CU-04`, `CU-06`, `CU-07`, `CU-09` |
| [ADR-004](adr/ADR-004-inyeccion-proveedores-externos.md) | Inyección por configuración en `bootstrap.py` de `PasarelaPago`, `ServicioMensajeria` y `ServicioSIA` | Aceptado | `OB-03`, `RT-02`, `RT-07`, `PA-05`, `EAC-02`, `SUP-01`, `SUP-02`, `CU-05`, `CU-06`, `CU-07`, `CU-08`, `CU-10` |
| [ADR-005](adr/ADR-005-maquina-estados-pago-y-compensacion.md) | Máquina de estados de `Pago`, idempotencia por referencia externa y compensación automática | Aceptado | `OB-01`, `OB-04`, `RN-01`, `PA-04`, `EAC-01`, `EAC-04`, `SUP-02`, `SUP-04`, `CU-06`, `CU-07`, `CU-10` |
| [ADR-006](adr/ADR-006-boletas-qr-y-flujo-sin-cuentas.md) | Generación segura de boletas con código CSPRNG (≥ 128 bits), `CodigoQR` y flujo sin cuentas | Aceptado | `OB-02`, `OB-04`, `RN-01`, `PA-06`, `EAC-05`, `EAC-06`, `SUP-04`, `CU-08` |
| [ADR-007](adr/ADR-007-stack-tecnologico.md) | Selección de stack tecnológico: Backend Python 3.12+ (FastAPI + `psycopg` v3) y Frontend Vue 3 + TypeScript | Aceptado | `OB-02`, `OB-05`, `RT-01`, `RT-04`, `RT-06`, `RT-07`, `RN-02`, `PA-01`, `EAC-02`, `EAC-06`, `RI-01`, `RI-04` |

---

## 8. Requisitos de calidad

| EAC | Atributo | Prioridad | ADR | Se verifica en |
|-----|----------|-----------|-----|----------------|
| **EAC-01** | Fiabilidad (Integridad de cupos y cero sobreventa ante concurrencia) | Alta | ADR-002, ADR-005 | 0% de sobreventa y 100% de rechazos controlados ante solicitudes simultáneas (10 peticiones sobre 2 cupos) ([specs/004](../specs/004-crear-reserva/spec.md), [specs/007](../specs/007-confirmacion-tardia/spec.md)) |
| **EAC-02** | Modificabilidad (Intercambio de pasarela de pago o servicio de mensajería) | Alta | ADR-001, ADR-004, ADR-007 | Sustitución funcional de proveedor en < 1 día hábil editando solo `.env` (para alternar implementaciones provistas) o registrando un nuevo adaptador en `bootstrap.py`, con 0 cambios en `core/` en `git log` ([specs/006](../specs/006-procesar-pago/spec.md), [specs/008](../specs/008-emitir-boletas-qr/spec.md), [specs/010](../specs/010-cancelar-evento/spec.md)) |
| **EAC-03** | Testabilidad (Validación temporal determinista mediante reloj controlable) | Alta | ADR-003 | 100% de escenarios temporales (10 min, confirmación tardía, cierre a hora de inicio) demostrados en < 2 min con `RELOJ_MODO=controlable` ([specs/003](../specs/003-consultar-cartelera/spec.md), [specs/004](../specs/004-crear-reserva/spec.md), [specs/006](../specs/006-procesar-pago/spec.md), [specs/007](../specs/007-confirmacion-tardia/spec.md), [specs/009](../specs/009-liberar-reservas-cerrar-ventas/spec.md)) |
| **EAC-04** | Fiabilidad (Consistencia en pagos, prevención de doble cobro y reembolso automático) | Alta | ADR-002, ADR-005 | 0% de cobros duplicados sobre pagos `pendiente` y 100% de compensaciones automáticas con reembolso y notificación ([specs/006](../specs/006-procesar-pago/spec.md), [specs/007](../specs/007-confirmacion-tardia/spec.md), [specs/010](../specs/010-cancelar-evento/spec.md)) |
| **EAC-05** | Seguridad (Integridad y no predictibilidad de boletas con código QR) | Alta | ADR-006 | 0% de colisiones o códigos consecutivos/predecibles (CSPRNG ≥ 128 bits) y 100% de boletas pagadas con imagen `CodigoQR` individual ([specs/008](../specs/008-emitir-boletas-qr/spec.md)) |
| **EAC-06** | Desempeño y Usabilidad (Compra digital y entrega de QR sin fricción) | Alta | ADR-006, ADR-007 | Recorrido completo sin contraseña (consulta, reserva, SIA, pago, QR) en < 2 min con respuesta local del servidor < 2 s por operación ([specs/003](../specs/003-consultar-cartelera/spec.md), [specs/004](../specs/004-crear-reserva/spec.md), [specs/005](../specs/005-aplicar-descuento-sia/spec.md), [specs/006](../specs/006-procesar-pago/spec.md), [specs/008](../specs/008-emitir-boletas-qr/spec.md)) |

---

## 9. Riesgos y deuda técnica

| ID | Riesgo o deuda | Origen | Impacto | Respuesta |
|----|----------------|--------|---------|-----------|
| **RI-01** | Violación de la regla de dependencia al introducir acoplamientos a frameworks, ORM o proveedores en el núcleo (incluyendo código asistido por IA) | [vision.md](vision.md), `RT-01` | Alto | Validar cada `plan.md` frente a [Desarrollo](vistas/03-desarrollo.md) ([`03-desarrollo.puml`](diagramas/03-desarrollo.puml)), ejecutar `import-linter` y `ruff` y aplicar checklist de revisión en cada Pull Request |
| **RI-02** | Condiciones de carrera en reservas o confirmaciones tardías concurrentes comprometiendo el aforo | [vision.md](vision.md), `EAC-01` | Alto | Transacciones ACID (`READ COMMITTED`) con `pg_advisory_xact_lock` y `SELECT ... FOR UPDATE` en `GestorTransaccionesPostgres` ([ADR-002](adr/ADR-002-persistencia-relacional-y-bloqueos.md)) y scripts de concurrencia |
| **RI-03** | Desalineación entre `docs/`, `specs/` y el código durante el ritmo de dos iteraciones de una semana | [vision.md](vision.md), `RT-07` | Medio | Actualizar `spec.md` en el mismo commit ante cualquier cambio de comportamiento y auditar coherencia documental al cierre de cada iteración |
| **RI-04** | Sobrecarga de alcance en dos iteraciones de 1 semana con 4 integrantes (doble asignación de Gerente de soporte) | [vision.md](vision.md), `RN-02` | Alto | Priorizar según la matriz de [drivers.md](drivers.md#5-matriz-de-priorización), dividir el trabajo en *sub-issues* ≤ 4 h y controlar capacidad en GitHub Projects |
| **RI-05** | Cambio estructural al consolidar los ADRs de estado `Propuesto` (Semana 0) a `Aceptado` (Iteración 1) | [vision.md](vision.md), [ADR-001](adr/ADR-001-estilo-arquitectonico.md) | Medio | Consolidado el 01/12/2026 en estado `Aceptado` sin ruptura estructural; se mantiene el núcleo aislado detrás de puertos con verificación continua vía `import-linter` |
| **DT-01** | Integración mediante adaptadores simulados de `PasarelaPago`, `ServicioMensajeria` y `ServicioSIA` en lugar de servicios productivos reales | [vision.md](vision.md) (`SUP-01`, `SUP-02`) | Medio | Contratos agnósticos en `core/ports/out/` e inyección por `.env` en `bootstrap.py` ([ADR-004](adr/ADR-004-inyeccion-proveedores-externos.md), [Física](vistas/04-fisica.md)) para conectar implementaciones reales con 0 cambios en el núcleo |
| **DT-02** | Ausencia de suite de pruebas automatizadas (validación funcional manual escenario por escenario) | [vision.md](vision.md) (`SUP-05`), [AGENTS.md](../AGENTS.md) | Medio | Verificación estática automática (`import-linter`, `ruff`, `mypy`, `vue-tsc`) y ejecución reproducible en `validacion.md` con `RelojControlable`, `datos_demo.py` y scripts puntuales de concurrencia |
| **DT-03** | Ausencia de cola asíncrona / reintento automático de fondo para fallas post-*commit* de emisión QR o reembolsos externos (el adaptador puente temporal de `CU-06` ya fue reemplazado por `EmitirYEntregarBoletas` en `bootstrap.py`) | [ADR-005](adr/ADR-005-maquina-estados-pago-y-compensacion.md), [Plan CU-07](../specs/007-confirmacion-tardia/plan.md), [Plan CU-10](../specs/010-cancelar-evento/plan.md) | Medio | Se persiste bitácora explícita (`bitacora_compensaciones` vía `RegistroBitacoraCompensacionPostgres`) y advertencia controlada en respuesta sin revertir cobros aprobados ni cancelaciones ([Procesos](vistas/02-procesos.md)) |
| **DT-04** | Ausencia de autenticación formal/OAuth para organizadores (identificación por cabecera `X-Organizador-Id`) y sin reintentos automáticos en mensajería | [ADR-006](adr/ADR-006-boletas-qr-y-flujo-sin-cuentas.md), [vision.md](vision.md) | Bajo | Deuda técnica aceptada para el alcance del MVP `v1.0`; la validación de existencia y propiedad del organizador se garantiza en `RegistrarEvento`, `PublicarEvento` y `CancelarEvento` |
| **DT-05** | Sin cuentas persistentes ni recarga en caliente: recuperación posterior de boletas depende del canal de mensajería y cambiar de pasarela/mensajería requiere reiniciar el backend | [ADR-004](adr/ADR-004-inyeccion-proveedores-externos.md), [ADR-006](adr/ADR-006-boletas-qr-y-flujo-sin-cuentas.md) | Bajo | Trade-off aceptado explícitamente dentro del alcance del MVP (`OB-02`, `EAC-02`, `EAC-06`) |

---

## 10. Glosario

| Término | Definición | Nombre en el código |
|---------|------------|---------------------|
| **Organizador** | Dependencia o responsable cultural autorizado que registra, publica y cancela eventos en la plataforma. | `Organizador` |
| **Evento** | Actividad cultural (concierto, obra o conferencia) con nombre, fecha/hora de inicio en UTC, lugar, estado y localidades. | `Evento` |
| **Estado de Evento** | Estado del ciclo de vida del evento: `borrador`, `publicado` o `cancelado`. | `EstadoEvento` |
| **Localidad** | Sección de un evento con nombre único por evento, aforo positivo (`> 0`) y precio entero en pesos colombianos (`>= 0`). | `Localidad` |
| **Comprador** | Asistente (estudiante, egresado o público general) identificado sin cuenta ni contraseña mediante documento, correo y celular. | `Comprador` |
| **Vinculación SIA** | Objeto de valor (modelado como `VinculacionSIA` en [01-logica](vistas/01-logica.md)) con el estado académico consultado en el SIA (`es_estudiante`, `es_egresado`) para aplicar descuentos del 50%/30% en 1 boleta por evento con redondeo `ROUND_HALF_EVEN`. | `EstadoVinculacionSIA` |
| **Reserva** | Apartado temporal de 1 a 4 boletas de un único evento y localidad con vigencia fija de 10 minutos (`expira_en = creada_en + 10 min`). | `Reserva` |
| **Estado de Reserva** | Estado del ciclo de vida de la reserva: `vigente`, `confirmada`, `vencida` o `anulada`. | `EstadoReserva` |
| **Pago** | Intento de cobro electrónico asociado a una reserva, proveedor de pasarela y referencia externa única. | `Pago` |
| **Estado de Pago** | Estado en la máquina de estados del pago: `pendiente`, `rechazado`, `aprobado` o `reembolsado`. | `EstadoPago` |
| **Boleta** | Comprobante digital individual emitido por cada cupo confirmado (con pago aprobado o `pago_id = NULL` en localidades gratuitas de `0 COP`), con código único CSPRNG (≥ 128 bits) no consecutivo. | `Boleta` |
| **Código QR** | Objeto de valor que encapsula el contenido verificable de la boleta y su imagen renderizada (`PNG`/`SVG` Base64). | `CodigoQR` |
| **Reloj** | Puerto de salida que abstrae el instante actual en UTC (`ahora() -> datetime`), implementado por `RelojSistema` o `RelojControlable`. | `Reloj` |
| **Control de Tiempo Demo** | Protocolo local fuera de `core/` (`adapters/in_/http/`) satisfecho estructuralmente por `RelojControlable` para fijar o avanzar la hora simulada en `/api/demo/reloj` solo cuando `RELOJ_MODO=controlable`. | `ControlTiempoDemo` |
| **Pasarela de Pago** | Puerto de salida agnóstico para iniciar cobros, consultar estados y solicitar reembolsos (`PasarelaSimuladaA` / `PasarelaSimuladaB`). | `PasarelaPago` |
| **Servicio de Mensajería** | Puerto de salida para entregar boletas y notificar reembolsos o cancelaciones (`MensajeriaConsola` / `MensajeriaArchivo`). | `ServicioMensajeria` |
| **Servicio SIA** | Puerto de salida para consultar la vinculación académica de un documento ante el SIA (`SIASimulado`). | `ServicioSIA` |
| **Generador de Código Seguro** | Puerto de salida para emitir códigos de boleta únicos, aleatorios criptográficos (`secrets`, ≥ 128 bits) y no consecutivos (`GeneradorCodigoCSPRNG`). | `GeneradorCodigoSeguro` |
| **Generador de Código QR** | Puerto de salida para renderizar la imagen individual `CodigoQR` (`PNG`/`SVG` Base64) de cada boleta (`GeneradorQRLibreria`). | `GeneradorQR` |
| **Gestor de Transacciones** | Puerto de salida que encapsula transacciones ACID en PostgreSQL (`READ COMMITTED`) y bloqueos lógicos por `(evento_id, documento)`. | `GestorTransacciones` |
| **Registro de Pasarelas de Pago** | Puerto de salida que resuelve el adaptador `PasarelaPago` por identificador de proveedor (`simulada_a` / `simulada_b`) para reembolsos y consultas tardías. | `RegistroPasarelasPago` |
| **Bitácora de Compensaciones** | Puerto de salida y adaptador de persistencia (`005_cu07_bitacora_compensaciones.sql`) que registran fallas de reembolso o notificación post-*commit* sin revertir transacciones financieras. | `RegistroBitacoraCompensacion` / `RegistroBitacoraCompensacionPostgres` |
