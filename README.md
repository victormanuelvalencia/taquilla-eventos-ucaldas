# Taquilla Eventos UCaldas

Sistema de boletería en línea para los eventos culturales de la Universidad de Caldas (conciertos, obras de teatro y conferencias).

- **Universidad:** Universidad de Caldas
- **Curso:** Arquitectura de Soluciones de Software
- **Docente:** Johnny Alexander Salazar Cardona
- **Repositorio:** [victormanuelvalencia/taquilla-eventos-ucaldas](https://github.com/victormanuelvalencia/taquilla-eventos-ucaldas)
- **Estado del proyecto:** Cierre de Iteración 2 (`v1.0`) — MVP completo (`CU-01` a `CU-10`) especificado, implementado y validado de principio a fin bajo Arquitectura Hexagonal (`ADR-001` a `ADR-007`), TSPi y SDD. Incluye visión, drivers arquitectónicos (`EAC-01` a `EAC-06`), contexto C4-1, vistas 4+1, diagramas PlantUML y los 6 escenarios `+1`, `docs/arquitectura.md`, `docs/USO_IA.md`, normas/roles/actas TSPi y los 4 artefactos SDD (`spec.md`, `plan.md`, `tasks.md`, `validacion.md`) de los 10 casos de uso en `specs/001-*` a `specs/010-*`. En código fuente operan sobre el mismo núcleo puro (`0` dependencias externas) los módulos web de **Organizador** (`/organizador`) y **Comprador** (`/cartelera`), persistencia transaccional PostgreSQL 16 (`001`–`005`) con `0%` de sobreventa y `0%` de doble cobro, emisión de boletas con código CSPRNG e imagen QR, y adaptadores intercambiables por configuración (`PASARELA_PAGO`, `MENSAJERIA_PROVEEDOR`, `RELOJ_MODO`, `SIA_PROVEEDOR`) sin modificar el núcleo.

## Propósito

Aplicación web de boletería en línea para los eventos culturales de la Universidad de Caldas (conciertos, obras de teatro y conferencias) en la que el **Organizador** registra, edita, publica y cancela eventos con sus localidades, y el **Comprador** (estudiante, egresado o público general, sin cuentas ni contraseñas) consulta la cartelera, reserva boletas temporalmente durante 10 minutos con **0% de sobreventa**, recibe el descuento institucional automático vía SIA (50% estudiante, 30% egresado, 50% si es ambos, en máximo 1 boleta por evento), paga en línea mediante pasarelas intercambiables, recibe atención consistente ante confirmaciones tardías o cancelaciones con reembolso automático, y obtiene sus boletas con código único aleatorio no consecutivo y código QR descargable.

Este repositorio organiza el trabajo en equipo bajo TSPi y SDD: normas, roles y actas de ceremonias junto con la arquitectura del caso (visión, drivers, 7 ADR en estado `Aceptado` y vistas 4+1) viven en `docs/`, y las especificaciones de cada caso de uso viven en `specs/`.

## Estructura del repositorio

```text
.
├── README.md                   Guía operativa: arquitectura, arranque desde cero e intercambio de adaptadores
├── AGENTS.md                   Reglas permanentes para el agente de IA (SDD y Arquitectura Hexagonal)
├── .env.example                Plantilla completa de variables de entorno y adaptadores (copiar a .env)
├── docker-compose.yml          Servicio PostgreSQL 16 en UTC con montaje automático de migraciones SQL
├── .github/
│   └── pull_request_template.md  Lista de verificación obligatoria para revisión por pares (TSPi Calidad)
├── docs/
│   ├── vision.md               Documento de visión
│   ├── drivers.md              Drivers: catálogo CU-01 a CU-10, EAC-01 a EAC-06, restricciones y matriz
│   ├── arquitectura.md         Documento maestro de arquitectura (arc42 adaptado)
│   ├── contexto.md             Contexto del sistema (C4 Nivel 1)
│   ├── USO_IA.md               Declaración de uso de IA, flujo SDD y verificación humana
│   ├── adr/                    Registros de decisión arquitectónica (ADR-001 a ADR-007, Aceptado)
│   ├── vistas/                 Vistas arquitectónicas 4+1 (01-logica.md a 04-fisica.md)
│   ├── diagramas/              Diagramas PlantUML C4/4+1 (contexto.puml, 01-logica.puml a 04-fisica.puml)
│   │   └── secuencias/         Diagramas de secuencia +1 (ESC-01 a ESC-06: cu04, cu06–cu10)
│   ├── equipo/
│   │   ├── normas.md           Normas de comportamiento, flujo de ramas/PRs, capacidad y comunicación
│   │   └── roles.md            Roles TSPi, doble asignación de soporte y rotación por iteración
│   └── ceremonias/
│       ├── iteracion-01/       Actas de planeación, revisión y retrospectiva (Iteración 1 — v0.1)
│       └── iteracion-02/       Actas de planeación, revisión y retrospectiva (Iteración 2 — v1.0)
├── prompts/                    Plantillas SDD del curso (0-arranque.md a 5-validar.md)
├── specs/                      Especificaciones SDD completas (001 a 010): spec.md, plan.md, tasks.md y validacion.md
├── src/
│   ├── backend/
│   │   ├── pyproject.toml      Dependencias Python, contratos import-linter, ruff y mypy estricto
│   │   ├── db/migrations/      Migraciones SQL idempotentes (001_esquema_inicial.sql a 005_cu07_bitacora_compensaciones.sql)
│   │   └── src/
│   │       ├── core/           Núcleo hexagonal puro (domain, ports/in_, ports/out, application — 0 deps externas)
│   │       ├── adapters/       Adaptadores de entrada (HTTP FastAPI + PlanificadorExpiracion) y salida
│   │       │                   (PostgreSQL, RelojSistema/RelojControlable, SIASimulado,
│   │       │                    PasarelaSimuladaA/PasarelaSimuladaB, MensajeriaConsola/MensajeriaArchivo, CSPRNG/QR)
│   │       └── config/         Composition Root (bootstrap.py: lectura de .env e inyección de dependencias)
│   ├── frontend/               Aplicación web Vue 3 + TypeScript + Pinia + Vite (módulos Organizador, Comprador y reloj demo)
│   └── scripts/
│       ├── datos_demo.py                                   Carga idempotente de datos semilla (CU-01 a CU-10) y perfiles SIA
│       ├── validar_concurrencia_reservas.py                Prueba HTTP concurrente de 0% sobreventa y tope/SIA (EAC-01, CU-04)
│       ├── validar_concurrencia_pagos.py                   Prueba HTTP concurrente de 0% doble cobro y bloqueo pendiente (EAC-04, CU-06)
│       └── validar_concurrencia_confirmacion_tardia.py     Prueba HTTP concurrente de confirmación tardía e idempotencia (EAC-01/04, CU-07)
```

## Del caso de uso al tablero

| Caso de uso (`docs/drivers.md`) | Issue | Especificación SDD (`spec`, `plan`, `tasks`, `validacion`) |
|---|---|---|
| CU-01 Registrar y editar evento en borrador | `#18` | [specs/001-registrar-evento](specs/001-registrar-evento/) |
| CU-02 Publicar evento en cartelera | `#19` | [specs/002-publicar-evento](specs/002-publicar-evento/) |
| CU-03 Consultar cartelera pública y disponibilidad | `#20` | [specs/003-consultar-cartelera](specs/003-consultar-cartelera/) |
| CU-04 Crear reserva temporal de boletas | `#21` | [specs/004-crear-reserva](specs/004-crear-reserva/) |
| CU-05 Consultar SIA y aplicar descuento institucional | `#22` | [specs/005-aplicar-descuento-sia](specs/005-aplicar-descuento-sia/) |
| CU-06 Procesar y reintentar pago de reserva | `#41` | [specs/006-procesar-pago](specs/006-procesar-pago/) |
| CU-07 Procesar confirmación tardía de pago | `#24` | [specs/007-confirmacion-tardia](specs/007-confirmacion-tardia/) |
| CU-08 Emitir y entregar boletas con código QR | `#31` | [specs/008-emitir-boletas-qr](specs/008-emitir-boletas-qr/) |
| CU-09 Liberar reservas vencidas y cerrar ventas | `#26` | [specs/009-liberar-reservas-cerrar-ventas](specs/009-liberar-reservas-cerrar-ventas/) |
| CU-10 Cancelar evento cultural | `#27` | [specs/010-cancelar-evento](specs/010-cancelar-evento/) |

Cada caso de uso se rastrea con su número de issue en GitHub Projects `#4`. Las tareas (sub-issues de máximo 4 horas) provienen directamente del `tasks.md` de su especificación.

---

## Ejecución desde cero (paso a paso)

### 1. Requisitos previos

Verifica contar con las siguientes herramientas instaladas:

- **Python `3.12+`** (`python --version`)
- **Node.js LTS (`20+`) y `npm`** (`node --version`, `npm --version`)
- **Docker** y **Docker Compose v2** (`docker --version`, `docker compose version`) con Docker Desktop / daemon en ejecución
- **Git** (`git --version`)

### 2. Clonar el repositorio y configurar variables de entorno (`.env`)

```bash
git clone https://github.com/victormanuelvalencia/taquilla-eventos-ucaldas.git
cd taquilla-eventos-ucaldas
```

Copia la plantilla `.env.example` a `.env` en la raíz del repositorio:

- **Linux / macOS (Bash):**
  ```bash
  cp .env.example .env
  ```
- **Windows (PowerShell):**
  ```powershell
  Copy-Item .env.example .env
  ```

> **Nota:** `.env.example` trae valores locales consistentes entre `POSTGRES_PASSWORD` y `DATABASE_URL`, por lo que funciona de inmediato tras copiarlo. Si deseas cambiar la contraseña local de PostgreSQL, actualiza el mismo valor tanto en `POSTGRES_PASSWORD` como en `DATABASE_URL` antes de levantar el contenedor.

### 3. Levantar y migrar la base de datos relacional (PostgreSQL 16)

Levanta el contenedor PostgreSQL definido en `docker-compose.yml` (configurado en `UTC` con *healthcheck*):

```bash
docker compose up -d postgres
docker compose ps
```

Espera unos segundos hasta que `taquilla-ucaldas-postgres` aparezca en estado `healthy`.

- **Primer arranque (volumen nuevo):** PostgreSQL ejecuta automáticamente en orden las **5 migraciones SQL** montadas desde `src/backend/db/migrations/` (`001_esquema_inicial.sql` a `005_cu07_bitacora_compensaciones.sql`).
- **Si el volumen `postgres_data` ya existía de una prueba anterior**, puedes recrearlo limpio desde cero (`docker compose down -v && docker compose up -d postgres`) o reaplicar de forma idempotente todas las migraciones:
  - **Linux / macOS (Bash):**
    ```bash
    for f in src/backend/db/migrations/*.sql; do
      docker compose exec -T postgres psql -U taquilla -d taquilla_ucaldas < "$f"
    done
    ```
  - **Windows (PowerShell):**
    ```powershell
    Get-ChildItem src\backend\db\migrations\*.sql | Sort-Object Name | ForEach-Object {
      Get-Content $_.FullName -Raw | docker compose exec -T postgres psql -U taquilla -d taquilla_ucaldas
    }
    ```

### 4. Instalar dependencias del backend (Python / FastAPI)

Desde la raíz del repositorio, crea y activa el entorno virtual en `src/backend/`, instala el paquete editable junto con las herramientas de verificación (`fastapi`, `uvicorn`, `pydantic`, `psycopg`, `qrcode`, `import-linter`, `ruff`, `mypy`) y **regresa a la raíz del repositorio** (`cd ../..`):

- **Linux / macOS (Bash):**
  ```bash
  cd src/backend
  python -m venv .venv
  source .venv/bin/activate
  pip install -e ".[dev]"
  cd ../..
  ```
- **Windows (PowerShell):**
  ```powershell
  cd src\backend
  python -m venv .venv
  .\.venv\Scripts\Activate.ps1
  pip install -e ".[dev]"
  cd ..\..
  ```

### 5. Ejecutar el script de datos de demostración (*Seed*)

Con el entorno virtual de `src/backend/.venv` activo y ubicado en la **raíz del repositorio**, ejecuta el cargador idempotente:

```bash
python src/scripts/datos_demo.py
```

*(También puede ejecutarse como módulo desde la raíz: `python -m src.scripts.datos_demo`.)*

El script sincroniza de forma idempotente en PostgreSQL y valida en `SIASimulado`:

- **2 organizadores culturales:**
  - `Oficina de Cultura UCaldas` (`cultura@ucaldas.edu.co`)
  - `Bienestar Universitario` (`bienestar@ucaldas.edu.co`)
- **25 eventos culturales con localidades (aforos y precios enteros en COP):**
  - `5` eventos en **`borrador`** (con múltiples localidades pagas, localidad gratuita de `0 COP`, sin localidades para probar restricción de publicación `CU-02`, y fecha pasada).
  - `18` eventos en **`publicado`** (con disponibilidad amplia, localidad de últimos `2` cupos, localidades agotadas, entrada libre de `0 COP`, redondeo de tarifas SIA y escenarios listos para `CU-06`, `CU-07`, `CU-09` y `CU-10`).
  - `2` eventos en **`cancelado`**.
- **11 compradores de prueba sin contraseña en PostgreSQL y perfiles institucionales en `SIASimulado` (`CU-05`):**

| Perfil en `SIASimulado` | Descuento (máx. 1 boleta/evento) | Comprador limpio en BD (`0` reservas previas: usar con este correo y celular) | Documento SIA libre *(acepta cualquier correo y celular en el primer uso)* | Comprador con reservas semilla (`CU-04`–`CU-10`) |
|---|---|---|---|---|
| **Estudiante activo** | **50%** | `1053800201` · `estudiante.demo@ucaldas.edu.co` · `3005552101` | `1053800301` | `1053800101` · `est@ucaldas.edu.co` · `3005551122` |
| **Egresado** | **30%** | `1053800202` · `egresado.demo@ucaldas.edu.co` · `3112222102` | `1053800302` | `1053800102` · `egresado@ucaldas.edu.co` · `3112223344` |
| **Ambos (Estudiante y Egresado)** | **50%** *(aplica el mayor, sin acumular)* | `1053800203` · `doble.demo@ucaldas.edu.co` · `3123332103` | `1053800303` | `1053800103` · `doble@ucaldas.edu.co` · `3123334455` |
| **Público general** | **0%** *(tarifa plena)* | `1053800204` · `publico.demo@correo.com` · `3154442104` | `1053800304` *(o cualquier documento numérico nuevo de 5 a 12 dígitos)* | `1053800001` a `1053800004` (`carlos@correo.com`, etc.) |

> **Nota sobre identificación sin contraseña (`CU-04`):** Si reutilizas un documento que ya existe en la tabla `compradores`, el dominio verifica que `correo` y `celular` coincidan con los registrados originalmente para proteger la entrega de boletas. Para pruebas rápidas desde la interfaz web con cualquier correo/celular, usa los documentos libres `1053800301`–`1053800304` (o copia los datos exactos de la tabla anterior).

### 6. Arrancar el Backend (Terminal 1)

Con el entorno virtual `src/backend/.venv` activo:

```bash
cd src/backend
uvicorn src.config.bootstrap:crear_aplicacion --factory --host 0.0.0.0 --port 8000
```

*(Alternativamente puedes ejecutar `python -m src.config.bootstrap`, que lee `BACKEND_HOST` y `BACKEND_PORT` desde `.env`.)*

- **API REST:** `http://localhost:8000`
- **Documentación interactiva OpenAPI / Swagger UI:** `http://localhost:8000/docs`
  - Módulo Organizador: `/api/organizador/...` (`CU-01`, `CU-02`, `CU-10`)
  - Módulo Comprador: `/api/comprador/...` (`CU-03` a `CU-06`, `CU-08`)
  - Confirmación tardía (webhook pasarela): `POST /api/pagos/confirmacion-tardia` (`CU-07`)
  - Reloj de demostración *(solo activo cuando `RELOJ_MODO=controlable`)*: `/api/demo/reloj` (`CU-09`, `EAC-03`)

### 7. Instalar dependencias y arrancar el Frontend (Terminal 2)

Abre una segunda terminal desde la raíz del repositorio:

```bash
cd src/frontend
npm install
npm run dev
```

La aplicación web estará disponible en **`http://localhost:5173`**:

- **Módulo Web Organizador (`CU-01`, `CU-02`, `CU-10`):** `http://localhost:5173/organizador` (seleccionar organizador en el encabezado, crear/editar eventos en borrador, agregar localidades en COP, publicar eventos y cancelar eventos con resumen de anulaciones, reembolsos y notificaciones).
- **Módulo Web Comprador (`CU-03` a `CU-09`):** `http://localhost:5173/cartelera` (consultar cartelera y cupos en vivo, filtrar por texto o fecha, crear reserva temporal de 1 a 4 boletas con descuento SIA automático, procesar/reintentar/consultar pago y visualizar/descargar boletas individuales con código QR).

---

## Intercambio de adaptadores en vivo para la sustentación (0 cambios de código)

El *Composition Root* (`src/backend/src/config/bootstrap.py`) lee `.env` al arrancar e inyecta en los casos de uso las implementaciones concretas de cada puerto de salida (`ADR-003`, `ADR-004`, `EAC-02`).

> **Procedimiento general en vivo (sin tocar una sola línea de código):**
> 1. Edita únicamente la variable deseada en el archivo **`.env`** de la raíz del repositorio y guarda los cambios.
> 2. En la **Terminal 1 (Backend)**, detén Uvicorn con `Ctrl + C` y vuelve a ejecutar `uvicorn src.config.bootstrap:crear_aplicacion --factory --host 0.0.0.0 --port 8000`. *(Es necesario reiniciar el proceso para que `ConfiguracionAplicacion.desde_entorno()` recargue `.env`; no hace falta reiniciar PostgreSQL ni Vite, solo recargar la pestaña del navegador si cambias `RELOJ_MODO`.)*
> 3. Comprueba con `git status` y `git diff src/backend/src/core/` que existen **0 archivos modificados en el código y en el núcleo hexagonal**.

### Tabla resumen de variables de configuración de adaptadores

| Puerto del núcleo (`core/ports/out/`) | Variable en `.env` | Valores soportados | Adaptador inyectado (`adapters/out/`) | Efecto observable en la sustentación |
|---|---|---|---|---|
| `PasarelaPago` | `PASARELA_PAGO` | `simulada_a` *(defecto)*<br>`simulada_b` | `PasarelaSimuladaA` (*WompiMock*)<br>`PasarelaSimuladaB` (*PayUMock*) | `simulada_a` emite referencias `REF-A-001` (centavos, estados `APPROVED`/`DECLINED`/`PENDING`).<br>`simulada_b` emite referencias `REF-B-0001-XXXX` con huella `blake2s` y `state_pol` (`4`/`6`/`7`/`15`). |
| `ServicioMensajeria` | `MENSAJERIA_PROVEEDOR` | `consola` *(defecto)*<br>`archivo` | `MensajeriaConsola`<br>`MensajeriaArchivo` | `consola` imprime bloques `[MENSAJERIA CONSOLA]` en la terminal del backend.<br>`archivo` escribe líneas JSONL verificables en `MENSAJERIA_ARCHIVO_RUTA` (`logs/mensajeria.log`). |
| `Reloj` | `RELOJ_MODO` | `sistema` *(defecto)*<br>`controlable` | `RelojSistema` + `PlanificadorExpiracion`<br>`RelojControlable` + `/api/demo/reloj` | `sistema` usa hora UTC real y expira reservas cada `EXPIRACION_INTERVALO_SEGUNDOS` (`30`s).<br>`controlable` habilita `/api/demo/reloj` y despliega la barra amarilla `DemoRelojBar` en `/cartelera`. |
| `ServicioSIA` | `SIA_PROVEEDOR`<br>`SIA_SIMULAR_FALLA` | `simulado`<br>`false` / `true` | `SIASimulado` | Con `SIA_SIMULAR_FALLA=true` simula caída del SIA: el núcleo aplica respaldo a tarifa plena (`0%`) devolviendo `advertencia_sia` sin bloquear la compra (`CU-05`). |

Variables auxiliares de simulación sin tocar código:
- **Estados de pasarela (`CU-06`, `CU-07`):** `PASARELA_ESTADO_DEFECTO` (`aprobado` | `rechazado` | `pendiente`), `PASARELA_SIMULAR_FALLA` (`false` | `true`), `PASARELA_SECUENCIA_ESTADOS` (ej. `rechazado>aprobado`), `PASARELA_ESTADO_CONSULTA` (ej. `aprobado`), `PASARELA_REGLAS_DOCUMENTO`, `PASARELA_REGLAS_REFERENCIA`, `PASARELA_SIMULAR_FALLA_REEMBOLSO` y `PASARELA_REEMBOLSO_FALLA_REFERENCIAS`.
- **Archivo y resiliencia de mensajería (`CU-08`, `DT-03`):** `MENSAJERIA_ARCHIVO_RUTA` (defecto `logs/mensajeria.log`) y `MENSAJERIA_SIMULAR_FALLA` (`false` | `true`: demuestra que si falla el envío de correo tras confirmar el pago, las boletas QR ya persistidas se muestran igualmente en pantalla con advertencia).

---

### Demostración 1: Cambio entre las dos pasarelas de pago (`simulada_a` ↔ `simulada_b`)

1. Con `PASARELA_PAGO=simulada_a` en `.env`, abre `http://localhost:5173/cartelera`, entra a un evento con tarifa `> 0 COP` (ej. **Concierto Sinfónico**), crea una reserva (ej. documento `1053800301`, 2 boletas → observa el 50% SIA en 1 boleta) y pulsa **Pagar reserva**:
   - El panel de confirmación muestra `proveedor_pasarela: simulada_a` y una referencia con formato **`REF-A-001`**, junto con las boletas emitidas y sus códigos QR descargables.
2. Edita `.env` cambiando únicamente:
   ```env
   PASARELA_PAGO=simulada_b
   ```
   *(Opcional: agrega `PASARELA_SECUENCIA_ESTADOS=rechazado>aprobado` para demostrar en la misma reserva un primer intento `rechazado` con botón de reintento habilitado y un segundo intento `aprobado`, o `PASARELA_ESTADO_DEFECTO=pendiente` para demostrar el bloqueo de reintentos ante estado incierto `EAC-04`.)*
3. Reinicia Uvicorn (`Ctrl + C` y vuelve a lanzar el comando del paso 6).
4. Crea una nueva reserva en `/cartelera` (ej. documento `1053800302`, egresado 30%) y pulsa **Pagar reserva**:
   - Ahora el cobro se procesa con `proveedor_pasarela: simulada_b` y genera una referencia **`REF-B-0001-XXXX`** sin haber modificado ninguna línea del núcleo ni del frontend.
   - Además, `RegistroPasarelasPago` mantiene registradas ambas pasarelas para que si cancelas un evento (`CU-10`, ej. **Gala Cancelable CU-10** en `/organizador`) que tenía pagos previos tanto en `simulada_a` (`REF-A-1001`) como en `simulada_b` (`REF-B-1002`), cada reembolso se enrute automáticamente a su pasarela de origen.

### Demostración 2: Cambio entre servicios de mensajería (`consola` ↔ `archivo`)

1. Con `MENSAJERIA_PROVEEDOR=consola` en `.env`, al confirmar cualquier pago (o reserva gratuita de `0 COP`, reembolso tardío `CU-07` o cancelación de evento `CU-10`), observa en la terminal de Uvicorn el bloque estructurado:
   ```text
   [MENSAJERIA CONSOLA] [ENTREGA_BOLETAS]
     Destinatario: documento=... | correo=... | celular=...
     ...
   ```
2. Edita `.env` cambiando únicamente:
   ```env
   MENSAJERIA_PROVEEDOR=archivo
   MENSAJERIA_ARCHIVO_RUTA=logs/mensajeria.log
   ```
3. Reinicia Uvicorn y completa una nueva compra (o cancela **Gala Cancelable CU-10** desde `/organizador`).
4. Verifica el registro JSONL persistido en disco desde otra terminal en la raíz del repositorio:
   - **Bash:** `cat logs/mensajeria.log`
   - **PowerShell:** `Get-Content logs\mensajeria.log`

---

## Pruebas y escenarios con el Reloj Controlable (`RELOJ_MODO=controlable`, `EAC-03`)

Para probar vencimientos de 10 minutos, cierre exacto de ventas a la hora de inicio y confirmaciones tardías sin esperar en tiempo real:

1. Edita `.env` activando el reloj controlable:
   ```env
   RELOJ_MODO=controlable
   ```
2. Reinicia Uvicorn y recarga `http://localhost:5173/cartelera`. En la parte superior aparecerá automáticamente la barra amarilla **"Reloj en tiempo real / Reloj simulado fijado"** (`DemoRelojBar`), conectada a `/api/demo/reloj`.

### Escenario A: Expiración determinista de reserva a los 10 minutos (+10 min) y liberación de cupo / SIA (`CU-09`)

1. En `http://localhost:5173/cartelera`, abre un evento publicado (ej. **Recital de Piano UCaldas**, que inicia con `2` cupos disponibles, o **Encuentro Cultural Descuento SIA**) y anota el cupo disponible.
2. Crea una reserva temporal de `2` boletas con el estudiante `1053800301` sin pagarla: verás que el cupo disponible baja inmediatamente en `2` (a `0` en *Recital de Piano*) y el beneficio SIA del estudiante queda reservado para ese evento.
3. En la barra superior del reloj controlable, haz clic en **`+10 min`** *(también funciona incluso si dejaste la reserva con pago `pendiente` configurando `PASARELA_ESTADO_DEFECTO=pendiente`)*.
   - Al avanzar el reloj, el backend dispara atómicamente `LiberarReservasYCerrarVentas`, marca la reserva como `vencida`, devuelve los `2` cupos a la localidad y libera el beneficio SIA del comprador para una nueva reserva.
4. *(Equivalente por API REST si deseas probarlo por terminal)*:
   - **Bash (`curl`):**
     ```bash
     curl -X POST http://localhost:8000/api/demo/reloj/avanzar \
       -H "Content-Type: application/json" \
       -d '{"minutos": 10}'
     ```
   - **PowerShell:**
     ```powershell
     Invoke-RestMethod -Method Post -Uri "http://localhost:8000/api/demo/reloj/avanzar" -ContentType "application/json" -Body '{"minutos": 10}'
     ```

### Escenario B: Cierre automático de ventas exactamente a la hora de inicio del evento (`CU-09`)

1. Con `RELOJ_MODO=controlable`, fija el reloj unos minutos antes del inicio del evento semilla **Jornada Temporal de Expiración y Cierre CU-09** (que inicia el `15/12/2026` a las `19:00` hora Bogotá):
   - En la barra `DemoRelojBar`: selecciona fecha `2026-12-15`, hora `18:55` y pulsa **`Fijar hora`**. Verás el evento visible y reservable en `/cartelera`.
2. Ahora avanza **`+5 min`** (llegando exactamente a `2026-12-15 19:00:00-05:00`, hora de inicio):
   - El evento desaparece de la cartelera pública y cualquier intento de crear una nueva reserva o pagar una reserva vigente previa sobre ese evento es rechazado con `409 Conflict` (ventas cerradas desde la hora de inicio).
3. Pulsa **`Restablecer hora real`** en la barra (o `POST http://localhost:8000/api/demo/reloj/restablecer`) para volver a la hora actual.

### Escenario C: Confirmación tardía de pago con emisión QR o reembolso automático (`CU-07`)

Con `RELOJ_MODO=controlable`, fija el reloj antes del inicio de **Gala Sinfónica Confirmación Tardía CU-07** (ej. `2026-12-10T15:00:00-05:00`, cuando sus reservas semilla de las `14:00` ya están `vencida` con pago `pendiente`) y dispara el webhook `POST /api/pagos/confirmacion-tardia` desde `http://localhost:8000/docs` o terminal:

- **Confirmación tardía exitosa (hay cupo disponible y el evento no ha iniciado → confirma y emite boletas QR):**
  - Cuerpo JSON: `{"proveedor_pasarela": "simulada_a", "referencia_externa": "REF-A-DEMO-701"}` → responde `accion: "confirmada"`, `reserva_estado: "confirmada"`, `pago_estado: "aprobado"` y entrega `boletas_emitidas` con QR.
- **Confirmación tardía sin cupo disponible (evita sobreventa → reembolso automático en la misma pasarela y notificación):**
  - Cuerpo JSON: `{"proveedor_pasarela": "simulada_a", "referencia_externa": "REF-A-DEMO-703"}` (o `{"proveedor_pasarela": "simulada_b", "referencia_externa": "REF-B-DEMO-714"}`) → responde `accion: "reembolsada"`, `pago_estado: "reembolsado"` y registra la notificación al comprador por el `ServicioMensajeria` activo.
- Si reenvías cualquiera de los dos webhooks, responde de forma idempotente (`accion: "idempotente"`) sin duplicar boletas ni reembolsos (`EAC-04`).

---

## Validaciones de concurrencia y análisis estático de arquitectura

### 1. Pruebas HTTP concurrentes (`EAC-01` y `EAC-04`)

Con PostgreSQL activo, el backend Uvicorn corriendo en `http://localhost:8000` (con valores estándar `PASARELA_ESTADO_DEFECTO=aprobado` y `PASARELA_SIMULAR_FALLA=false`) y el entorno virtual `src/backend/.venv` activado desde la **raíz del repositorio**:

- **Concurrencia de reservas temporales, tope de 4 boletas y unicidad de descuento SIA (`EAC-01`, `CU-04` / `CU-05`):**
  ```bash
  python src/scripts/validar_concurrencia_reservas.py
  ```
- **Concurrencia de pagos, `0%` doble cobro y bloqueo de estado `pendiente` (`EAC-04`, `CU-06`):**
  ```bash
  python src/scripts/validar_concurrencia_pagos.py
  ```
- **Concurrencia de confirmación tardía frente a reservas nuevas y webhooks duplicados (`EAC-01` y `EAC-04`, `CU-07`):**
  ```bash
  python src/scripts/validar_concurrencia_confirmacion_tardia.py
  ```

*(Los tres scripts aceptan `--base-url`, `--solicitudes` y `--timeout`, y restablecen el reloj si el servidor está en modo `controlable`.)*

### 2. Verificación de la regla de dependencia hexagonal y tipado estático (`ADR-001`, `ADR-003`, `ADR-007`)

- **Backend** (desde `src/backend/` con `.venv` activo):
  ```bash
  cd src/backend
  lint-imports
  ruff check src ../scripts
  mypy src ../scripts
  ```
  `lint-imports` verifica los 3 contratos arquitectónicos (`src.core` no importa adaptadores, configuración ni librerías externas; `domain` no importa `ports` ni `application`; `ports` no importa `application`), y la regla `TID251` de `ruff` prohíbe `datetime.now()` / `time.time()` dentro de `src/core/`.

- **Frontend** (desde `src/frontend/`):
  ```bash
  cd src/frontend
  npm run typecheck
  npm run build
  ```

> El gerente de soporte mantiene esta guía operativa sincronizada con la configuración y los adaptadores del proyecto.

## Forma de trabajo

- Equipo de 4 integrantes: Andrei Carro Flores (`@Kippie01PW`), Juan José Hernández Velásquez (`@JuaanJoH`), Marita Costilla (`@MaritaCostilla`) y Víctor Manuel Valencia Álvarez (`@victormanuelvalencia`).
- Tablero del equipo: GitHub Projects `#4` (Semana 0, Iteración 1 `v0.1` hasta el 4 de diciembre e Iteración 2 `v1.0` del 5 al 11 de diciembre).
- Cada tarea es un issue o sub-issue (`<= 4.00 h`); ningún cambio entra directo a `main`: cada tarea se integra mediante rama corta y Pull Request con `Closes #<id>`, revisión por pares en `< 24 h`, lista de verificación de [`.github/pull_request_template.md`](.github/pull_request_template.md) y mensajes en formato Conventional Commits según [AGENTS.md](AGENTS.md).
- Las normas del equipo (`36.00 h` por iteración: `30.00 h` efectivas + `6.00 h` de reserva) están en [docs/equipo/normas.md](docs/equipo/normas.md).
- Los roles TSPi, doble asignación del rol de Gerente de soporte y rotación entre iteraciones están en [docs/equipo/roles.md](docs/equipo/roles.md).
- La documentación arquitectónica completa está en [docs/arquitectura.md](docs/arquitectura.md), [docs/drivers.md](docs/drivers.md), [docs/contexto.md](docs/contexto.md), [docs/vistas/](docs/vistas/), [docs/diagramas/](docs/diagramas/), [docs/adr/](docs/adr/) y [docs/USO_IA.md](docs/USO_IA.md).
