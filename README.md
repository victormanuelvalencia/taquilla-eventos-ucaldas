# Taquilla Eventos UCaldas

Sistema de boletería en línea para los eventos culturales de la Universidad de Caldas (conciertos, obras de teatro y conferencias).

- **Universidad:** Universidad de Caldas
- **Curso:** Arquitectura de Soluciones de Software
- **Docente:** Johnny Alexander Salazar Cardona
- **Repositorio:** [victormanuelvalencia/taquilla-eventos-ucaldas](https://github.com/victormanuelvalencia/taquilla-eventos-ucaldas)
- **Estado del proyecto:** Cierre de Iteración 1 (`v0.1`) — Visión, drivers arquitectónicos, normas/roles TSPi, 7 ADRs (`Aceptado`, con trazabilidad a vistas), contexto C4-1 (`docs/contexto.md`), vistas 4+1 completas (`docs/vistas/01-logica.md` a `04-fisica.md`), diagramas PlantUML y los 6 escenarios `+1` (`docs/diagramas/` y `docs/diagramas/secuencias/`), `docs/arquitectura.md`, `docs/USO_IA.md`, actas de cierre de Iteración 1 (`docs/ceremonias/iteracion-01/`) y artefactos SDD (`spec.md`, `plan.md`, `tasks.md`) de `CU-01` a `CU-06` documentados. En código fuente se encuentran implementados y validados de principio a fin `CU-01` a `CU-05` (núcleo hexagonal, adaptadores HTTP/PostgreSQL/Reloj/`SIASimulado`, módulos web de Organizador y Comprador en `src/frontend/`, migraciones `001`–`003`, `docker-compose.yml`, `src/scripts/datos_demo.py` y `src/scripts/validar_concurrencia_reservas.py`); la implementación de `CU-06` y la especificación/implementación de `CU-07` a `CU-10` se ejecutan en la Iteración 2.

## Propósito

Aplicación web de boletería en línea para los eventos culturales de la Universidad de Caldas (conciertos, obras de teatro y conferencias) en la que el **Organizador** registra, publica y cancela eventos con sus localidades, y el **Comprador** (estudiante, egresado o público general, sin cuentas ni contraseñas) consulta la cartelera, reserva boletas temporalmente durante 10 minutos con **0% de sobreventa**, recibe el descuento institucional automático vía SIA (50% estudiante, 30% egresado en una boleta por evento), paga en línea mediante pasarelas intercambiables y obtiene sus boletas con código único y código QR.

Este repositorio organiza el trabajo en equipo bajo TSPi y SDD: normas, roles y actas de ceremonias junto con la arquitectura del caso (visión, drivers, 7 ADR en estado `Aceptado` y vistas) viven en `docs/`, y las especificaciones de cada caso de uso viven en `specs/`.

## Estructura del repositorio

```text
.
├── README.md                   Este archivo: qué es el proyecto y cómo trabajar en él
├── AGENTS.md                   Reglas permanentes para el agente de IA (SDD)
├── .env.example                Plantilla de variables de entorno (copiar a .env)
├── docker-compose.yml          Servicio PostgreSQL 16 en UTC con montaje de migraciones
├── docs/
│   ├── vision.md               Documento de visión
│   ├── drivers.md              Drivers: catálogo de casos de uso (CU-01 a CU-10), EAC, escenarios +1 y matriz
│   ├── arquitectura.md         Documento de arquitectura (arc42 adaptado)
│   ├── contexto.md             Contexto del sistema (C4 Nivel 1)
│   ├── USO_IA.md               Declaración de uso de IA, flujo SDD y verificación humana
│   ├── adr/                    Registros de decisión arquitectónica (ADR-001 a ADR-007, Aceptado)
│   ├── vistas/                 Vistas arquitectónicas 4+1 (01-logica.md a 04-fisica.md)
│   ├── diagramas/              Diagramas PlantUML C4/4+1 (contexto.puml, 01-logica.puml a 04-fisica.puml)
│   │   └── secuencias/         Diagramas de secuencia +1 (ESC-01 a ESC-06: cu04, cu06–cu10)
│   ├── equipo/
│   │   ├── normas.md           Normas de comportamiento, capacidad y comunicación
│   │   └── roles.md            Roles TSPi, doble asignación y rotación por iteración
│   └── ceremonias/
│       ├── iteracion-01/       Actas de planeación, revisión y retrospectiva (It. 1)
│       └── iteracion-02/       Actas de planeación, revisión y retrospectiva (It. 2)
├── prompts/                    Plantillas SDD del curso (0-arranque a 5-validar)
├── specs/                      Una carpeta por caso de uso (001 a 006 listos; 007 a 010 pendientes): spec, plan, tareas y validación
├── src/scripts/
│   ├── __init__.py                         Paquete de utilidades y carga de demostración
│   ├── datos_demo.py                       Carga idempotente de organizadores, eventos, compradores, reservas, pagos y boletas semilla en PostgreSQL
│   ├── validar_concurrencia_pagos.py       Demostración HTTP concurrente de 0% doble cobro y bloqueo de pagos pendientes (EAC-04)
│   └── validar_concurrencia_reservas.py    Demostración HTTP concurrente de cero sobreventa y tope por comprador (EAC-01)
├── src/backend/
│   ├── pyproject.toml                      Dependencias Python, import-linter, ruff y mypy
│   ├── db/migrations/                      Migraciones SQL explícitas (001_esquema_inicial.sql a 005_cu07_bitacora_compensaciones.sql)
│   └── src/
│       ├── core/               Núcleo hexagonal puro (domain, ports, application — 0 dependencias externas)
│       ├── adapters/           Adaptadores de entrada HTTP y salida (PostgreSQL, Reloj, SIASimulado, pasarelas simuladas, mensajería y QR)
│       └── config/             Composition Root (bootstrap.py)
└── src/frontend/                   Aplicación web Vue 3 + TypeScript + Vite (módulos Organizador, Comprador y reloj demo)
```

## Del caso de uso al tablero

| Caso de uso (`docs/drivers.md`) | Issue | Especificación |
|---|---|---|
| CU-01 Registrar y editar evento en borrador | #18 | [specs/001-registrar-evento](specs/001-registrar-evento/) |
| CU-02 Publicar evento en cartelera | #19 | [specs/002-publicar-evento](specs/002-publicar-evento/) |
| CU-03 Consultar cartelera pública y disponibilidad | #20 | [specs/003-consultar-cartelera](specs/003-consultar-cartelera/) |
| CU-04 Crear reserva temporal de boletas | #21 | [specs/004-crear-reserva](specs/004-crear-reserva/) |
| CU-05 Consultar SIA y aplicar descuento institucional | #22 | [specs/005-aplicar-descuento-sia](specs/005-aplicar-descuento-sia/) |
| CU-06 Procesar y reintentar pago de reserva | #41 | [specs/006-procesar-pago](specs/006-procesar-pago/) |
| CU-07 Procesar confirmación tardía de pago | #24 | `specs/007-confirmacion-tardia/` *(pendiente)* |
| CU-08 Emitir y entregar boletas con código QR | #31 | `specs/008-emitir-boletas-qr/` *(pendiente)* |
| CU-09 Liberar reservas vencidas y cerrar ventas | #26 | `specs/009-liberar-reservas-cerrar-ventas/` *(pendiente)* |
| CU-10 Cancelar evento cultural | #27 | `specs/010-cancelar-evento/` *(pendiente)* |

Cada caso de uso se rastrea con su número de issue en GitHub Projects `#4`. Las tareas (sub-issues de máximo 4 horas) salen directamente del `tasks.md` de su especificación.

## Cómo ejecutar el proyecto

Requisitos previos: **Python 3.12+**, **Node.js (LTS) y `npm`**, **Docker** y **Docker Compose**, y **Git**.

1. Clonar el repositorio:
   ```bash
   git clone https://github.com/victormanuelvalencia/taquilla-eventos-ucaldas.git
   cd taquilla-eventos-ucaldas
   ```
2. Copiar `.env.example` a `.env` (`cp .env.example .env` en Bash o `Copy-Item .env.example .env` en PowerShell) y definir la contraseña local en `POSTGRES_PASSWORD` y `DATABASE_URL`. Variables leídas por el *Composition Root* (`src/backend/src/config/bootstrap.py`):
   - `DATABASE_URL` *(obligatoria)*: cadena de conexión PostgreSQL.
   - `BACKEND_HOST` *(defecto `0.0.0.0`)* y `BACKEND_PORT` *(defecto `8000`)*.
   - `CORS_ORIGINS` *(defecto `http://localhost:5173,http://127.0.0.1:5173`)*: orígenes permitidos para el frontend.
   - `RELOJ_MODO` *(defecto `sistema`)*: selecciona `RelojSistema` (`sistema`) o `RelojControlable` (`controlable`, habilitando `/api/demo/reloj` para pruebas temporales de `EAC-03`).
   - `SIA_PROVEEDOR` *(defecto `simulado`)* y `SIA_SIMULAR_FALLA` *(defecto `false`)*: seleccionan el adaptador `SIASimulado` (`ADR-004`, `CU-05`) y permiten simular indisponibilidad técnica del SIA con respaldo a tarifa general y advertencia explícita.
   - `PASARELA_PAGO` *(defecto `simulada_a`)*: selecciona entre `PasarelaSimuladaA` (`simulada_a`) y `PasarelaSimuladaB` (`simulada_b`) sin editar el núcleo (`RT-02`, `EAC-02`, `ADR-004`).
   - `PASARELA_ESTADO_DEFECTO` *(defecto `aprobado`)*, `PASARELA_SIMULAR_FALLA` *(defecto `false`)*, `PASARELA_ESTADO_CONSULTA`, `PASARELA_SECUENCIA_ESTADOS`, `PASARELA_REGLAS_DOCUMENTO` y `PASARELA_REGLAS_REFERENCIA`: controlan los resultados simulados (`aprobado`, `rechazado`, `pendiente`, `falla`) de la pasarela activa en pruebas funcionales.
   - `MENSAJERIA_PROVEEDOR` *(defecto `consola`)*: selecciona entre `MensajeriaConsola` (`consola`, salida estándar) y `MensajeriaArchivo` (`archivo`, registro JSONL verificable en disco) sin editar el núcleo (`RT-02`, `EAC-02`, `ADR-004`, `CU-08`).
   - `MENSAJERIA_ARCHIVO_RUTA` *(defecto `logs/mensajeria.log`)* y `MENSAJERIA_SIMULAR_FALLA` *(defecto `false`)*: definen la ruta del archivo de salida cuando `MENSAJERIA_PROVEEDOR=archivo` (relativa a la raíz del repositorio o absoluta) y permiten simular fallas técnicas del servicio de mensajería (`ServicioMensajeriaError`) para validar la resiliencia post-*commit* (`DT-03`).
   - `ENV_FILE` *(opcional)*: ruta explícita a un archivo `.env` alternativo.
3. Levantar PostgreSQL 16 con Docker Compose (en el primer arranque aplica las migraciones de `src/backend/db/migrations/`):
   ```bash
   docker compose up -d postgres
   ```
   Si el volumen ya existía, reaplicar las migraciones idempotentes (`001_esquema_inicial.sql` a `004_cu06_pagos_indices.sql`, y `005_cu07_bitacora_compensaciones.sql` si aplica):
   - Bash:
     ```bash
     docker compose exec -T postgres psql -U taquilla -d taquilla_ucaldas < src/backend/db/migrations/001_esquema_inicial.sql
     docker compose exec -T postgres psql -U taquilla -d taquilla_ucaldas < src/backend/db/migrations/002_reservas_pagos_boletas.sql
     docker compose exec -T postgres psql -U taquilla -d taquilla_ucaldas < src/backend/db/migrations/003_cu04_compradores_indices.sql
     docker compose exec -T postgres psql -U taquilla -d taquilla_ucaldas < src/backend/db/migrations/004_cu06_pagos_indices.sql
     ```
   - PowerShell:
     ```powershell
     Get-Content src\backend\db\migrations\001_esquema_inicial.sql -Raw | docker compose exec -T postgres psql -U taquilla -d taquilla_ucaldas
     Get-Content src\backend\db\migrations\002_reservas_pagos_boletas.sql -Raw | docker compose exec -T postgres psql -U taquilla -d taquilla_ucaldas
     Get-Content src\backend\db\migrations\003_cu04_compradores_indices.sql -Raw | docker compose exec -T postgres psql -U taquilla -d taquilla_ucaldas
     Get-Content src\backend\db\migrations\004_cu06_pagos_indices.sql -Raw | docker compose exec -T postgres psql -U taquilla -d taquilla_ucaldas
     ```
4. Crear el entorno virtual en `src/backend/`, activarlo e instalar las dependencias y herramientas estáticas (`fastapi`, `uvicorn`, `pydantic`, `psycopg`, `qrcode`, `import-linter`, `ruff`, `mypy`) manteniendo el entorno activo para los pasos siguientes:
   ```bash
   cd src/backend
   python -m venv .venv
   # Linux/macOS: source .venv/bin/activate
   # Windows PowerShell: .\.venv\Scripts\Activate.ps1
   pip install -e ".[dev]"
   cd ..
   ```
5. Cargar de forma idempotente los datos de demostración en PostgreSQL desde la raíz del repositorio (crea organizadores `"Oficina de Cultura UCaldas"` y `"Bienestar Universitario"`, eventos semilla en estados `borrador`, `publicado` y `cancelado` —incluyendo localidades gratuitas de `0 COP`, agotadas, con últimos cupos disponibles y eventos pasados—, compradores de prueba, reservas en distintos estados —vigentes, confirmadas, vencidas y anuladas—, pagos y boletas emitidas):
   ```bash
   python src/scripts/datos_demo.py
   ```
   *(También puede ejecutarse como módulo desde la raíz: `python -m scripts.datos_demo`.)*
6. Iniciar el servidor backend FastAPI + Uvicorn (OpenAPI disponible en `http://localhost:8000/docs`, incluyendo la cartelera pública `/api/comprador/cartelera`, creación de reservas temporales `POST /api/comprador/reservas`, procesamiento y consulta de pagos `POST /api/comprador/reservas/{reserva_id}/pagos` y `POST /api/comprador/reservas/{reserva_id}/pagos/consultar` y, cuando `RELOJ_MODO=controlable`, el panel API `/api/demo/reloj`):
   ```bash
   cd src/backend
   uvicorn src.config.bootstrap:crear_aplicacion --factory --host 0.0.0.0 --port 8000 --reload
   ```
   *(Se emplea `--factory` sobre `crear_aplicacion` para evitar efectos secundarios al importar `bootstrap.py` desde utilidades como `src/scripts/datos_demo.py`. También puede iniciarse sin `--reload` con `python -m src.config.bootstrap`, leyendo `BACKEND_HOST`, `BACKEND_PORT` y `RELOJ_MODO` desde `.env`.)*
7. Instalar dependencias e iniciar el servidor de desarrollo del frontend (en otra terminal, disponible en `http://localhost:5173`, consumiendo `http://localhost:8000` vía CORS o proxy `/api` si `VITE_API_BASE_URL=""` para los módulos web de Organizador y Comprador):
   ```bash
   cd src/frontend
   npm install
   npm run dev
   ```
8. Ejecutar las validaciones HTTP concurrentes (`EAC-01` y `EAC-04`, `ADR-002`, `ADR-005`) desde la raíz del repositorio (con PostgreSQL, el servidor backend en ejecución y el entorno virtual de `src/backend/` activo):
   - Concurrencia de reservas temporales y unicidad SIA (`EAC-01`):
     ```bash
     python src/scripts/validar_concurrencia_reservas.py
     ```
     *(Dispara 10 solicitudes simultáneas sobre los últimos 2 cupos, 2 solicitudes concurrentes del mismo comprador para verificar el tope de 4 boletas y concurrencia SIA; admite `--base-url`, `--solicitudes` y `--timeout`, o `python -m src.scripts.validar_concurrencia_reservas`.)*
   - Concurrencia de pagos, prevención de doble cobro y bloqueo de estado `pendiente` (`EAC-04`):
     ```bash
     python src/scripts/validar_concurrencia_pagos.py
     ```
     *(Dispara solicitudes paralelas sobre la misma reserva pagable, reserva con pago `pendiente` y reserva gratuita de `0 COP`; admite `--base-url`, `--solicitudes` y `--timeout`, o `python -m src.scripts.validar_concurrencia_pagos`.)*
9. Verificar la regla de dependencia hexagonal y el análisis estático (`ADR-001`, `ADR-003`, `ADR-007`):
   - **Backend** (desde `src/backend/` con el entorno virtual activo):
     ```bash
     cd src/backend
     lint-imports
     ruff check src ../scripts
     mypy src ../scripts
     ```
   - **Frontend** (desde `src/frontend/`):
     ```bash
     cd src/frontend
     npm run typecheck
     npm run build
     ```
   Al cierre de la Iteración 1 (`v0.1`) se encuentran implementados y validados de extremo a extremo `CU-01` a `CU-05` (`bootstrap.py`, `src/scripts/datos_demo.py`, módulos web de Organizador y Comprador, puerto `Reloj`, `SIASimulado` y validación concurrente en `src/scripts/validar_concurrencia_reservas.py`); los adaptadores configurables restantes (`PASARELA_PAGO`, `MENSAJERIA_PROVEEDOR` y generación QR) se incorporan en `CU-06` a `CU-10` durante la Iteración 2.

> El gerente de soporte mantiene esta sección al día cada vez que cambia el entorno.

## Forma de trabajo

- Equipo de 4 integrantes: Andrei Carro Flores (`@Kippie01PW`), Juan José Hernández Velásquez (`@JuaanJoH`), Marita Costilla (`@MaritaCostilla`) y Víctor Manuel Valencia Álvarez (`@victormanuelvalencia`).
- Tablero del equipo: GitHub Projects `#4` (Semana 0, Iteración 1 hasta el 4 de diciembre e Iteración 2 del 5 al 11 de diciembre).
- Cada tarea es un issue o sub-issue (máximo 4 horas); cada cambio llega por pull request con `Closes #n` y mensajes en formato Conventional Commits según [AGENTS.md](AGENTS.md).
- Ningún pull request se integra sin la revisión de otro integrante verificando la regla de dependencia del núcleo (`lint-imports`, `ruff`, `mypy`), Clean Code y SOLID.
- Las normas del equipo (36 horas por iteración: 30 h efectivas + 6 h de reserva) están en [docs/equipo/normas.md](docs/equipo/normas.md).
- Los roles TSPi y responsables están en [docs/equipo/roles.md](docs/equipo/roles.md).
- La documentación arquitectónica completa está en [docs/arquitectura.md](docs/arquitectura.md), [docs/drivers.md](docs/drivers.md), [docs/contexto.md](docs/contexto.md), [docs/vistas/](docs/vistas/), [docs/diagramas/](docs/diagramas/), [docs/adr/](docs/adr/) y [docs/USO_IA.md](docs/USO_IA.md).
