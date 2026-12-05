# Vista Lógica (4+1) — Modelo de Dominio

## 1. Presentación principal

* **Diagrama:** [`../diagramas/01-logica.puml`](../diagramas/01-logica.puml)
* **Propósito:** Modela la estructura conceptual del dominio de **Taquilla Eventos UCaldas** como un **Modelo de Dominio UML** independiente de la tecnología, la base de datos relacional y los adaptadores externos. Centraliza el vocabulario ubicuo del negocio cultural universitario, sus atributos conceptuales, las asociaciones con multiplicidades y las invariantes críticas de boletería (`RN-01`, `EAC-01`, `EAC-04`, `EAC-05`).
* **Público objetivo:** Equipo de desarrollo (`4` integrantes TSPi), Docente evaluador, Administración cultural de la universidad y mantenedores que requieran verificar la coherencia entre reglas de negocio, especificaciones (`specs/`), núcleo hexagonal y persistencia.
* **Convenciones del diagrama:**
  * **Modelo conceptual UML puro (`hide circle`, `hide methods`):** Se omiten tipos del lenguaje de programación, modificadores de visibilidad (`+`/`-`), firmas de métodos, bloques `enum` y llaves foráneas.
  * **Estereotipos `<<entidad>>` y `<<objeto de valor>>`:** Distinguen conceptos con identidad y ciclo de vida propio (`Organizador`, `Evento`, `Localidad`, `Comprador`, `Reserva`, `Pago`, `Boleta`) de conceptos definidos por sus atributos (`VinculacionSIA`, `CodigoQR`).
  * **Relaciones y multiplicidades:** Composición (`*--`), asociación (`-->`) y dependencia conceptual (`..>`), acompañadas de notas amarillas con las reglas invariantes del negocio.

---

## 2. Catálogo de elementos

> **Fidelidad al estado real del repositorio:** Cada elemento indica explícitamente si ya se encuentra implementado en la rama `main`, en curso/especificado en `specs/`, o proyectado conforme a [`ADR-001`–`ADR-007`](../adr/) y [`docs/drivers.md`](../drivers.md).

