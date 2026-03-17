# Fase 1 — Agente Básico con Selección de Herramientas

## Objetivo del agente

El agente tiene como objetivo procesar preguntas del usuario, seleccionar la herramienta más adecuada para obtener la información o realizar la acción requerida, y entregar una respuesta clara y relevante.

## Entradas del agente

- Pregunta o consulta del usuario (texto)

## Salidas del agente

- Respuesta al usuario en formato de texto
- Posibles recomendaciones o pasos siguientes si la consulta no puede resolverse directamente
- Mensajes de error o notificación si la información solicitada no está disponible

## Herramientas disponibles

| Herramienta | Descripción |
|---|---|
| Base de conocimientos interna | Repositorio local de información del dominio |
| Acceso a buscadores externos | Búsqueda web para información actualizada |
| APIs de datos específicos | Clima, finanzas, noticias, etc. |
| Generador de texto / asistente conversacional | Generación de respuestas en lenguaje natural |

## Flujo del agente

```
Usuario ──► [1. Recepción y análisis] ──► [2. Selección de herramienta] ──► [3. Procesamiento y respuesta] ──► Usuario
```

### Paso 1 — Recepción y análisis
Recibir la pregunta del usuario y analizarla para identificar la intención y los requerimientos de información.

### Paso 2 — Selección de herramienta
Seleccionar la herramienta más adecuada según la naturaleza de la pregunta (base interna, búsqueda externa, API, etc.).

### Paso 3 — Procesamiento y respuesta
Procesar la información obtenida y generar una respuesta coherente que sea devuelta al usuario.
