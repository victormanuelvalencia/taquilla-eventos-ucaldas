# ADR-001: Adopción de Arquitectura Hexagonal (Puertos y Adaptadores)

- **Estado:** Aceptado
- **Fecha:** 27/11/2026 *(aceptado el 01/12/2026)*
- **Drivers asociados:** RT-01, RT-02, RT-05, RT-06, RN-02, PA-01, PA-05, EAC-02, RI-01, RI-04, RI-05

## Contexto

El sistema debe aislar por completo el núcleo de negocio (entidades y casos de uso de boletería) de frameworks web, bases de datos y proveedores externos (`RT-01`), soportar dos interfaces web sobre el mismo núcleo (`RT-06`), intercambiar pasarela de pago y servicio de mensajería sin tocar archivos del núcleo en Git (`RT-02`, `EAC-02`), inyectar el tiempo como puerto (`RT-05`) y entregarse como MVP funcional en dos iteraciones de una semana (`RN-02`, `RI-04`). `RT-01` exige comparar explícitamente **Arquitectura Hexagonal** frente a **Clean Architecture**.

## Opciones consideradas

| Criterio (Driver) | Opción 1: Arquitectura Hexagonal (Puertos y Adaptadores) | Opción 2: Clean Architecture (anillos concéntricos) |
|---|---|---|
| **Aislamiento del núcleo (`RT-01`, `PA-01`)** | Alto: el núcleo define puertos de entrada (casos de uso) y puertos de salida (repositorios, `PasarelaPago`, `ServicioMensajeria`, `ServicioSIA`, `Reloj`). | Alto: regla de dependencia estricta desde frameworks hacia entidades y casos de uso. |
| **Intercambio de proveedores (`RT-02`, `EAC-02`)** | Directo: cada proveedor o interfaz web es un adaptador simétrico conectado a un puerto específico. | Directo, pero introduce capas intermedias adicionales (*Interface Adapters*, *Presenters*, *Controllers*, *Input/Output Boundaries*) que aumentan el número de artefactos por caso de uso. |
| **Claridad para 2 interfaces web (`RT-06`)** | Alta: Web Organizador, Web Comprador y Receptor de confirmación de pago se modelan como adaptadores de entrada (*driving*) sobre los mismos puertos de entrada. | Alta, aunque suele requerir *Presenters* y *ViewModels* separados por canal. |
| **Velocidad en 2 iteraciones (`RN-02`, `RI-04`)** | Superior: menos ceremonia y menos clases de traducción, reduciendo fricción en *sub-issues* ≤ 4 h. | Menor: mayor *boilerplate* y curva de sincronización para un equipo de 4 personas en dos semanas. |
| **Riesgo de acoplamiento accidental (`RI-01`)** | Bajo si se prohíben importaciones desde `backend/src/core/` hacia `backend/src/adapters/` o librerías de infraestructura en revisión de PR y linter. | Bajo con la misma disciplina de revisión de dependencias. |

## Decisión

Se adopta **Arquitectura Hexagonal (Puertos y Adaptadores)** con estructura modular estricta:

- `backend/src/core/domain/`: entidades, enumeraciones y objetos de valor puros (`Organizador`, `Evento`, `EstadoEvento`, `Localidad`, `Comprador`, `EstadoVinculacionSIA`, `Reserva`, `EstadoReserva`, `Pago`, `EstadoPago`, `Boleta`, `CodigoQR` y excepciones de dominio) con reglas de negocio (`RN-01`) y cero dependencias externas.
- `backend/src/core/ports/in_/`: interfaces de casos de uso con `typing.Protocol` (`RegistrarEventoPort` a `CancelarEventoPort` para `CU-01` a `CU-10`).
- `backend/src/core/ports/out/`: interfaces de salida (`RepositorioEventos`, `RepositorioReservas`, `RepositorioPagos`, `RepositorioBoletas`, `GestorTransacciones`, `PasarelaPago`, `ServicioMensajeria`, `ServicioSIA`, `Reloj`, `GeneradorCodigoSeguro`, `GeneradorQR`).
- `backend/src/core/application/`: implementación de los casos de uso orquestando exclusivamente entidades, puertos de salida y (cuando un caso de uso delega en otro, como `CU-04`→`CU-05` o `CU-06`/`CU-07`→`CU-08`) puertos de entrada.
- `backend/src/adapters/in_/`: adaptadores de entrada en `http/` (`AdaptadorWebComprador`, `AdaptadorWebOrganizador`, `ReceptorConfirmacionPago`, `AdaptadorDemoReloj`) y `scheduler/` (`PlanificadorExpiracion`).
- `backend/src/adapters/out/`: adaptadores de salida organizados por responsabilidad (`persistence/`, `payments/`, `messaging/`, `sia/`, `clock/`, `qr/`).
- `backend/src/config/`: punto de composición (*Composition Root* en `bootstrap.py`) que lee variables de entorno (`.env`) e inyecta los adaptadores concretos al núcleo.

## Consecuencias

- **Positivas:** Mapeo 1 a 1 con los puertos exigidos en `vision.md` (`Reloj`, `PasarelaPago`, `ServicioMensajeria`, `ServicioSIA`); menor sobrecarga estructural para cumplir el cronograma de dos iteraciones (`RI-04`); validación determinista del núcleo en `validacion.md` usando adaptadores simulados y datos de demostración (`SUP-05`).
- **Negativas / Trade-offs:** Exige mapear explícitamente modelos de BD y DTOs HTTP en los adaptadores para no filtrar detalles de infraestructura al dominio; requiere disciplina en PRs para evitar que lógica de negocio se escape a los adaptadores web.
- **Verificación:** Contratos de `import-linter` definidos en `backend/pyproject.toml` que impiden cualquier importación desde `src.core` hacia `adapters/`, `config/` o librerías externas (`fastapi`, `uvicorn`, `pydantic`, `starlette`, `psycopg`, `qrcode`, `dotenv`, `anyio`), así como el aislamiento interno (`domain` sin importar `ports`/`application` y `ports` sin importar `application`), verificados junto con la inspección en cada Pull Request (`RI-01`).