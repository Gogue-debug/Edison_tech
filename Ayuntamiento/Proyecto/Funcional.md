Diseño Funcional del Software
Plataforma de Gestión de Expedientes con Asistencia Cognitiva
Fecha: Abril 2026
Objetivo del Documento: Definir el flujo de trabajo funcional de la plataforma, detallando la interacción entre los ciudadanos, el motor de IA y los funcionarios públicos, garantizando en todo momento la seguridad jurídica y el cumplimiento del Esquema Nacional de Seguridad (ENS).

1. Visión General: "Gestor de Expedientes con IA Integrada"

La plataforma es un gestor de expedientes municipales completo y autónomo. No depende de ningún software externo (Gestiona, Sedipualba ni ningún otro). Todo el ciclo de vida del expediente —desde la entrada de la solicitud hasta la resolución final— se gestiona íntegramente dentro del sistema.

La IA actúa como "Técnico Virtual Asistente" según la Ley 40/2015: se encarga de la recopilación, el triaje, la consulta normativa y la redacción de borradores. El inicio y el cierre de cada expediente están estrictamente bajo control humano.

2. Arquitectura del Flujo Funcional (Las 4 Fases)

El ciclo de vida de un trámite se divide en cuatro fases secuenciales:

FASE 1: Entrada Omnicanal (Captura de Datos)

El ciudadano puede iniciar un trámite a través de cuatro vías distintas. El objetivo es estructurar la información en un formato de datos limpio antes de cualquier procesamiento.

  - Secretaría Convencional (Humano): El funcionario de ventanilla recibe datos presenciales o de registro electrónico estándar y los introduce en el sistema.
  - Agente de Voz IA: Asistente telefónico 24/7 que comprende la solicitud (NLP), transcribe los datos clave e identifica el trámite.
  - Chatbot IA Web: Asistente integrado en la sede electrónica del ayuntamiento.
  - Chatbot WhatsApp: Canal de comunicación directa para consultas y pre-registros rápidos.

FASE 2: La Barrera de Seguridad (Bandeja de Cuarentena)

Punto de control crítico para ciberseguridad y prevención de "Prompt Injection".

Ninguna solicitud proveniente de los agentes de IA pasa directamente al motor de procesamiento. Las solicitudes aterrizan en una Bandeja de Cuarentena (Pre-registro) donde un funcionario asignado:
  - Visualiza un listado estructurado de peticiones (nombre, trámite, DNI adjunto…).
  - Realiza validación en lote (aprueba o descarta peticiones anómalas).
  - Al validar, dispara el Trigger hacia el Motor Cognitivo.

FASE 3: El Motor Cognitivo (Procesamiento y Redacción)

Una vez validada la solicitud, entra en acción el núcleo de IA:

  - Análisis de Contexto: Recibe el paquete de datos estructurados.
  - Consulta Normativa (RAG): Consulta la base de datos vectorial de ordenanzas municipales para inyectar el contexto legal exacto.
  - Redacción de Borrador: La IA redacta el documento administrativo (concesión, requerimiento de subsanación, informe técnico…).
  - Generación de PDF: El sistema compila el borrador en un PDF estructurado y lo almacena en el registro interno.

El expediente queda en estado BORRADOR, visible para el funcionario competente.

FASE 4: Revisión, Aprobación y Cierre (Portafirmas Interno)

El retorno del control al funcionario — íntegramente dentro del sistema:

  - Revisión Humana: El técnico del departamento (Urbanismo, Padrón, etc.) recibe un aviso, abre el expediente en la plataforma y revisa el borrador redactado por la IA.
  - Aprobación o Rechazo: El funcionario aprueba el borrador ("Aprobar y Resolver") o lo rechaza con motivo. La IA registra la corrección para mejorar iterativamente.
  - Cierre del Expediente: Al aprobar, el expediente pasa a estado RESUELTO con número oficial (EXP-XXXXXX), timestamp y trazabilidad completa en el audit log.
  - Notificación al Ciudadano: El sistema notifica automáticamente la resolución al ciudadano por el canal que usó para iniciar el trámite (email, WhatsApp, portal web).
  - Portal del Ciudadano: El ciudadano consulta el estado de su expediente y puede resolver dudas con el chatbot de asistencia post-trámite.

3. Resumen de Valor Funcional (Argumentario de Venta)

  - Para el Funcionario: Cero interacciones con documentación incompleta. Solo valida entradas y aprueba borradores terminados. Sin necesidad de software externo adicional.
  - Para el Interventor/Secretario: Seguridad jurídica absoluta. La IA no firma ni altera expedientes sin supervisión humana. Audit log inmutable de cada acción.
  - Para el Ciudadano: Atención 24/7, multicanal, resolución en días en lugar de meses, con lenguaje comprensible.
  - Para el Ayuntamiento: Una única plataforma que elimina la dependencia de gestores externos, reduce costes de licencias y centraliza todo el ciclo de vida del expediente.