| Concepto (UML) | Tipo / Equivalente en núcleo | Estado real en el repo | Responsabilidad, atributos conceptuales e invariantes |
| :--- | :--- | :--- | :--- |
| **Organizador** | `<<entidad>>` (`Organizador` en [`organizador.py`](../../src/backend/src/core/domain/organizador.py)) | **Implementado en `main`** (`CU-01`, `CU-02`) | Dependencia o responsable cultural autorizado para registrar, publicar y cancelar eventos. **Atributos conceptuales:** `nombre`, `correo`. |
| **Evento** | `<<entidad>>` (`Evento` y `EstadoEvento` en [`evento.py`](../../src/backend/src/core/domain/evento.py)) | **Implementado en `main`** (`CU-01`–`CU-04`; transición a `cancelado` proyectada para `CU-10`) | Actividad cultural (concierto, obra de teatro o conferencia) ofrecida en cartelera. **Atributos conceptuales:** `nombre`, `fecha_hora_inicio`, `lugar`, `estado` (`borrador`, `publicado`, `cancelado`). **Invariantes:** exige `>= 1` localidad para publicar; localidades inmutables tras publicar; cierre automático de ventas y pagos desde `fecha_hora_inicio` (`RN-01`, `ADR-003`). |
| **Localidad** | `<<entidad>>` (`Localidad` en [`localidad.py`](../../src/backend/src/core/domain/localidad.py)) | **Implementado en `main`** (`CU-01`–`CU-04`) | Sección de un evento con capacidad limitada y tarifa en pesos colombianos. **Atributos conceptuales:** `nombre`, `aforo`, `precio_cop`. **Invariantes:** nombre único por evento, `aforo > 0`, `precio_cop >= 0` entero en COP (`SUP-03`); el cupo disponible descuenta boletas emitidas y reservas vigentes no expiradas (`EAC-01`, `ADR-002`). |
| **Comprador** | `<<entidad>>` (`Comprador` en [`comprador.py`](../../src/backend/src/core/domain/comprador.py)) | **Implementado en `main`** (`CU-04-T01` en `main`; endpoint y vista de `CU-04` en curso) | Asistente (estudiante, egresado o público general) que opera sin cuenta ni contraseña. **Atributos conceptuales:** `documento` (`5` a `12` dígitos), `correo`, `celular` (`7` a `15` dígitos). **Invariantes:** identificación obligatoria sin contraseña, consistencia exacta de correo y celular por documento, y tope acumulado de `4` boletas por evento (`SUP-04`, `ADR-006`, `EAC-06`). |
| **VinculacionSIA** | `<<objeto de valor>>` (`EstadoVinculacionSIA` en [`specs/005/plan.md`](../../specs/005-aplicar-descuento-sia/plan.md)) | **Especificado en `specs/005`** *(sin implementar en código)* | Resultado académico consultado al SIA para definir tarifas diferenciales. **Atributos conceptuales:** `es_estudiante`, `es_egresado`, `porcentaje_descuento` (`50%` estudiante o ambos, `30%` egresado, `0%` público general). **Invariantes:** aplica máximo a `1` boleta por evento con redondeo bancario al entero COP par más cercano; no aplica ni se consume en localidades de `0 COP` ni ante falla del SIA (`RN-01`, `SUP-01`, `ADR-005`). |
| **Reserva** | `<<entidad>>` (`Reserva` y `EstadoReserva` en [`reserva.py`](../../src/backend/src/core/domain/reserva.py)) | **Implementado en `main`** (`CU-04-T01`–`T03` en `main`; endpoint/frontend de `CU-04` en curso; expiración periódica `CU-09` proyectada) | Apartado temporal de `1` a `4` boletas de un único evento y una única localidad. **Atributos conceptuales:** `cantidad`, `monto_total_cop`, `aplico_descuento_sia`, `porcentaje_descuento_sia`, `estado` (`vigente`, `confirmada`, `vencida`, `anulada`), `creada_en`, `expira_en`. **Invariantes:** vigencia fija de `10` minutos desde `creada_en` (corre aun con pago `pendiente`) y monto fijado al crearse sin recálculo posterior (`RN-01`, `EAC-03`, `ADR-005`). |
| **Pago** | `<<entidad>>` (`Pago` y `EstadoPago` en [`specs/006/plan.md`](../../specs/006-procesar-pago/plan.md)) | **Especificado en `specs/006`** *(sin implementar en código)* | Intento de cobro electrónico sobre una reserva (omitido en localidades gratuitas de `0 COP`). **Atributos conceptuales:** `proveedor_pasarela`, `referencia_externa`, `monto_cop`, `estado` (`pendiente`, `rechazado`, `aprobado`, `reembolsado`), `creado_en`, `actualizado_en`. **Invariantes:** bloquea reintentos con pago `pendiente` o `aprobado` (`EAC-04`), idempotencia por `(proveedor_pasarela, referencia_externa)` y reembolso por la misma pasarela (`ADR-005`). |
| **Boleta** | `<<entidad>>` (`Boleta`, proyectado en [`ADR-006`](../adr/ADR-006-boletas-qr-y-flujo-sin-cuentas.md)) | **Proyectado para `CU-08`** *(sin carpeta en `specs/`; tabla `boletas` y conteo en `main` para `CU-03`/`CU-04`)* | Comprobante digital individual emitido por cada cupo confirmado (con pago aprobado o sin pago en localidades gratuitas de `0 COP`). **Atributos conceptuales:** `codigo`, `precio_pagado_cop`, `tiene_descuento_sia`, `emitida_en`. **Invariante:** código único, aleatorio criptográfico y no consecutivo (`EAC-05`). |
| **CodigoQR** | `<<objeto de valor>>` (`CodigoQR`, proyectado en [`ADR-006`](../adr/ADR-006-boletas-qr-y-flujo-sin-cuentas.md)) | **Proyectado para `CU-08`** *(sin carpeta en `specs/`)* | Representación digital verificable incrustada en una boleta individual. **Atributos conceptuales:** `contenido` (código de boleta, evento y localidad), `imagen`, `formato` (`PNG`/`SVG` Base64). |

