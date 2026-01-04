# 🏛️ Arquitectura - Financial Sentiment GraphRAG

Descripción general de la arquitectura del sistema y del flujo GraphRAG.

## 🧭 Visión General

El proyecto combina un grafo de conocimiento en Neo4j con un pipeline GraphRAG
orquestado por LlamaIndex y un LLM local (Ollama) para responder consultas de
sentimiento financiero con contexto histórico apoyado con noticias actuales.

## 🏗️ Diagrama de Alto Nivel

```
Fuentes de datos → Procesadores → Neo4j (Grafo)
                       ↓              ↑
                  LlamaIndex (GraphRAG)
                       ↓
                  Contexto + Prompt
                       ↓
                  LLM (Ollama)
                       ↓
                   Respuesta
```

## 🧩 Componentes Principales

- **Ingesta de datos** (`src/data_sources/`)
  - Carga del dataset inicial y APIs externas.
- **Procesamiento** (`src/processors/`)
  - Extracción de entidades y normalización de sentimiento.
- **Grafo de conocimiento** (`src/graph/`)
  - `Neo4jManager` gestiona conexiones y operaciones Cypher.
- **GraphRAG** (`src/rag/`)
  - `GraphRAGPipeline` usa LlamaIndex + `Neo4jGraphStore`.
  - `ContextBuilder` genera contexto estructurado para análisis.
- **LLM local** (`src/llm/`)
  - Ollama genera respuestas a partir del contexto.
- **Interfaz CLI** (`main.py`, `src/cli/`)
  - Comandos para análisis, comparación y consultas GraphRAG.

## 🔁 Flujo de Datos

1. **Carga y limpieza**: las noticias se cargan desde datasets o APIs.
2. **Extracción de entidades**: se detectan empresas, eventos y relaciones.
3. **Persistencia en Neo4j**: se crean nodos y relaciones para consultas.
4. **Consulta GraphRAG**: el usuario envía una pregunta por CLI.
5. **Recuperación de subgrafos**: LlamaIndex obtiene nodos relevantes.
6. **Construcción de contexto**: se formatea el contenido y metadatos.
7. **Respuesta del LLM**: Ollama genera la respuesta final.

## 🧠 Rol de LlamaIndex

- Orquesta la recuperación semántica sobre Neo4j (`KnowledgeGraphIndex`).
- Traduce la consulta en subgrafos relevantes con `GraphRetriever` interno.
- Proporciona el contexto final para el LLM, reduciendo ruido.

## 🧪 Puntos de Extensión

- **Nuevas fuentes**: añadir loaders en `src/data_sources/`.
- **Más señales**: enriquecer nodos con métricas adicionales en Neo4j.
- **Prompts**: ajustar plantillas en `src/rag/graph_rag_pipeline.py` y `src/llm/prompts.py`.
- **Modelos LLM**: cambiar modelos Ollama mediante `.env`.

## 📚 Recursos Relacionados

- [README](../README.md)
- [Guía de Setup](setup_guide.md)