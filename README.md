# Taquilla Eventos UCaldas

Sistema de boletería en línea para los eventos culturales de la Universidad de Caldas (conciertos, obras de teatro y conferencias).

- **Universidad:** Universidad de Caldas
- **Curso:** Arquitectura de Soluciones de Software
- **Docente:** Johnny Alexander Salazar Cardona
- **Estado del proyecto:** Semana 0 — Definición de arquitectura y planeación inicial

---

## Descripción general

Plataforma web que reemplaza la venta manual en taquilla y permite gestionar eventos culturales y vender boletas por medios electrónicos, evitando la sobreventa de cupos. El sistema consta de dos módulos conectados a un mismo núcleo:

1. **Administración (Organizador):** creación en borrador, publicación, gestión de localidades y cancelación de eventos.
2. **Usuario (Comprador):** consulta de cartelera, reserva temporal de boletas, pago electrónico, aplicación de descuentos según el SIA y entrega de boletas con código QR.

La arquitectura está diseñada para que la **pasarela de pago**, el **servicio de mensajería**, el **SIA** y el **reloj** puedan cambiarse o integrarse mediante adaptadores y configuración externa, sin modificar el dominio ni los casos de uso.

---

## Equipo de trabajo y roles TSPi

| Integrante | Rol TSPi | Usuario GitHub |
| :--- | :--- | :--- |
| Andrei Carro Flores | *(Por asignar)* | `@Kippie01PW` |
| Marita Costilla | *(Por asignar)* | `@MaritaCostilla` |
| Juan José Hernández Velásquez | *(Por asignar)* | `@JuaanJoH` |
| Víctor Manuel Valencia Álvarez | *(Por asignar)* | `@victormanuelvalencia` |

> **Nota de equipo (4 integrantes):** Al ser un equipo de menos de 5 personas, un integrante asume su rol elegido y, adicionalmente, el rol de **Gerente de soporte**. Esta doble asignación se detalla explícitamente en [`docs/equipo/roles.md`](docs/equipo/roles.md).

---

## Estructura del repositorio

```text
taquilla-eventos-ucaldas/
├── AGENTS.md                        # Instrucciones base para sesiones con agente de IA
├── README.md                        # Guía general, instalación y ejecución
├── prompts/                         # Plantillas de prompts SDD del curso (fases 1 a 5)
├── docs/
│   ├── vision.md                    # Visión del proyecto, alcance y restricciones
│   ├── drivers.md                   # Catálogo de casos de uso, atributos de calidad y drivers
│   ├── arquitectura.md              # Documento completo de arquitectura y deuda técnica
│   ├── USO_IA.md                    # Declaración de uso de IA y correcciones manuales
│   ├── adr/                         # Registros de decisiones de arquitectura (ADR)
│   ├── vistas/                      # Vistas 4+1 y diagramas de secuencia
│   ├── equipo/
│   │   ├── normas.md                # Acuerdos y normas del equipo
│   │   └── roles.md                 # Asignación detallada de roles TSPi
│   └── ceremonias/
│       ├── iteracion-01/            # Actas de planeación, revisión y retrospectiva (It. 1)
│       └── iteracion-02/            # Actas de planeación, revisión y retrospectiva (It. 2)
├── specs/
│   └── NNN-nombre-caso-uso/         # spec.md, plan.md, tasks.md y validacion.md por CU
└── src/                             # Código fuente (núcleo, puertos y adaptadores)
```

---

## Documentación de arquitectura y proceso

- [Visión del proyecto](docs/vision.md)
- [Drivers arquitectónicos y catálogo de casos de uso](docs/drivers.md)
- [Decisiones de arquitectura (ADR)](docs/adr/)
- [Vistas arquitectónicas 4+1](docs/vistas/)
- [Documento de arquitectura](docs/arquitectura.md)
- [Normas del equipo](docs/equipo/normas.md) y [Roles TSPi](docs/equipo/roles.md)
- [Declaración de uso de IA](docs/USO_IA.md)

---

## Stack tecnológico

> *(Sección por completar una vez definidos los ADR de tecnologías en `docs/adr/`)*

- **Backend:** `[Por definir]`
- **Frontend:** `[Por definir]`
- **Base de datos relacional:** `[Por definir]`
- **Pasarelas de pago:** `[Por definir]`
- **Servicio de mensajería:** `[Por definir]`

---

## Instalación y ejecución desde cero

> *(El Gerente de soporte actualizará esta sección a medida que se implemente el sistema en la Iteración 1)*

### 1. Requisitos previos

- `[Por definir: versión de lenguaje, gestor de paquetes, motor de base de datos, Docker, etc.]`

### 2. Clonar el repositorio

```bash
git clone https://github.com/<organizacion-o-usuario>/taquilla-eventos-ucaldas.git
cd taquilla-eventos-ucaldas
```

### 3. Configuración de entorno y adaptadores

Copiar el archivo de variables de entorno de ejemplo y seleccionar los adaptadores deseados sin modificar el código fuente:

```bash
cp .env.example .env
```

Variables principales previstas para el cambio de adaptadores por configuración:

- **Pasarela de pago:** `[Por definir]`
- **Servicio de mensajería:** `[Por definir]`
- **SIA (simulado):** `[Por definir]`
- **Reloj (sistema / controlable):** `[Por definir]`

### 4. Instalación de dependencias y base de datos

```bash
# [Por definir: comandos de instalación y migraciones]
```

### 5. Carga de datos de demostración

Script para poblar el sistema con al menos un organizador, eventos con localidades, compradores de prueba y registros de estudiantes/egresados en el SIA simulado:

```bash
# [Por definir: comando del script de seed / datos de demostración]
```

### 6. Ejecución del sistema

```bash
# [Por definir: comando para iniciar backend y frontend]
```

---

## Flujo de trabajo del equipo

- **Tablero:** Gestión de casos de uso (*issues*) y tareas de máximo 4 horas (*sub-issues*) en GitHub Projects.
- **Desarrollo SDD:** Cada caso de uso se trabaja en `specs/NNN-nombre/` y cada tarea se implementa en una sesión independiente, cerrando con un *commit* que incluye su ID.
- **Pull Requests:** Todo cambio ingresa mediante PR revisado por un integrante distinto al autor, usando `Closes #<número>` en la descripción y verificando el cumplimiento de la regla de dependencia del núcleo.