> **Nota sobre abstracción conceptual:** Las referencias identificadoras técnicas (UUID internos y llaves foráneas como `organizador_id`, `evento_id`, `localidad_id`, `comprador_documento`, `reserva_id` y `pago_id`) se representan en este modelo mediante asociaciones y multiplicidades UML; su materialización técnica se detalla en [`src/backend/src/core/domain/`](../../src/backend/src/core/domain/) y [`src/backend/db/migrations/`](../../src/backend/db/migrations/).

---

## 3. Justificación

El modelo lógico traduce directamente los drivers funcionales, atributos de calidad y decisiones arquitectónicas de [`docs/drivers.md`](../drivers.md) y [`docs/arquitectura.md`](../arquitectura.md):

| Driver / ADR | Cómo se atiende en la Vista Lógica |
| :--- | :--- |
| **`OB-01`, `EAC-01`, `RI-02`, `ADR-002` (Cero sobreventa y consistencia)** | Separa `Localidad` (con `aforo` positivo), `Reserva` (con `estado` y `expira_en`) y `Boleta` emitida. El cupo disponible no es un contador mutable suelto sino el resultado consistente de `aforo - boletas emitidas - reservas vigentes no expiradas`, resguardado transaccionalmente en persistencia relacional. |
| **`OB-04`, `RN-01`, `SUP-03`, `SUP-04` (Reglas críticas de boletería)** | Concentra en los conceptos del dominio todas las invariantes de negocio: ciclo de vida del `Evento` con localidades inmutables tras publicar, precios enteros en COP, límite de `1` a `4` boletas por `Reserva`, tope acumulado de `4` boletas por `(Comprador, Evento)` y descuento SIA en máximo `1` boleta por evento. |
| **`RT-05`, `PA-03`, `EAC-03`, `ADR-003` (Tiempo determinista)** | Modela explícitamente `fecha_hora_inicio`, `creada_en` y `expira_en` (`creada_en + 10 min`) sobre `Evento` y `Reserva`, evaluando vigencias y cierres contra un instante inyectado por el puerto `Reloj` sin acoplar el dominio al reloj del sistema. |
| **`OB-03`, `PA-04`, `EAC-04`, `ADR-005` (Pagos, idempotencia y compensación)** | Separa `Pago` como entidad hija (`0..*`) de `Reserva` conservando `proveedor_pasarela`, `referencia_externa` y la máquina de estados explícita (`pendiente`, `rechazado`, `aprobado`, `reembolsado`). La multiplicidad `0..1` hacia `Boleta` permite confirmar localidades gratuitas (`0 COP`) sin crear `Pago`. |
| **`OB-02`, `PA-06`, `EAC-05`, `EAC-06`, `ADR-006` (Sin cuentas y boletas QR seguras)** | Modela `Comprador` únicamente con `documento`, `correo` y `celular` (sin credenciales ni perfiles) y separa `Boleta` + `CodigoQR` con `codigo` aleatorio criptográfico no consecutivo por cada cupo confirmado. |
| **`RT-01`, `PA-01`, `ADR-001` (Núcleo aislado)** | Todos los conceptos de esta vista pertenecen al núcleo puro del sistema (`core/domain`), libres de dependencias hacia FastAPI, Pydantic, PostgreSQL o SDKs de pasarelas. |

---

## 4. Comportamiento

### 4.1 Máquinas de estado conceptuales

