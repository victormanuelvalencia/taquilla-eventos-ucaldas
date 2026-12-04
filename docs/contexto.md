# Contexto del Sistema (C4 - Nivel 1)

## 1. Presentación principal

* **Diagrama:** [`diagramas/contexto.puml`](diagramas/contexto.puml)
* **Propósito:** Encuadra las vistas del modelo 4+1 presentando a **Taquilla Eventos UCaldas** como una **caja negra**, delimitando qué queda dentro de la frontera del sistema y cómo interactúa con sus actores humanos y los sistemas externos del entorno universitario y financiero.
* **Público objetivo:** Todos los *stakeholders* de negocio (`Comprador`, `Organizador de eventos`, `Administración cultural de la universidad`) y técnicos (`Docente`, `Equipo de desarrollo` y proveedores/simuladores externos) definidos en [`vision.md`](vision.md#4-stakeholders).
* **Convenciones del diagrama:**
  * **Actores azules (`[Persona]`):** Usuarios de negocio en operación normal (`Organizador` y `Comprador`).
  * **Actor ámbar (`[Persona — condicional]`):** `Evaluador (Modo Demo)`, habilitado exclusivamente cuando la configuración establece `RELOJ_MODO=controlable` (`ADR-003`).
  * **Caja azul (`[Sistema de software]`):** `Taquilla Eventos UCaldas` tratado como caja negra, sin exponer contenedores internos ni mecanismos de persistencia.
  * **Cajas grises (`[Sistema externo]`):** `SIA`, `Pasarela de pago` y `Servicio de mensajería`, desacoplados tras contratos propios del sistema e intercambiables por configuración (`RT-02`, `ADR-004`).

---

## 2. Catálogo de elementos

> **Nota de nivel C4-1 (caja negra):** Esta vista delimita exclusivamente al sistema completo frente a sus actores y sistemas externos; los contenedores internos de ejecución y almacenamiento corresponden a las vistas posteriores del modelo 4+1.

| Elemento | Tipo | Descripción, responsabilidad e interfaces |
| :--- | :--- | :--- |
| **Taquilla Eventos UCaldas** | Sistema de software (caja negra) | Plataforma web dual centralizada que gestiona eventos culturales universitarios (borrador, publicación, cancelación), disponibilidad de localidades sin sobreventa, reservas temporales de 10 minutos (1 a 4 boletas), aplicación de tarifas diferenciales vía SIA, pagos con máquina de estados, confirmaciones tardías con reembolso automático y emisión de boletas con código único y `CodigoQR`. Expone interfaces web por `HTTPS` para administración y compradores, interfaz de control temporal condicional en modo demo y consume los sistemas externos por puertos desacoplados. |
| **Organizador** | Persona (Actor de negocio) | Dependencia o responsable cultural autorizado. Registra y edita eventos en borrador (`CU-01`), los publica en cartelera bloqueando la edición de localidades (`CU-02`) y los cancela disparando anulación de reservas, reembolsos y notificaciones (`CU-10`). Interactúa por `HTTPS` mediante el módulo web de administración (`RT-06`). |
| **Comprador** | Persona (Actor de negocio) | Asistente (estudiante, egresado o público general) que opera sin cuenta ni contraseña (`documento`, `correo` y `celular`). Consulta la cartelera pública (`CU-03`), crea reservas temporales de 1 a 4 boletas (`CU-04`), paga y reintenta pagos (`CU-06`) y recibe/descarga sus boletas digitales con código QR (`CU-08`). Interactúa por `HTTPS` mediante el módulo web de comprador (`RT-06`, `ADR-006`). |
| **Evaluador (Modo Demo)** | Persona (Actor condicional de validación) | Desarrollador o docente evaluador presente **únicamente cuando `RELOJ_MODO=controlable`**. Fija o adelanta la hora simulada del sistema por `HTTPS` para demostrar de forma determinista el vencimiento de reservas a los 10 minutos, el comportamiento de confirmaciones tardías y el cierre automático de ventas al iniciar el evento (`CU-09`, `RT-05`, `ADR-003`). En operación normal (`RELOJ_MODO=sistema`), este actor y su interfaz de control quedan deshabilitados. |
| **SIA** | Sistema externo *(simulado en MVP)* | Sistema de Información Académica institucional consultado por el sistema para verificar si el documento del comprador corresponde a un estudiante (50% de descuento), egresado (30%) o ambos (50%) en máximo una boleta por evento (`CU-05`). Interfaz `HTTPS / REST` desacoplada tras el puerto `ServicioSIA`; en el MVP opera mediante un adaptador simulado con datos de demostración (`SUP-01`, `ADR-004`). |
| **Pasarela de pago** | Sistema externo *(simulado en MVP)* | Proveedor electrónico encargado de iniciar cobros, reportar estados (`aprobado`, `rechazado`, `pendiente`), enviar confirmaciones asíncronas/tardías (`CU-07`) y ejecutar reembolsos automáticos por confirmación tardía inválida o cancelación de evento (`CU-10`). Interfaz `HTTPS / REST` y `Webhook / HTTPS` desacoplada tras el puerto `PasarelaPago`; en el MVP opera con al menos dos implementaciones simuladas intercambiables por configuración (`SUP-02`, `ADR-004`). |
| **Servicio de mensajería** | Sistema externo *(simulado en MVP)* | Canal de notificaciones para entregar las boletas digitales con su `CodigoQR` tras la confirmación del pago (`CU-08`) y notificar al comprador ante reembolsos por confirmación tardía (`CU-07`) o cancelación de eventos (`CU-10`). Interfaz `SMTP / API HTTPS` desacoplada tras el puerto `ServicioMensajeria`; en el MVP opera con al menos dos implementaciones simuladas intercambiables por configuración que registran los mensajes en consola o archivo (`SUP-02`, `ADR-004`). |

---

## 3. Justificación (Drivers y ADR)

* **Centralización web y experiencia sin fricción (`OB-02`, `OB-05`, `RT-06`, `ADR-006`):** El sistema unifica en una sola plataforma web la gestión de cartelera para el `Organizador` y el flujo de compra en menos de 2 minutos para el `Comprador`, sin registro previo ni contraseñas (`documento`, `correo` y `celular`), conectando ambos canales web al mismo núcleo de negocio.
* **Control de aforo y automatización de reglas (`OB-01`, `OB-04`):** Toda decisión crítica —cero sobreventa, límite de 4 boletas por documento/evento, vigencia de 10 minutos, descuentos SIA en 1 boleta, máquina de estados de pago, confirmación tardía, cierre a la hora de inicio y reembolsos— se resuelve dentro de la frontera de `Taquilla Eventos UCaldas`, sin delegar reglas de negocio ni exponer almacenamiento interno a los actores o sistemas externos.
* **Desacople e intercambiabilidad por configuración (`OB-03`, `RT-02`, `SUP-01`, `SUP-02`, `ADR-004`):** `SIA`, `Pasarela de pago` y `Servicio de mensajería` se ubican fuera de la frontera del sistema detrás de puertos agnósticos (`ServicioSIA`, `PasarelaPago`, `ServicioMensajeria`) e inyección por configuración en el arranque (`SIA_PROVEEDOR`, `PASARELA_PAGO`, `MENSAJERIA_PROVEEDOR`). En el MVP, los tres operan mediante **adaptadores simulados** (datos académicos de demostración para `SIA`, al menos dos pasarelas simuladas intercambiables y salida en consola o archivo para mensajería), lo que permite validar todos los flujos sin servicios productivos externos y sustituir o conectar proveedores reales editando únicamente configuración, con **0 modificaciones en el núcleo**.
* **Tiempo abstraído y actor condicional de demostración (`RT-05`, `ADR-003`):** El tiempo se aísla detrás del puerto `Reloj`, seleccionable mediante la variable `RELOJ_MODO`. Esto justifica la aparición condicional del actor `Evaluador (Modo Demo)` exclusivamente cuando `RELOJ_MODO=controlable` para acelerar la validación de vencimientos de 10 minutos y cierres de venta, manteniéndolo desactivado cuando `RELOJ_MODO=sistema`.

---

## 4. Comportamiento

* **Inicio de interacciones en la frontera:**
  * Todas las operaciones de negocio inician por acción de un actor humano vía `HTTPS` (`Organizador` gestionando cartelera; `Comprador` consultando, reservando y pagando), por un evento temporal (evaluación periódica o acción de `Evaluador (Modo Demo)` cuando `RELOJ_MODO=controlable`), o por una notificación asíncrona entrante desde la `Pasarela de pago` (`Webhook / HTTPS`).
  * Ningún actor ni sistema externo accede directamente a la base de datos ni a componentes internos; toda comunicación atraviesa los canales externos definidos y la frontera desacoplada del sistema.
* **Recorrido de los escenarios arquitectónicos (`ESC-01` a `ESC-06` en [`drivers.md`](drivers.md#6-escenarios-1)):**
  * **`ESC-01` (`CU-04` Crear reserva temporal):** `Comprador` envía solicitud por `HTTPS` → el sistema consulta a `SIA` (`HTTPS / REST`, adaptador simulado en MVP) para determinar si aplica descuento institucional en 1 boleta y confirma la reserva temporal de 10 minutos sin sobreventa.
  * **`ESC-02` (`CU-06` Procesar y reintentar pago):** `Comprador` inicia o reintenta el pago por `HTTPS` → el sistema invoca a `Pasarela de pago` (`HTTPS / REST`, simulada en MVP) y aplica la máquina de estados (`aprobado`, `rechazado`, `pendiente`).
  * **`ESC-03` (`CU-07` Confirmación tardía de pago):** `Pasarela de pago` notifica aprobación asíncrona (`Webhook / HTTPS`) tras vencer la reserva → si hay cupo, no inició el evento y respeta el tope de 4 boletas, el sistema confirma y dispara emisión (`ESC-04`); de lo contrario, solicita reembolso a `Pasarela de pago` y notifica al `Comprador` vía `Servicio de mensajería`.
  * **`ESC-04` (`CU-08` Emitir y entregar boletas QR):** Tras confirmación aprobada (o gratuita de 0 COP), el sistema entrega en pantalla al `Comprador` (`HTTPS`) las boletas con `CodigoQR` y las envía a través del `Servicio de mensajería` (`SMTP / API HTTPS`, consola o archivo en MVP).
  * **`ESC-05` (`CU-09` Liberar reservas vencidas y cerrar ventas):** Cuando `RELOJ_MODO=controlable`, `Evaluador (Modo Demo)` adelanta el tiempo por `HTTPS` (en operación normal actúa el reloj del sistema), haciendo que el sistema expire reservas de 10 minutos y cierre ventas al llegar la hora de inicio.
  * **`ESC-06` (`CU-10` Cancelar evento cultural):** `Organizador` ordena cancelar el evento por `HTTPS` → el sistema anula reservas vigentes, solicita reembolsos a `Pasarela de pago` por las boletas pagadas y notifica a cada `Comprador` afectado mediante `Servicio de mensajería`.

*(Nota: Los diagramas de secuencia arquitectónicos individuales de `ESC-01` a `ESC-06` en `diagramas/secuencias/` cuentan con su propio seguimiento dentro de la planeación del proyecto.)*

---

## 5. Vistas relacionadas

* **Vista Lógica ([`vistas/01-logica.md`](vistas/01-logica.md) y [`diagramas/01-logica.puml`](diagramas/01-logica.puml)):** Detalla las entidades de dominio (`Organizador`, `Evento`, `Localidad`, `Comprador`, `Reserva`, `Pago`, `Boleta`, `CodigoQR`) y las invariantes que respaldan cada interacción representada en la frontera del contexto.
* **Vista de Procesos / Contenedores ([`vistas/02-procesos.md`](vistas/02-procesos.md) y [`diagramas/02-procesos.puml`](diagramas/02-procesos.puml)):** Abre la caja negra `Taquilla Eventos UCaldas` para mostrar los contenedores en ejecución y almacenes internos que atienden las flechas entrantes y salientes de este diagrama.
* **Vista de Desarrollo ([`vistas/03-desarrollo.md`](vistas/03-desarrollo.md) y [`diagramas/03-desarrollo.puml`](diagramas/03-desarrollo.puml)):** Muestra la organización en Arquitectura Hexagonal (`ADR-001`), detallando los puertos y adaptadores de entrada y salida que materializan la comunicación desacoplada con los actores y sistemas externos de este contexto.
* **Vista Física / Despliegue ([`vistas/04-fisica.md`](vistas/04-fisica.md) y [`diagramas/04-fisica.puml`](diagramas/04-fisica.puml)):** Especifica los nodos de despliegue, la configuración por variables de entorno (`RELOJ_MODO`, `PASARELA_PAGO`, `MENSAJERIA_PROVEEDOR`, `SIA_PROVEEDOR`) y la ubicación de los conectores hacia los sistemas externos o sus simuladores.
* **Escenarios (+1) ([`drivers.md#6-escenarios-1`](drivers.md#6-escenarios-1) y `diagramas/secuencias/`, *planificados*):** Despliegan paso a paso el comportamiento temporal de `ESC-01` a `ESC-06` conectando los participantes de esta vista de contexto con las piezas internas del sistema.
