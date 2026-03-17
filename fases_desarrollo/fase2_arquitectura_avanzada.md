# Fase 2 — Arquitectura Avanzada: RAG, MCP, Memoria y Gestión de Contexto

## Visión general

Partiendo del agente básico de la Fase 1, se amplía su arquitectura para que pueda:

1. Consultar documentación interna (RAG vía MCP)
2. Recordar información del usuario (memoria persistente)
3. Gestionar conversaciones largas (gestión de contexto)

---

## 1. Acceso a documentación interna mediante MCP + RAG

### 1.1 MCP Server — Herramienta de consulta RAG

Se diseña un **MCP Server** que expone una única herramienta: `query_documentation`.

| Campo | Detalle |
|---|---|
| **Nombre** | `query_documentation` |
| **Entrada** | Consulta en lenguaje natural (string) |
| **Conexión interna** | El servidor recibe la consulta, genera su embedding, busca en la base vectorial y devuelve los fragmentos más relevantes |
| **Salida** | Lista de fragmentos de documentación con su texto, fuente y puntuación de relevancia |

### 1.2 El agente como MCP Client

El agente (MCP Client) decide cuándo utilizar la herramienta `query_documentation` durante la conversación:

- Cuando detecta que la pregunta del usuario requiere información específica del dominio interno
- Cuando la respuesta generada sin contexto adicional no alcanza un umbral de confianza suficiente
- Cuando el usuario hace referencia explícita a documentación, manuales o políticas internas

### 1.3 Pipeline RAG

```
Documentos ──► Preprocesamiento ──► Chunking ──► Embeddings ──► Base Vectorial
                                                                      │
Usuario ──► Query ──► Embedding de consulta ──► Búsqueda vectorial ◄──┘
                                                       │
                                            Top-K fragmentos ──► Contexto del LLM ──► Respuesta
```

#### Decisiones de diseño del pipeline

| Etapa | Decisión |
|---|---|
| **Fuentes de documentación** | Definir qué documentos se utilizarán (manuales, FAQs, wikis internas, etc.) |
| **Preprocesamiento** | Limpieza de texto, eliminación de metadatos irrelevantes, normalización de formato |
| **Chunking** | División de documentos en fragmentos (tamaño y solapamiento a definir por el alumno) |
| **Generación de embeddings** | Modelo de embeddings a elegir (ej. OpenAI, Sentence Transformers, Cohere, etc.) |
| **Base vectorial** | Sistema de almacenamiento vectorial a elegir (ej. Pinecone, Chroma, Weaviate, FAISS, etc.) |
| **Top-K** | Número de fragmentos recuperados por consulta (a definir por el alumno) |
| **Inyección en contexto** | Los fragmentos recuperados se añaden al prompt del LLM como contexto antes de generar la respuesta |

---

## 2. Memoria persistente del usuario

El agente debe recordar información relevante del usuario entre conversaciones.

### Decisiones a definir

| Aspecto | Pregunta clave |
|---|---|
| **Qué se guarda** | ¿Qué tipo de información es relevante? (preferencias, datos personales, historial de consultas, etc.) |
| **Cuándo se almacena** | ¿En qué momentos del diálogo se detecta y guarda información? (tras cada turno, al finalizar la conversación, cuando se detecta un dato relevante, etc.) |
| **Cómo se recupera** | ¿Cómo se carga la memoria antes de generar una respuesta? (al inicio de cada sesión, bajo demanda, etc.) |
| **Sistema de almacenamiento** | Base de datos a elegir (ej. Redis, PostgreSQL, MongoDB, SQLite, etc.) |
| **Asociación usuario/sesión** | ¿Cómo se vincula la información almacenada a cada usuario o sesión? (ID de usuario, token de sesión, etc.) |

### Flujo de memoria

```
Inicio de sesión ──► Cargar memoria del usuario
        │
Cada turno de conversación:
        ├──► Detectar información relevante
        ├──► Almacenar en base de datos
        └──► Inyectar memoria recuperada en el contexto del LLM
```

---

## 3. Gestión de contexto para conversaciones largas

Para manejar conversaciones largas sin superar el límite de contexto del modelo.

### Estrategia

| Componente | Descripción |
|---|---|
| **Mensajes recientes** | Se mantiene una ventana de los N mensajes más recientes en el contexto completo |
| **Resumen de mensajes antiguos** | Los mensajes que quedan fuera de la ventana se resumen para reducir su tamaño |
| **Almacenamiento del resumen** | Definir dónde se persiste el resumen (memoria, base de datos, archivo, etc.) |
| **Momento de actualización** | Definir cuándo se recalcula el resumen (cada N turnos, al superar un umbral de tokens, etc.) |

### Flujo de gestión de contexto

```
Conversación en curso
        │
        ├──► ¿Se supera el umbral de tokens?
        │         │
        │        SÍ ──► Resumir mensajes antiguos ──► Almacenar resumen
        │         │
        │        NO ──► Continuar con el contexto actual
        │
        └──► Contexto final = [Resumen] + [Mensajes recientes] + [Memoria usuario] + [Fragmentos RAG]
```

---

## 4. Integración de todos los componentes

### Arquitectura integrada

```
                                    ┌─────────────────────┐
                                    │   MCP Server (RAG)  │
                                    │  query_documentation │
                                    └─────────┬───────────┘
                                              │
┌──────────┐     ┌────────────────────────────┼────────────────────────┐
│          │     │          AGENTE (MCP Client)│                        │
│ Usuario  │◄───►│                             │                        │
│          │     │  ┌──────────────┐  ┌───────┴──────┐  ┌───────────┐ │
└──────────┘     │  │   Gestión    │  │  Selección   │  │  Memoria  │ │
                 │  │ de Contexto  │  │ Herramientas │  │Persistente│ │
                 │  └──────────────┘  └──────────────┘  └───────────┘ │
                 └────────────────────────────────────────────────────┘
```

### Flujo completo por turno

1. El usuario envía un mensaje
2. Se carga la memoria persistente del usuario
3. Se evalúa si es necesario resumir mensajes antiguos (gestión de contexto)
4. Se analiza la intención del usuario
5. Si se requiere documentación interna, se invoca `query_documentation` vía MCP
6. Se construye el contexto final: resumen + mensajes recientes + memoria + fragmentos RAG
7. El LLM genera la respuesta
8. Se detecta y almacena información relevante del usuario en la memoria
9. Se devuelve la respuesta al usuario

---

## Decisiones técnicas pendientes

Todas las siguientes decisiones deben ser tomadas por el alumno:

- Modelo de lenguaje (LLM) a utilizar
- Modelo de embeddings
- Base de datos vectorial
- Base de datos para memoria persistente
- Tamaño de chunks y solapamiento
- Número de fragmentos Top-K
- Tamaño de la ventana de mensajes recientes
- Umbral para activar el resumen de contexto
- Modelo o método para generar resúmenes
- Framework o librería para implementar MCP (Server y Client)