#### A. Ciclo de vida de `Evento` (`CU-01`, `CU-02`, `CU-10`)

| Estado origen | Evento / Acción | Estado destino | Guardas y efectos de dominio |
| :--- | :--- | :--- | :--- |
| *(Nuevo)* | Registrar borrador (`CU-01`) | `borrador` | Nombre, lugar y `fecha_hora_inicio` obligatorios; `0..*` localidades con nombre único, `aforo > 0` y `precio_cop >= 0`. |
| `borrador` | Editar borrador (`CU-01`) | `borrador` | Permite modificar datos generales y agregar, actualizar o eliminar localidades. |
| `borrador` | Publicar en cartelera (`CU-02`) | `publicado` | Exige `>= 1` localidad válida; desde este momento las localidades quedan **inmutables** y el evento es visible mientras `ahora < fecha_hora_inicio`. |
| `borrador` \| `publicado` | Cancelar evento (`CU-10`, proyectado) | `cancelado` | Sale de cartelera, anula reservas `vigente` y `confirmada`, solicita reembolso automático para pagos `aprobado` y notifica a compradores. Estado terminal. |

#### B. Ciclo de vida de `Reserva` (`CU-04`, `CU-06`, `CU-07`, `CU-09`, `CU-10`)

| Estado origen | Evento / Acción | Estado destino | Guardas y efectos de dominio |
| :--- | :--- | :--- | :--- |
| *(Nuevo)* | Crear reserva (`CU-04`, `CU-05`) | `vigente` | Evento `publicado` y sin iniciar; `1 <= cantidad <= 4`; cupo disponible en `Localidad`; tope acumulado `<= 4` en el evento; fija `monto_total_cop` (con `VinculacionSIA` si aplica) y `expira_en = creada_en + 10 min`. |
| `vigente` | Pago aprobado o reserva `0 COP` (`CU-06`) | `confirmada` | Exige `ahora < expira_en` y evento `publicado` con `ahora < fecha_hora_inicio`; origina `1..4` instancias de `Boleta` + `CodigoQR`. |
| `vigente` | Vencimiento de 10 minutos (`CU-09` / evaluación *lazy*) | `vencida` | Se produce cuando `expira_en <= ahora` (incluso si existe un `Pago` `pendiente`). Libera cupo en la localidad, tope de `4` boletas y beneficio SIA. |
| `vencida` | Confirmación tardía válida (`CU-07`, proyectado) | `confirmada` | Revalida atómicamente: evento `publicado` sin iniciar, cupo suficiente, tope acumulado `<= 4` y no duplicación del beneficio SIA; emite boletas (`CU-08`). |
| `vigente` \| `confirmada` | Cancelación de evento (`CU-10`, proyectado) | `anulada` | Libera cupo/beneficio y, si estaba `confirmada` con pago `aprobado`, dispara reembolso y notificación. Estado terminal. |

#### C. Máquina de estados de `Pago` (`CU-06`, `CU-07`, `CU-10` — `ADR-005`)

| Estado origen | Evento / Acción | Estado destino | Guardas y efectos de dominio |
| :--- | :--- | :--- | :--- |
| *(Nuevo)* | Iniciar o reintentar cobro (`CU-06`) | `aprobado` \| `rechazado` \| `pendiente` | Solo si `Reserva` está `vigente`, evento abierto (`ahora < fecha_hora_inicio`), `monto_total_cop > 0` y no existe ningún `Pago` `pendiente` ni `aprobado`. Si hay falla técnica de comunicación, no se registra `Pago` y la reserva sigue `vigente`. |
| `pendiente` | Consulta vigente o confirmación tardía aprobada (`CU-06`, `CU-07`) | `aprobado` | Si `Reserva` sigue `vigente` y evento abierto (`CU-06`), o si pasa la revalidación atómica tardía (`CU-07`), confirma `Reserva` y emite boletas (`CU-08`). |
| `pendiente` | Respuesta de rechazo (`CU-06`) | `rechazado` | Conserva `expira_en` original de la `Reserva` y habilita un nuevo intento de pago dentro de la vigencia. **Estado terminal.** |
| `pendiente` | Confirmación tardía no confirmable (`CU-07`, proyectado) | `reembolsado` | Si la aprobación llega tras vencer sin cupo, con evento iniciado/cancelado, excediendo tope de `4` o duplicando beneficio SIA, ejecuta reembolso automático por la misma pasarela y notifica al comprador. **Estado terminal.** |
| `aprobado` | Cancelación de evento (`CU-10`, proyectado) | `reembolsado` | Anula la reserva y solicita reembolso automático por la misma `proveedor_pasarela` y `referencia_externa`. **Estado terminal.** |

