# Taquilla Eventos UCaldas

Sistema de boletería en línea para los eventos culturales de la Universidad de Caldas (conciertos, obras de teatro y conferencias).

- **Universidad:** Universidad de Caldas
- **Curso:** Arquitectura de Soluciones de Software
- **Docente:** Johnny Alexander Salazar Cardona
- **Repositorio:** [victormanuelvalencia/taquilla-eventos-ucaldas](https://github.com/victormanuelvalencia/taquilla-eventos-ucaldas)
- **Estado del proyecto:** Semana 0 — Visión, drivers arquitectónicos, normas/roles TSPi, 7 ADRs (`Propuesto`), vistas lógica (`01-logica.puml`) y de desarrollo (`03-desarrollo.puml`), y artefactos SDD (`spec.md`, `plan.md`, `tasks.md`) de `CU-01` a `CU-06` documentados; vistas restantes (`contexto`, `procesos`, `física` y `secuencias/`), `docs/arquitectura.md`, `docs/USO_IA.md` y `CU-07` a `CU-10` pendientes; código fuente (`backend/` y `frontend/`) por implementar a partir de la Iteración 1.

---

## Descripción general

Plataforma web que reemplaza la venta manual en taquilla presencial (en efectivo y con listas impresas) para gestionar eventos culturales y vender boletas por medios electrónicos, garantizando **0% de sobreventa**. El sistema expone **dos módulos web conectados a un mismo núcleo** (Arquitectura Hexagonal, [`ADR-001`](docs/adr/ADR-001-estilo-arquitectonico.md)):

1. **Administración (Organizador):** registro y edición de eventos en estado `borrador` (nombre, fecha, hora de inicio, lugar y localidades con aforo y precio en COP), publicación en cartelera (dejando localidades inmutables) y cancelación de eventos con salida de cartelera, anulación de reservas vigentes, reembolso automático por la misma pasarela y notificación a compradores.
2. **Usuario (Comprador):** consulta de cartelera pública, identificación **sin cuentas ni contraseñas** (`documento`, `correo`, `celular`), reserva temporal de 1 a 4 boletas (1 evento y 1 localidad, con tope acumulado de 4 por documento y evento), aplicación automática de descuento institucional vía SIA (50% estudiante, 30% egresado, 50% si cumple ambas condiciones, limitado a 1 boleta por evento), pago electrónico y emisión/entrega de boletas con código único criptográfico no consecutivo e imagen QR.

La arquitectura está diseñada para que la **pasarela de pago**, el **servicio de mensajería**, el **SIA** y el **reloj** puedan cambiarse o integrarse mediante adaptadores y configuración externa, con **0 modificaciones en el núcleo** (`domain/` y `application/`).

### Reglas críticas de dominio y alcance

- **Vigencia y cierre de ventas:** cada reserva aparta cupo durante **10 minutos** (el plazo corre aunque el pago esté en estado `pendiente`); las reservas y pagos se bloquean desde la hora exacta de inicio del evento.
- **Máquina de estados de pago y compensación ([`ADR-005`](docs/adr/ADR-005-maquina-estados-pago-y-compensacion.md)):** estados `pendiente`, `rechazado` (permite reintentar dentro del plazo), `aprobado` y `reembolsado`. Las reservas de localidades gratuitas (`0 COP`) se confirman directamente sin invocar la pasarela de pago; para pagos electrónicos, un pago `pendiente` bloquea nuevos intentos para evitar cobros duplicados y, si llega una confirmación tardía `aprobado` tras vencer la reserva, se confirma si aún hay cupo, el evento sigue `publicado` sin iniciar y se respeta el tope de 4 boletas (y descuento SIA); de lo contrario, se ejecuta reembolso automático por la misma pasarela y notificación al comprador.
- **Moneda:** todos los precios se manejan exclusivamente en pesos colombianos (COP).
- **Fuera de alcance del MVP ([`docs/vision.md`](docs/vision.md)):** cuentas con contraseña para compradores, diseño visual avanzado, integración en producción con el SIA o pasarelas bancarias reales (se usan adaptadores simulados), app móvil o lector físico de QR en puerta, reventa/transferencia de boletas, reservas multi-localidad o multi-evento y suite de pruebas automatizadas (la validación se realiza escenario por escenario en `validacion.md` con reloj controlable y datos de demostración).

---

## Equipo de trabajo, roles TSPi y acuerdos

Equipo de **4 integrantes** bajo el modelo **TSPi**. Al ser menos de 5 integrantes, un miembro asume la doble asignación de **Gerente de soporte**, con rotación planificada entre la Iteración 1 y la Iteración 2 según [`docs/equipo/roles.md`](docs/equipo/roles.md):

| Integrante | Usuario GitHub | Rol TSPi — Semana 0 e Iteración 1 (hasta 4 dic.) | Rol TSPi — Iteración 2 (5 al 11 dic.) |
| :--- | :--- | :--- | :--- |
| Juan José Hernández Velásquez | `@JuaanJoH` | Líder de equipo | Gerente de desarrollo |
| Víctor Manuel Valencia Álvarez | `@victormanuelvalencia` | Gerente de desarrollo y Gerente de soporte *(doble asignación)* | Gerente de calidad y proceso |
| Marita Costilla | `@MaritaCostilla` | Gerente de planeación | Gerente de planeación y Gerente de soporte *(doble asignación)* |
| Andrei Carro Flores | `@Kippie01PW` | Gerente de calidad y proceso | Líder de equipo |

### Acuerdos operativos ([`docs/equipo/normas.md`](docs/equipo/normas.md))

- **Dedicación estimada:** 36 horas por proyecto (30 h efectivas + 6 h de reserva para imprevistos), ~2 h diarias por integrante (domingos de descanso salvo entrega crítica).
- **Seguimiento (*Daily*):** lunes a sábado, 8:00 p. m. – 9:00 p. m. (15–20 min por Google Meet); ceremonias semanales de planeación, revisión y retrospectiva (45–60 min).
- **Comunicación y entregas internas:** coordinación diaria por WhatsApp (respuesta máxima de 4 h en jornada de 8:00 a. m. a 8:00 p. m.) y cierre interno de *issues* y PRs con 1 a 2 días de anticipación respecto a cada entrega oficial.

---

## Arquitectura, decisiones (ADRs) y drivers

### Decisiones arquitectónicas (`docs/adr/`)

Todas las decisiones iniciales fueron registradas en Semana 0 en estado `Propuesto` y se consolidarán al iniciar la Iteración 1:

| ADR | Decisión principal | Estado | Drivers clave |
| :--- | :--- | :--- | :--- |
| [`ADR-001`](docs/adr/ADR-001-estilo-arquitectonico.md) | **Arquitectura Hexagonal (Puertos y Adaptadores)** con aislamiento estricto del núcleo y regla de dependencia hacia adentro | Propuesto | `RT-01`, `RT-02`, `RT-05`, `RT-06`, `PA-01`, `EAC-02` |
| [`ADR-002`](docs/adr/ADR-002-persistencia-relacional-y-bloqueos.md) | **PostgreSQL** con transacciones ACID (`READ COMMITTED`), `pg_advisory_xact_lock`, `SELECT ... FOR UPDATE`, `CHECK` e índice único parcial | Propuesto | `OB-01`, `RT-03`, `PA-02`, `EAC-01`, `RI-02` |
| [`ADR-003`](docs/adr/ADR-003-puerto-reloj.md) | **Puerto `Reloj`** (`ahora() -> datetime` UTC) con adaptadores `RelojSistema` y `RelojControlable` seleccionados vía `RELOJ_MODO` | Propuesto | `OB-04`, `RT-05`, `PA-03`, `EAC-03`, `SUP-05` |
| [`ADR-004`](docs/adr/ADR-004-inyeccion-proveedores-externos.md) | **Composition Root** (`bootstrap.py`) dirigido por variables de entorno para `PasarelaPago`, `ServicioMensajeria` y `ServicioSIA` | Propuesto | `OB-03`, `RT-02`, `RT-07`, `PA-05`, `EAC-02` |
| [`ADR-005`](docs/adr/ADR-005-maquina-estados-pago-y-compensacion.md) | **Máquina de estados de `Pago`** (`pendiente`, `rechazado`, `aprobado`, `reembolsado`), idempotencia por referencia externa y reembolso automático | Propuesto | `OB-01`, `OB-04`, `PA-04`, `EAC-04` |
| [`ADR-006`](docs/adr/ADR-006-boletas-qr-y-flujo-sin-cuentas.md) | **Códigos CSPRNG (≥ 128 bits)** no consecutivos tras `GeneradorCodigoSeguro`, puerto `GeneradorQR` y entrega sin contraseñas | Propuesto | `OB-02`, `PA-06`, `EAC-05`, `EAC-06` |
| [`ADR-007`](docs/adr/ADR-007-stack-tecnologico.md) | **Backend en Python 3.12+ (FastAPI + `psycopg` v3)** y **Frontend web en Vue 3 + TypeScript (Vite, `vue-router`, `Pinia`)** | Propuesto | `RT-04`, `RT-06`, `RT-07`, `RN-02`, `EAC-06` |

### Casos de uso y atributos de calidad ([`docs/drivers.md`](docs/drivers.md))

- **Casos de uso (10):** `CU-01` Registrar y editar evento en borrador, `CU-02` Publicar evento en cartelera, `CU-03` Consultar cartelera pública y disponibilidad, **`CU-04` Crear reserva temporal de boletas** *(primario)*, `CU-05` Consultar SIA y aplicar descuento institucional, **`CU-06` Procesar y reintentar pago de reserva** *(primario)*, **`CU-07` Procesar confirmación tardía de pago** *(primario)*, **`CU-08` Emitir y entregar boletas con código QR** *(primario)*, **`CU-09` Liberar reservas vencidas y cerrar ventas** *(primario)* y **`CU-10` Cancelar evento cultural** *(primario)*.
- **Escenarios de atributos de calidad (6):** `EAC-01` Fiabilidad (0% sobreventa bajo concurrencia), `EAC-02` Modificabilidad (cambio de pasarela/mensajería con 0 cambios en núcleo), `EAC-03` Testabilidad (validación temporal determinista en < 2 min con `RelojControlable`), `EAC-04` Fiabilidad (0% doble cobro y 100% compensación automática), `EAC-05` Seguridad (códigos QR aleatorios y no consecutivos) y `EAC-06` Desempeño y Usabilidad (flujo completo < 2 min sin contraseña y < 2 s por operación local).

---

## Stack tecnológico

Definido y justificado en [`ADR-002`](docs/adr/ADR-002-persistencia-relacional-y-bloqueos.md), [`ADR-003`](docs/adr/ADR-003-puerto-reloj.md), [`ADR-004`](docs/adr/ADR-004-inyeccion-proveedores-externos.md), [`ADR-006`](docs/adr/ADR-006-boletas-qr-y-flujo-sin-cuentas.md) y [`ADR-007`](docs/adr/ADR-007-stack-tecnologico.md) *(en estado `Propuesto`; los archivos de proyecto se crean en Iteración 1)*:

- **Núcleo (Dominio y Casos de uso):** Python 3.12+ usando exclusivamente librería estándar (`@dataclass`, `typing.Protocol`, `decimal.Decimal`, `datetime`, `uuid`) sin dependencias de infraestructura.
- **Backend (Adaptadores HTTP y composición):** FastAPI + Uvicorn (únicamente en adaptadores de entrada HTTP con DTOs Pydantic), `secrets` (CSPRNG ≥ 128 bits) tras `GeneradorCodigoSeguro` y `qrcode` tras `GeneradorQR`.
- **Frontend:** Vue 3 (Composition API) + TypeScript + Vite, con `vue-router` y `Pinia` (módulos de **Comprador** y **Organizador** consumiendo OpenAPI).
- **Base de datos relacional:** PostgreSQL con driver `psycopg` (v3) y SQL explícito parametrizado (migraciones en `backend/db/migrations/`).
- **Adaptadores de proveedores externos / simulados (intercambiables por entorno):**
  - **Pasarelas de pago (`PASARELA_PAGO`):** `PasarelaSimuladaA` (`simulada_a`, p. ej. *WompiMock*) y `PasarelaSimuladaB` (`simulada_b`, p. ej. *PayUMock*).
  - **Servicio de mensajería (`MENSAJERIA_PROVEEDOR`):** `MensajeriaConsola` (`consola`) y `MensajeriaArchivo` (`archivo`).
  - **Servicio SIA (`SIA_PROVEEDOR`):** `SIASimulado` (`simulado`).
  - **Reloj (`RELOJ_MODO`):** `RelojSistema` (`sistema`) y `RelojControlable` (`controlable`).
- **Verificación estática y contenedores:** `import-linter` (regla de dependencia hexagonal), `ruff`, `mypy` (backend); `vue-tsc` y `npm run build` (frontend); Docker Compose para entorno reproducible local.

---

## Estructura del repositorio

### Estado actual del repositorio (Semana 0)

```text
taquilla-eventos-ucaldas/
├── AGENTS.md                        # Reglas permanentes para sesiones con agente de IA
├── README.md                        # Guía general, arquitectura, instalación y flujo
├── prompts/                         # Plantillas SDD del curso (0-arranque a 5-validar)
├── docs/
│   ├── vision.md                    # Visión, objetivos de negocio, alcance y restricciones
│   ├── drivers.md                   # Casos de uso, EAC, preocupaciones, matriz y trazabilidad
│   ├── arquitectura.md              # Documento de arquitectura (en construcción)
│   ├── USO_IA.md                    # Declaración de uso de IA (por diligenciar)
│   ├── adr/                         # ADR-001 a ADR-007 (estado: Propuesto)
│   ├── vistas/                      # 01-logica.puml y 03-desarrollo.puml (faltan restantes y secuencias/)
│   ├── equipo/
│   │   ├── normas.md                # Acuerdos y normas firmadas del equipo
│   │   └── roles.md                 # Roles TSPi y plan de rotación It. 1 / It. 2
│   └── ceremonias/
│       ├── iteracion-01/            # Actas de planeación, revisión y retrospectiva (It. 1)
│       └── iteracion-02/            # Actas de planeación, revisión y retrospectiva (It. 2)
├── specs/                           # 001 a 006 (spec, plan, tasks); 007 a 010 y validacion.md pendientes
└── src/                             # Directorio base inicial (reemplazado/organizado en It. 1)
```

### Organización objetivo del código fuente (`ADR-001` y `ADR-007`, desde Iteración 1)

```text
backend/
├── db/migrations/                   # Esquema PostgreSQL, restricciones CHECK e índices
└── src/
    ├── core/
    │   ├── domain/                  # Entidades y objetos de valor puros (0 dependencias externas)
    │   ├── ports/
    │   │   ├── in_/                 # Interfaces de casos de uso (CU-01 a CU-10)
    │   │   └── out/                 # Repositorios, GestorTransacciones, PasarelaPago,
    │   │                            # ServicioMensajeria, ServicioSIA, Reloj, QR/Código
    │   └── application/             # Implementación de casos de uso
    ├── adapters/
    │   ├── in_/                     # Adaptadores HTTP FastAPI (Comprador, Organizador,
    │   │                            # Confirmación tardía, Demo reloj)
    │   └── out/                     # persistence/ (psycopg), payments/, messaging/, sia/, clock/, qr/
    └── config/
        └── bootstrap.py             # Composition Root: lee .env e inyecta adaptadores al núcleo
frontend/                            # Vue 3 + TypeScript + Vite (vue-router + Pinia)
```

---

## Documentación de arquitectura y proceso

- [Reglas del proyecto para IA (`AGENTS.md`)](AGENTS.md)
- [Documento de visión](docs/vision.md)
- [Drivers arquitectónicos y catálogo de casos de uso](docs/drivers.md)
- [Registros de decisiones de arquitectura (`docs/adr/`)](docs/adr/)
- [Documento de arquitectura](docs/arquitectura.md) *(por diligenciar)*
- [Vistas arquitectónicas 4+1 (`docs/vistas/`)](docs/vistas/) *(vista lógica [`01-logica.puml`](docs/vistas/01-logica.puml) y de desarrollo [`03-desarrollo.puml`](docs/vistas/03-desarrollo.puml) creadas; faltan contexto, procesos, física y secuencias)*
- [Especificaciones, planes y tareas SDD (`specs/`)](specs/) *(CU-01 a CU-06 listos para Iteración 1; CU-07 a CU-10 pendientes)*
- [Normas del equipo](docs/equipo/normas.md) y [Roles TSPi](docs/equipo/roles.md)
- [Declaración de uso de IA](docs/USO_IA.md) *(por diligenciar)*
- [Plantillas de prompts SDD (`prompts/`)](prompts/)

---

## Instalación y ejecución desde cero

> **Nota de estado (Semana 0):** El código fuente (`backend/`, `frontend/`), `.env.example`, `docker-compose.yml`, las migraciones SQL y el script de datos de demostración aún no están implementados en el repositorio; se construirán durante la **Iteración 1**. A continuación se documentan los requisitos, variables de entorno y pasos definidos en los ADRs para garantizar un arranque reproducible desde cero (`RT-07`).

### 1. Requisitos previos

- **Python 3.12+**
- **Node.js (LTS) y `npm`**
- **PostgreSQL** (instalación local o mediante **Docker** + **Docker Compose**)
- **Git**

### 2. Clonar el repositorio

```bash
git clone https://github.com/victormanuelvalencia/taquilla-eventos-ucaldas.git
cd taquilla-eventos-ucaldas
```

### 3. Configuración de entorno y adaptadores

Una vez disponible `.env.example` en la raíz (desde Iteración 1), copiarlo para configurar el entorno sin modificar código del núcleo:

```bash
cp .env.example .env
```

Variables de entorno definidas en [`ADR-003`](docs/adr/ADR-003-puerto-reloj.md) y [`ADR-004`](docs/adr/ADR-004-inyeccion-proveedores-externos.md) para intercambiar adaptadores desde `backend/src/config/bootstrap.py` con **0 modificaciones en `backend/src/core/`**:

- **Pasarela de pago (`PASARELA_PAGO`):** `simulada_a` (`PasarelaSimuladaA`) | `simulada_b` (`PasarelaSimuladaB`), junto con `PASARELA_ESTADO_DEFECTO` (`aprobado` | `rechazado` | `pendiente`) y `PASARELA_SIMULAR_FALLA` (`false` | `true`) para configurar respuestas simuladas en demostraciones sin tocar el núcleo.
- **Servicio de mensajería (`MENSAJERIA_PROVEEDOR`):** `consola` (`MensajeriaConsola`) | `archivo` (`MensajeriaArchivo`).
- **Servicio SIA (`SIA_PROVEEDOR`):** `simulado` (`SIASimulado`), con bandera opcional `SIA_SIMULAR_FALLA` (`false` | `true`) para validar el respaldo a tarifa público general con advertencia explícita.
- **Reloj (`RELOJ_MODO`):** `sistema` (`RelojSistema`, hora real UTC) | `controlable` (`RelojControlable`, habilita el endpoint `/api/demo/reloj` y el panel de control temporal para validar expiraciones de 10 minutos y cierre de ventas sin esperas reales).
- **Base de datos PostgreSQL:** cadena de conexión / credenciales configuradas en `.env` para el adaptador en `backend/src/adapters/out/persistence/`.

*(Al cambiar `PASARELA_PAGO` o `MENSAJERIA_PROVEEDOR` en `.env`, basta reiniciar el backend para activar el nuevo adaptador.)*

### 4. Base de datos, dependencias y migraciones

*(Comandos finales de arranque por concretar al crear `docker-compose.yml`, `backend/` y `frontend/` en Iteración 1 según [`ADR-002`](docs/adr/ADR-002-persistencia-relacional-y-bloqueos.md) y [`ADR-007`](docs/adr/ADR-007-stack-tecnologico.md)):*

- Levantar PostgreSQL (con Docker Compose) y aplicar las migraciones SQL ubicadas en `backend/db/migrations/`.
- Instalar dependencias de Python en `backend/` (FastAPI, Uvicorn, Pydantic, `psycopg`, `qrcode`, `import-linter`, `ruff`, `mypy`).
- Instalar dependencias de Node en `frontend/` (`npm install`).

### 5. Carga de datos de demostración

Script en Python previsto en `RT-07`, `ADR-004` y `ADR-007` *(por implementar en Iteración 1)* para poblar la base de datos y el adaptador `SIASimulado` con:

- Al menos un organizador.
- Eventos de prueba con localidades, aforos y precios en COP.
- Compradores de prueba.
- Registros en el SIA simulado cubriendo estudiantes (50% de descuento), egresados (30%), ambos roles (50%) y público general (0%).

### 6. Ejecución y verificación

- **Backend:** iniciar el servidor ASGI con Uvicorn sirviendo FastAPI y la documentación OpenAPI automática.
- **Frontend:** iniciar el servidor de desarrollo Vite (Vue 3 + TypeScript) con acceso a los módulos de **Comprador** y **Organizador**.
- **Verificación de calidad y arquitectura (`ADR-007`):**
  - Backend: `lint-imports` (verifica 0 importaciones desde `core/` hacia `adapters/`, `fastapi`, `pydantic` o `psycopg`), `ruff` (incluyendo prohibición de `datetime.now()` / `datetime.utcnow()` / `time.time()` en `core/` según `ADR-003`) y `mypy`.
  - Frontend: `vue-tsc` y `npm run build`.
  - Funcional: ejecución escenario por escenario registrada en `specs/NNN-nombre/validacion.md` usando los datos de demostración y `RELOJ_MODO=controlable` (sin suite de pruebas automatizadas).

---

## Flujo de trabajo del equipo (TSPi + SDD)

- **Planificación e iteraciones:** Semana 0 (arquitectura y setup), **Iteración 1** (hasta el viernes 4 de diciembre) e **Iteración 2** (sábado 5 al viernes 11 de diciembre). Tablero en **GitHub Projects** con *issues* por caso de uso y *sub-issues* de máximo **4 horas**.
- **Desarrollo SDD por caso de uso (`specs/NNN-nombre/`):** siguiendo las plantillas en [`prompts/`](prompts/):
  1. `spec.md` (`prompts/1-especificar.md`): escenarios Gherkin por flujo básico, alternos y EAC.
  2. `plan.md` (`prompts/2-planear.md`): aterrizaje en ADRs, puertos y adaptadores de la vista de desarrollo.
  3. `tasks.md` (`prompts/3-descomponer.md`): tareas ≤ 4 h ordenadas de adentro hacia afuera (dominio → aplicación → infraestructura → composición → validación).
  4. Implementación (`prompts/4-implementar.md`): estrictamente **una tarea por sesión**, respetando Clean Code, SOLID y la regla de dependencia.
  5. Validación (`prompts/5-validar.md`): verificación funcional y arquitectónica escenario por escenario en `validacion.md`.
- **Commits y Pull Requests ([`AGENTS.md`](AGENTS.md)):**
  - Formato obligatorio de commit (**Conventional Commits**): `<tipo>(<ambito>): [<ID-tarea>] <descripción corta en imperativo>` (`feat`, `fix`, `docs`, `refactor`, `chore`, `style`).
  - Todo cambio ingresa mediante **Pull Request** con `Closes #<número-del-issue>` en la descripción y **revisión humana obligatoria** de un integrante distinto al autor verificando explícitamente la regla de dependencia del núcleo.
