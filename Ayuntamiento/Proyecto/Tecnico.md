Arquitectura Técnica
Plataforma de Gestión de Expedientes con Asistencia Cognitiva
Fecha: Abril 2026
Objetivo del Documento: Detallar la arquitectura de software y los componentes del sistema, garantizando la escalabilidad multinivel (desde un municipio hasta la comunidad autónoma) y el estricto cumplimiento del Esquema Nacional de Seguridad (ENS).

1. Principio Arquitectónico Central: Sistema Autónomo y Soberano

La plataforma es un gestor de expedientes municipales completo. No actúa como middleware hacia sistemas externos: es el sistema de referencia. Los modelos de IA nunca tienen acceso directo a bases de datos ajenas porque no existen: toda la información vive en nuestra propia base de datos PostgreSQL.

El principio innegociable es la Soberanía del Dato: los expedientes, solicitudes, ordenanzas y registros de audit pertenecen al ayuntamiento y residen en su infraestructura. No hay dependencias de terceros para el funcionamiento del núcleo.

2. Estructura de Capas (Las 3 Capas del Sistema)

Capa 1: Interfaces y Captura (Frontend & Webhooks)

Maneja la entrada de datos brutos y la interfaz de validación humana.

  - APIs de Ingesta (Omnicanalidad): Endpoints seguros (Webhooks) que conectan con los proveedores de WhatsApp Business API, el widget web del portal ciudadano y el motor de Speech-to-Text (Voz).
  - Bandeja de Cuarentena: Base de datos PostgreSQL donde se almacenan las peticiones en estado "Pendiente de Validación".
  - Dashboard del Funcionario: Interfaz React conectada a la BD que permite la validación en lote (Aprobar/Rechazar) con un solo clic.

Capa 2: Motor Cognitivo (El "Cerebro")

Se activa únicamente cuando la Capa 1 envía un evento validado.

  - Orquestador de Agentes: Lógica Python/FastAPI que enruta la petición según el trámite (Urbanismo, Padrón, etc.).
  - Módulo RAG (Retrieval-Augmented Generation): Base de datos vectorial (pgvector sobre PostgreSQL) que almacena semánticamente todas las normativas, ordenanzas y pliegos. Al procesar un expediente, el RAG inyecta el contexto legal exacto en el prompt.
  - LLM Core: Anthropic Claude (claude-sonnet-4-6) vía API para procesamiento de lenguaje natural y redacción de documentos administrativos.
  - Generador de PDF: ReportLab compila el borrador en PDF estructurado almacenado en el registro del expediente.

Capa 3: Registro y Resolución (El "Portafirmas Interno")

El punto donde el expediente se cierra dentro del propio sistema. Sustituye completamente a cualquier gestor externo.

  - Registro de Expedientes: Base de datos PostgreSQL que almacena el ciclo de vida completo (BORRADOR → RESUELTO / RECHAZADO) con número oficial EXP-XXXXXX, trazabilidad y timestamps.
  - Aprobación del Funcionario: El técnico competente revisa el borrador en la interfaz y ejecuta "Aprobar y Resolver". El sistema registra quién aprobó, cuándo y qué normativa se aplicó.
  - Notificación al Ciudadano: El cierre del expediente dispara la notificación al canal de origen del ciudadano (email, WhatsApp, portal web).
  - Portal del Ciudadano: Consulta de estado de expedientes y chatbot de asistencia post-trámite.

3. Flujo Técnico de Ejecución (Secuencia del Expediente)

La unidad de trabajo es el Expediente. Su ciclo completo dentro del sistema:

  1. Trigger: Evento disparado por la validación del funcionario en la Bandeja de Cuarentena.
  2. Process: El Motor Cognitivo recibe los datos estructurados y lanza el RAG contra la normativa municipal.
  3. Generate: El LLM genera la resolución administrativa. El backend compila el resultado en PDF.
  4. Review: El expediente queda en estado BORRADOR en el Registro. El funcionario competente recibe aviso.
  5. Resolve: El funcionario aprueba o rechaza. Si aprueba, el expediente pasa a RESUELTO con número oficial y el ciudadano es notificado.

4. Seguridad y Cumplimiento Normativo (ENS)

  - Política de Cero Retención (Zero-Retention): El Motor Cognitivo no entrena sus modelos con datos de ciudadanos. Los datos personales (PII) se usan exclusivamente durante la inferencia.
  - Control de Acceso Basado en Roles (RBAC): Control estricto de qué funcionario accede a qué bandeja (un técnico de Urbanismo no puede validar peticiones de Servicios Sociales).
  - Trazabilidad Absoluta (Audit Logs): Cada acción queda registrada en logs inmutables: qué IP validó una petición, qué ordenanza se usó en el RAG, quién aprobó el expediente y cuándo.
  - Ausencia de Módulos de Firma Digital Autónoma: El sistema es técnicamente incapaz de firmar resoluciones por sí solo. La aprobación requiere siempre la acción explícita del funcionario competente en la interfaz.
  - Sin Dependencias Externas Críticas: El único servicio externo requerido es la API de Anthropic (LLM). El resto —base de datos, embeddings, PDF— corre en infraestructura propia.

5. Escalabilidad

La arquitectura permite crecer desde un único municipio hasta una comunidad autónoma sin cambios arquitectónicos:

  - Multi-tenant: Cada ayuntamiento tiene su propio schema o instancia PostgreSQL aislada.
  - Ordenanzas por municipio: El módulo RAG indexa normativa específica por municipio y departamento.
  - Despliegue on-premise o cloud: Docker Compose para local, Kubernetes para producción distribuida.