### 4.2 Reglas transversales de dominio

1. **Regla de cero sobreventa (`EAC-01`):** Para una `Localidad`, `cupos_ocupados = boletas_emitidas + sum(cantidad de reservas con estado = vigente y expira_en > ahora)`. Nunca puede superarse `aforo`.
2. **Tope acumulado de 4 boletas (`RN-01`, `SUP-04`):** Para un par `(Comprador, Evento)`, `boletas_pagadas + sum(cantidad de reservas vigentes no expiradas) <= 4`, contabilizado de forma independiente por cada evento.
3. **Reserva y liberación del beneficio SIA (`CU-05`, `ADR-005`):** El descuento (`50%` estudiante o ambos, `30%` egresado) se calcula sobre `1` boleta con redondeo bancario al entero par más cercano en COP, queda fijado en la `Reserva` al crearse y se libera automáticamente si la reserva pasa a `vencida` o `anulada`.
4. **Localidades gratuitas (`0 COP`):** Confirman la `Reserva` directamente a `confirmada` sin instanciar `Pago` (`Pago "0..1" --> "0..4" Boleta`), emitiendo igualmente `Boleta` y `CodigoQR` individuales.

---

## 5. Vistas relacionadas

* **Contexto del sistema ([`../contexto.md`](../contexto.md) y [`../diagramas/contexto.puml`](../diagramas/contexto.puml)):** Delimita al sistema como caja negra frente a los actores (`Organizador`, `Comprador`, `Evaluador (Modo Demo)`) y sistemas externos (`SIA`, `Pasarela de pago`, `Servicio de mensajería`) cuyas interacciones originan las entidades y transiciones descritas en esta vista lógica.
* **Vista de Procesos / Contenedores ([`02-procesos.md`](02-procesos.md) y [`../diagramas/02-procesos.puml`](../diagramas/02-procesos.puml)):** Muestra en qué contenedores de ejecución y almacén relacional (`PostgreSQL`) viven las instancias y reglas de este modelo de dominio.
* **Vista de Desarrollo ([`03-desarrollo.md`](03-desarrollo.md) y [`../diagramas/03-desarrollo.puml`](../diagramas/03-desarrollo.puml)):** Detalla cómo los conceptos de esta vista lógica se encapsulan en `src/backend/src/core/domain/`, se orquestan desde los casos de uso (`core/application/`) y se persisten o exponen a través de puertos y adaptadores (`ADR-001`).
* **Vista Física / Despliegue ([`04-fisica.md`](04-fisica.md) y [`../diagramas/04-fisica.puml`](../diagramas/04-fisica.puml)):** Mapea los contenedores sobre el host local de ejecución y el contenedor Docker de PostgreSQL 16.
* **Escenarios (+1) ([`../drivers.md#6-escenarios-1`](../drivers.md#6-escenarios-1) y `docs/diagramas/secuencias/`, *planificados*):** Ejercitan paso a paso los flujos dinámicos (`ESC-01` a `ESC-06`) que disparan las transiciones de estado de `Reserva`, `Pago`, `Boleta` y `Evento`.
