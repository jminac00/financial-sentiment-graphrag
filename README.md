# 📊 Financial Sentiment GraphRAG

**Sistema de Análisis de Sentimiento Financiero basado en GraphRAG**

> Proyecto Final de Sistemas de Información de Gestión y Business Intelligence
> Autor: Javier Miñambres Calvo  
> Licencia: MIT

---

## 📑 Índice

1. [Resumen Ejecutivo](#resumen-ejecutivo)
2. [Descripción del Problema](#descripción-del-problema)
3. [Estado del Arte](#estado-del-arte)
4. [Nuestra Aportación](#nuestra-aportación)
5. [Arquitectura de la Solución](#arquitectura-de-la-solución)
6. [Stack Tecnológico](#stack-tecnológico)
7. [Instalación y Configuración](#instalación-y-configuración)
8. [Casos de Uso](#casos-de-uso)
9. [Análisis de Resultados](#análisis-de-resultados)
10. [Análisis Crítico (DAFO)](#análisis-crítico-dafo)
11. [Consideraciones de Ciberseguridad](#consideraciones-de-ciberseguridad)
12. [Lecciones Aprendidas](#lecciones-aprendidas)
13. [Líneas Futuras](#líneas-futuras)
14. [Referencias](#referencias)

---

## Resumen Ejecutivo

Este proyecto implementa un sistema de análisis de sentimiento financiero que combina **Retrieval-Augmented Generation (RAG)** con **grafos de conocimiento** (GraphRAG) para proporcionar análisis contextualizados del sentimiento en noticias financieras.

El sistema diferencia entre **noticias de referencia** (dataset profesionalmente etiquetado con 5,842 noticias) y **noticias actuales** (obtenidas en tiempo real de APIs financieras), utilizando las primeras como contexto histórico para mejorar la precisión del análisis de las segundas.

**Características principales:**
- ✅ Procesamiento 100% local con LLMs de Ollama (privacidad total)
- ✅ Base de datos de grafos Neo4j para relaciones complejas
- ✅ Orquestación con LlamaIndex para GraphRAG
- ✅ API de Finnhub para noticias en tiempo real
- ✅ CLI interactiva para análisis de empresas
- ✅ Sistema de confianza ponderada por recencia y fiabilidad

---

## Descripción del Problema

### El Reto del Análisis de Sentimiento Financiero

El análisis de sentimiento en el ámbito financiero presenta desafíos únicos que lo diferencian del análisis de sentimiento general:

#### 1. **Ambigüedad Contextual**
Una misma noticia puede tener implicaciones **positivas para una empresa y negativas para otra**. Por ejemplo:
- *"Apple supera a Samsung en ventas de smartphones"* → Positivo para Apple, negativo para Samsung
- *"El precio del petróleo cae un 20%"* → Negativo para petroleras, positivo para aerolíneas

#### 2. **Terminología Especializada**
El lenguaje financiero incluye términos técnicos cuyo sentimiento depende del contexto:
- *"La empresa anuncia un split de acciones 4:1"* → Generalmente positivo, pero requiere conocimiento del dominio
- *"Resultados por debajo de expectativas pero mejorando tendencia"* → Mixto, requiere análisis profundo

#### 3. **Dependencia Temporal**
El impacto de las noticias financieras se degrada con el tiempo:
- Una noticia de hace 1 hora tiene más relevancia que una de hace 1 semana
- Los patrones históricos similares pueden indicar tendencias futuras

#### 4. **Falta de Contexto Histórico**
Los sistemas tradicionales de análisis de sentimiento:
- Analizan cada noticia de forma aislada
- No aprovechan patrones de noticias similares anteriores
- No consideran cómo expertos han valorado situaciones análogas

### El Problema Específico que Resolvemos

**¿Cómo podemos mejorar la precisión del análisis de sentimiento financiero utilizando el conocimiento acumulado de análisis previos de expertos?**

Este proyecto aborda este problema mediante:
1. **Almacenamiento estructurado** de noticias en un grafo de conocimiento
2. **Recuperación semántica** de noticias históricas similares
3. **Uso de contexto de referencia** para guiar el análisis de noticias nuevas
4. **Ponderación por confianza y recencia** para resultados más precisos

---

## Estado del Arte

### Análisis de Sentimiento Tradicional

Los enfoques clásicos de análisis de sentimiento financiero incluyen:

| Enfoque | Descripción | Limitaciones |
|---------|-------------|--------------|
| **Lexicon-based** | Diccionarios de palabras con polaridad predefinida (ej: Loughran-McDonald) | No captura contexto ni ironía |
| **Machine Learning** | Modelos supervisados (SVM, Random Forest) | Requiere datasets etiquetados extensos |
| **Deep Learning** | Redes neuronales (LSTM, BERT) | Alto coste computacional, caja negra |
| **Transformers** | FinBERT, modelos específicos del dominio | Costosos de entrenar, limitados por ventana de contexto |

### Retrieval-Augmented Generation (RAG)

RAG combina recuperación de información con generación de texto:
- **Ventaja**: Permite usar conocimiento externo sin reentrenar el modelo
- **Limitación tradicional**: La recuperación basada solo en vectores pierde relaciones estructuradas

### GraphRAG: La Evolución

GraphRAG extiende RAG incorporando grafos de conocimiento:
- **Microsoft Research (2024)**: Propuso GraphRAG para mejorar consultas sobre documentos complejos
- **LlamaIndex**: Framework que integra grafos con LLMs de forma nativa

### Bases de Datos de Grafos en Finanzas

Neo4j y otras bases de grafos se utilizan en finanzas para:
- Detección de fraude (redes de transacciones)
- Análisis de riesgos (cadenas de suministro)
- **Nuestro caso**: Relaciones entre noticias, empresas y eventos

### Datasets de Referencia

| Dataset | Tamaño | Descripción |
|---------|--------|-------------|
| Financial PhraseBank | 4,840 frases | Noticias finlandesas etiquetadas |
| **Nuestro dataset (Kaggle)** | 5,842 noticias | Combinación de fuentes, etiquetado profesional |
| SemEval-2017 Task 5 | ~1,700 | Titulares financieros con scores |

---

## Nuestra Aportación

### ¿Qué hace único a este proyecto?

#### 1. **Arquitectura Híbrida GraphRAG + Contexto de Referencia**

A diferencia de sistemas RAG tradicionales, nuestro sistema:
- **Diferencia explícitamente** entre noticias de referencia (profesionales) y actuales (API)
- **Usa patrones cross-company**: Una noticia sobre despidos en Microsoft puede ayudar a analizar despidos en Google
- **Pondera por confianza**: Las noticias de referencia tienen `confidence_score = 1.0`, las analizadas por LLM varían según la certeza del modelo

```
┌─────────────────────────────────────────────────────────────┐
│                    FLUJO DE ANÁLISIS                        │
├─────────────────────────────────────────────────────────────┤
│  1. Noticia nueva llega de Finnhub                          │
│                    ↓                                        │
│  2. Búsqueda semántica en noticias de referencia            │
│     (LlamaIndex + VectorStoreIndex)                         │
│                    ↓                                        │
│  3. Recuperación de 3-5 noticias similares                  │
│     (pueden ser de OTRAS empresas)                          │
│                    ↓                                        │
│  4. LLM analiza con contexto de expertos                    │
│     "Los expertos etiquetaron X como positivo porque..."    │
│                    ↓                                        │
│  5. Resultado: sentiment + score + confidence               │
└─────────────────────────────────────────────────────────────┘
```

#### 2. **Procesamiento 100% Local**

- **Sin dependencia de APIs de LLM** (OpenAI, Anthropic, etc.)
- **Privacidad total**: Los datos nunca salen del entorno local
- **Coste cero** en inferencia (solo hardware propio)
- **Modelos configurables**: llama3.2:3b (desarrollo), llama3.1:8b (producción)

#### 3. **Sistema de Confianza Ponderada**

```python
# Fórmula de peso para análisis global
weight = confidence_score * recency_factor
recency_factor = 1 / (1 + days_ago * 0.1)

# Ejemplo:
# Noticia de hoy con confianza 0.9 → weight = 0.9 * 1.0 = 0.90
# Noticia de hace 10 días con confianza 0.9 → weight = 0.9 * 0.5 = 0.45
```

#### 4. **Análisis desde Perspectiva de Empresa Objetivo**

El mismo texto puede tener diferente sentimiento según la empresa:
```python
# La misma noticia, diferentes perspectivas
analyze_sentiment(text="Apple supera a Samsung", target_company="AAPL")  # → Positivo
analyze_sentiment(text="Apple supera a Samsung", target_company="SSNLF") # → Negativo
```

---

## Arquitectura de la Solución

🏗️ **Ver guía completa:** [docs/arquitectura_tecnica.md](docs/arquitectura_tecnica.md)

### Diagrama de Alto Nivel

```
┌──────────────────────────────────────────────────────────────────────┐
│                         FINANCIAL SENTIMENT GRAPHRAG                  │
├──────────────────────────────────────────────────────────────────────┤
│                                                                      │
│   ┌─────────────┐     ┌─────────────┐     ┌─────────────────────┐   │
│   │   FINNHUB   │────▶│   NEWS      │────▶│   ENTITY            │   │
│   │   API       │     │   PROCESSOR │     │   EXTRACTOR         │   │
│   └─────────────┘     └─────────────┘     │   (Ollama LLM)      │   │
│                              │             └─────────────────────┘   │
│                              │                      │                │
│                              ▼                      ▼                │
│   ┌─────────────────────────────────────────────────────────────┐   │
│   │                         NEO4J                                │   │
│   │   ┌─────────┐     ┌─────────────┐     ┌─────────────┐       │   │
│   │   │  News   │────▶│  MENTIONS   │────▶│  Company    │       │   │
│   │   │  Node   │     │  Relation   │     │  Node       │       │   │
│   │   └─────────┘     └─────────────┘     └─────────────┘       │   │
│   │        │                                     ▲               │   │
│   │        │          ┌─────────────┐            │               │   │
│   │        └─────────▶│   Event     │───AFFECTS──┘               │   │
│   │                   │   Node      │                            │   │
│   │                   └─────────────┘                            │   │
│   └─────────────────────────────────────────────────────────────┘   │
│                              │                                       │
│                              ▼                                       │
│   ┌─────────────────────────────────────────────────────────────┐   │
│   │                      LLAMAINDEX                              │   │
│   │   ┌─────────────────┐     ┌─────────────────────────────┐   │   │
│   │   │ VectorStore     │     │ GraphRAG Pipeline           │   │   │
│   │   │ Index           │────▶│ (Retrieval + Generation)    │   │   │
│   │   │ (Embeddings)    │     │                             │   │   │
│   │   └─────────────────┘     └─────────────────────────────┘   │   │
│   └─────────────────────────────────────────────────────────────┘   │
│                              │                                       │
│                              ▼                                       │
│   ┌─────────────────────────────────────────────────────────────┐   │
│   │                      OLLAMA (Local LLM)                      │   │
│   │   ┌─────────────┐  ┌─────────────┐  ┌─────────────────────┐ │   │
│   │   │ llama3.2:3b │  │ mistral:7b  │  │ nomic-embed-text    │ │   │
│   │   │ (entities)  │  │ (sentiment) │  │ (embeddings)        │ │   │
│   │   └─────────────┘  └─────────────┘  └─────────────────────┘ │   │
│   └─────────────────────────────────────────────────────────────┘   │
│                              │                                       │
│                              ▼                                       │
│   ┌─────────────────────────────────────────────────────────────┐   │
│   │                         CLI                                  │   │
│   │   python main.py analyze --ticker AAPL                       │   │
│   │   python main.py compare AAPL MSFT GOOGL                     │   │
│   │   python main.py graph-query "¿Qué opina el mercado de AI?"  │   │
│   └─────────────────────────────────────────────────────────────┘   │
│                                                                      │
└──────────────────────────────────────────────────────────────────────┘
```

### Componentes Principales

| Componente | Ubicación | Descripción |
|------------|-----------|-------------|
| **FinnhubClient** | `src/data_sources/finnhub_client.py` | Obtiene noticias en tiempo real de Finnhub API |
| **InitialDatasetLoader** | `src/data_sources/initial_dataset_loader.py` | Carga el dataset de 5,842 noticias etiquetadas |
| **Neo4jManager** | `src/graph/neo4j_manager.py` | Gestiona operaciones CRUD en Neo4j |
| **EntityExtractor** | `src/processors/entity_extractor.py` | Extrae empresas y eventos usando LLM |
| **NewsProcessor** | `src/processors/news_processor.py` | Procesa noticias con paralelización |
| **GraphRAGPipeline** | `src/rag/graph_rag_pipeline.py` | Pipeline principal de LlamaIndex |
| **ReferenceRetriever** | `src/rag/reference_retriever.py` | Recupera noticias similares de referencia |
| **QueryEngine** | `src/rag/query_engine.py` | Orquestador principal del sistema |
| **OllamaClient** | `src/llm/ollama_client.py` | Cliente para Ollama API local |

### Esquema de la Base de Datos (Neo4j)

```cypher
// Nodos
(:News {
    id: UUID,
    text: String,
    sentiment: "positive"|"negative"|"neutral",
    sentiment_score: Float [-1, 1],
    confidence_score: Float [0, 1],
    source: String,
    published_date: DateTime,
    processed_date: DateTime,
    is_reference: Boolean,
    hash: String  // Para deduplicación
})

(:Company {
    ticker: String,  // PRIMARY KEY
    name: String,
    sector: String,
    created_date: DateTime
})

(:Event {
    id: UUID,
    type: "earnings"|"merger"|"acquisition"|"layoff"|...,
    description: String,
    date: DateTime
})

// Relaciones
(News)-[:MENTIONS {context: String}]->(Company)
(News)-[:DESCRIBES]->(Event)
(Event)-[:AFFECTS {impact: String}]->(Company)
(News)-[:SIMILAR_TO {score: Float}]-(News)
```

---

## Stack Tecnológico

### Lenguajes y Frameworks

| Tecnología | Versión | Propósito |
|------------|---------|-----------|
| **Python** | 3.11+ | Lenguaje principal |
| **LlamaIndex** | 0.10.13 | Orquestación GraphRAG |
| **Neo4j** | 5.16 | Base de datos de grafos |
| **Ollama** | Latest | LLM local |
| **Docker** | Latest | Containerización |

### Modelos de IA

| Modelo | Tamaño | Uso |
|--------|--------|-----|
| **llama3.2:3b** | ~2GB | Desarrollo (rápido) |
| **llama3.1:8b** | ~4.7GB | Producción (preciso) |
| **mistral:7b** | ~4.1GB | Extracción de entidades |
| **nomic-embed-text** | ~300MB | Embeddings semánticos |

### APIs Externas

| API | Uso | Límites (gratuito) |
|-----|-----|-------------------|
| **Finnhub** | Noticias en tiempo real | 60 llamadas/minuto |

### Dependencias Principales

```
llama-index==0.10.13
llama-index-llms-ollama==0.1.3
llama-index-embeddings-ollama==0.1.2
llama-index-graph-stores-neo4j==0.2.4
neo4j==5.16.0
finnhub-python==2.4.20
ollama==0.1.6
pandas==2.1.4
```

---

## Instalación y Configuración

📖 **Ver guía completa:** [docs/manual_usuario.md](docs/manual_usuario.md)

### Requisitos Mínimos

- **CPU**: Ryzen 5 5500U o equivalente
- **RAM**: 8GB (recomendado 16GB)
- **Disco**: 20GB libres
- **GPU**: Opcional (acelera inferencia)
- **OS**: Windows 10/11, Linux, macOS

### Instalación Rápida

```bash
# 1. Clonar repositorio
git clone https://github.com/jminac00/financial-sentiment-graphrag.git
cd financial-sentiment-graphrag

# 2. Configurar variables de entorno
cp .env.example .env
# Editar .env con tu FINNHUB_API_KEY

# 3. Iniciar servicios Docker
docker-compose up -d

# 4. Crear entorno Python
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt

# 5. Descargar modelos LLM
python scripts/download_models.py

# 6. Procesar dataset inicial (puede tardar horas)
python scripts/process_initial_dataset.py

# 7. Construir índice de referencia
python scripts/build_reference_index.py

# 8. Verificar instalación
python main.py analyze --ticker AAPL
```

---

## Casos de Uso

📖 **Ver casos detallados:** [docs/casos_uso.md](docs/casos_uso.md)

### Caso 1: Escenario Optimista 🟢

**Contexto**: Un analista financiero quiere evaluar el sentimiento actual de Apple (AAPL) antes de tomar una decisión de inversión.

```bash
python main.py analyze --ticker AAPL --days 7
```

**Resultado esperado**:
- El sistema recupera noticias recientes de Finnhub
- Compara con noticias históricas similares (ej: lanzamientos de productos anteriores)
- Proporciona un análisis ponderado con explicación del LLM
- Confianza alta (>0.7) debido a noticias coherentes

**Valor añadido**: El analista obtiene no solo el sentimiento, sino el **porqué** basado en patrones históricos.

### Caso 2: Escenario Pesimista 🔴

**Contexto**: Una empresa poco conocida (ticker: XYZZ) no tiene datos en el sistema ni noticias recientes.

```bash
python main.py analyze --ticker XYZZ
```

**Resultado esperado**:
- El sistema intenta validar el ticker con Finnhub
- Si no existe, sugiere alternativas o informa del error
- Si existe pero sin noticias: "No se encontraron noticias en los últimos X días"

**Limitación demostrada**: El sistema depende de la cobertura de Finnhub y la existencia de datos históricos similares.

### Caso 3: Escenario Inverosímil 🟡

**Contexto**: Un usuario pregunta sobre el impacto de una nueva regulación en todo el sector tecnológico.

```bash
python main.py graph-query "¿Cómo afecta la nueva regulación de IA a las empresas tecnológicas?"
```

**Resultado esperado**:
- El sistema busca en el grafo noticias sobre regulación e IA
- Recupera noticias de múltiples empresas del sector
- Genera una respuesta agregada con el LLM
- La calidad depende de si el grafo contiene noticias relevantes

**Observación**: Las consultas muy amplias o sobre temas no cubiertos en el dataset producen respuestas genéricas o "No se encontró información relevante".

---

## Análisis de Resultados

### Métricas de Rendimiento

| Métrica | Valor | Condiciones |
|---------|-------|-------------|
| **Tiempo de análisis por empresa** | 15-60 segundos | Dependiendo del número de noticias |
| **Noticias procesadas/hora** | ~100-200 | Con modelo llama3.2:3b |
| **Precisión estimada** | 70-80% | Basado en comparación con dataset de referencia |

### Limitaciones Identificadas

#### 1. **Dependencia del Dataset de Referencia**
- El sistema es tan bueno como su dataset de entrenamiento
- Noticias sobre temas no cubiertos (ej: criptomonedas) tienen menor precisión

#### 2. **Latencia del LLM Local**
- Sin GPU: 5-15 segundos por inferencia
- Procesamiento secuencial limita throughput

#### 3. **Cobertura de Finnhub**
- Enfocado principalmente en mercado estadounidense
- Empresas pequeñas pueden no tener cobertura

#### 4. **Sesgo del Modelo Base**
- Los modelos Llama/Mistral tienen sesgos inherentes
- El prompt engineering mitiga pero no elimina

### ¿Qué Funciona Bien?

✅ Análisis de empresas grandes (FAANG, S&P500)  
✅ Detección de eventos significativos (earnings, mergers)  
✅ Comparación entre múltiples empresas  
✅ Consultas en lenguaje natural sobre el grafo  

### ¿Qué No Funciona Bien?

❌ Empresas con poca cobertura mediática  
❌ Noticias en idiomas diferentes al inglés  
❌ Análisis en tiempo real (<1 minuto)  
❌ Predicción de movimientos de precio  

---

## Análisis Crítico (DAFO)

📖 **Ver análisis detallado:** [docs/analisis_critico.md](docs/analisis_critico.md)

### Debilidades (Internas)

| Debilidad | Impacto | Mitigación |
|-----------|---------|------------|
| Dependencia de hardware potente | Alto | Modelos más pequeños disponibles |
| Tiempo de procesamiento inicial largo | Medio | Paralelización implementada |
| Dataset limitado a inglés | Alto | Ampliar con datasets multilingües |
| Prompts no optimizados para todos los modelos | Medio | Documentar prompts efectivos |

### Amenazas (Externas)

| Amenaza | Probabilidad | Impacto |
|---------|--------------|---------|
| Cambios en API de Finnhub | Media | Alto |
| Obsolescencia de modelos Ollama | Baja | Medio |
| Nuevas regulaciones de uso de LLM | Media | Medio |

### Fortalezas (Internas)

| Fortaleza | Valor |
|-----------|-------|
| Procesamiento 100% local | Privacidad y coste cero |
| Arquitectura modular | Fácil de extender |
| Código documentado | Mantenibilidad |
| Dataset de referencia de calidad | Base sólida |

### Oportunidades (Externas)

| Oportunidad | Viabilidad |
|-------------|------------|
| Integración con más APIs de noticias | Alta |
| Modelos de razonamiento (o1-like) | Media |
| Expansión a otros dominios (cripto, forex) | Alta |

---

## Consideraciones de Ciberseguridad

### Análisis de Seguridad del Sistema

#### 1. **Gestión de Credenciales**

**Estado actual:**
- API keys almacenadas en `.env` (no versionado)
- Contraseña de Neo4j generada automáticamente en setup
- No hay rotación automática de credenciales

**Riesgos identificados:**
- Exposición accidental de `.env` en commits
- Credenciales en texto plano en disco

**Recomendaciones:**
```python
# Implementar en futuras versiones:
# - Uso de vault (HashiCorp Vault, AWS Secrets Manager)
# - Variables de entorno en contenedor, no en archivo
# - Rotación periódica de API keys
```

#### 2. **Seguridad de Red**

**Estado actual:**
- Neo4j expuesto en localhost:7474, 7687
- Ollama expuesto en localhost:11434
- Sin autenticación adicional más allá de Neo4j

**Riesgos:**
- En entornos compartidos, puertos accesibles
- Sin HTTPS para interfaces web

**Mitigación implementada:**
```yaml
# docker-compose.yml - Solo bind a localhost
ports:
  - "127.0.0.1:7474:7474"
  - "127.0.0.1:7687:7687"
```

#### 3. **Inyección de Prompts**

**Riesgo teórico:**
- Noticias maliciosas podrían intentar manipular respuestas del LLM
- Ataques de prompt injection a través de textos de noticias

**Mitigación:**
- Prompts estructurados con instrucciones claras
- Validación de formato JSON en respuestas
- Límites de longitud en textos procesados

#### 4. **Integridad de Datos**

**Protecciones implementadas:**
- Hash MD5 para deduplicación de noticias
- Constraints en Neo4j para unicidad
- Logs de auditoría de operaciones

**No implementado:**
- Firmas criptográficas de datos
- Backup automático cifrado

#### 5. **Rate Limiting**

**Estado actual:**
```python
# Configurado pero no implementado activamente
FINNHUB_RATE_LIMIT_CALLS = 60
FINNHUB_RATE_LIMIT_PERIOD = 60
```

**Recomendación:** Implementar rate limiting activo para proteger contra:
- Agotamiento de cuotas de API
- Posibles ataques de denegación de servicio

### Nivel de Seguridad: **MEDIO**

El sistema es adecuado para uso personal/académico. Para producción empresarial requeriría:
- [ ] Cifrado de datos en reposo
- [ ] Autenticación de usuarios
- [ ] Auditoría completa
- [ ] Gestión de secretos profesional
- [ ] Pentesting

---

## Lecciones Aprendidas

### Para el Desarrollador

#### 1. **La importancia de la configuración de entorno**
> *"Los problemas más difíciles de debuggear fueron conflictos entre variables de entorno de Docker y la aplicación."*

**Aprendizaje**: Separar claramente configuración de aplicación (`NEO4J_PASSWORD`) de configuración de Docker (`NEO4J_AUTH`).

#### 2. **LLMs locales tienen sus propios desafíos**
> *"Ollama es más lento que APIs cloud, pero la privacidad y el coste cero lo compensan para ciertos casos."*

**Aprendizaje**: Elegir el modelo adecuado para cada tarea:
- Tareas simples → Modelos pequeños (3B)
- Tareas complejas → Modelos grandes (8B+)

#### 3. **El prompt engineering es crucial**
> *"Un buen prompt puede mejorar la precisión en un 20-30% sin cambiar el modelo."*

**Aprendizaje**: Invertir tiempo en:
- Instrucciones claras y específicas
- Ejemplos en el prompt (few-shot)
- Formato de salida estructurado (JSON)

### Para Otros Desarrolladores

#### 1. **GraphRAG no es magia**
El sistema es tan bueno como:
- La calidad del grafo de conocimiento
- La relevancia de los embeddings
- Los prompts del LLM

#### 2. **Neo4j + LlamaIndex requieren compatibilidad de versiones**
Versiones específicas que funcionan juntas:
```
neo4j==5.16.0
llama-index-graph-stores-neo4j==0.2.4
```

#### 3. **El procesamiento inicial es el cuello de botella**
- Procesar 5,842 noticias → Varias horas
- Construir índice vectorial → 10-30 minutos
- Una vez hecho, las consultas son rápidas

---

## Líneas Futuras

### Corto Plazo (1-3 meses)

- [ ] **Reestructurar el grafo**: Mover sentiment a la relación `MENTIONS` para análisis multi-empresa
- [ ] **Implementar alertas automáticas**: Notificaciones cuando sentiment_score sea extremo
- [ ] **Añadir más fuentes de noticias**: Alpha Vantage News, Yahoo Finance
- [ ] **Crear script de backup/restore** para Neo4j

### Medio Plazo (3-6 meses)

- [ ] **Reportes automáticos por email**: Resumen diario del portfolio
- [ ] **Dashboard web**: Interfaz visual con Streamlit o Dash
- [ ] **Modelos de razonamiento**: Integrar modelos tipo o1 cuando estén disponibles en Ollama
- [ ] **Soporte multilingüe**: Noticias en español, alemán, etc.

### Largo Plazo (6-12 meses)

- [ ] **Predicción de tendencias**: Usar patrones históricos para predicciones
- [ ] **Integración con brokers**: Ejecutar trades basados en señales
- [ ] **Expansión a criptomonedas**: Adaptar para mercado crypto
- [ ] **Versión SaaS**: Ofrecer como servicio con API

---

## Referencias

### Artículos Académicos

1. **GraphRAG Paper** (Microsoft Research, 2024) - "From Local to Global: A Graph RAG Approach to Query-Focused Summarization"
2. **FinBERT** - "FinBERT: Financial Sentiment Analysis with Pre-trained Language Models"
3. **Loughran-McDonald Dictionary** - "When Is a Liability Not a Liability? Textual Analysis, Dictionaries, and 10-Ks"
4. **GraphRAG for Financial Sentiment Extraction** - "Combining LLM-Generated Knowledge Graphs with RAG for Financial Sentiment Extraction" - Nanyang Technological University, Singapore

### Documentación Técnica

- [LlamaIndex Documentation](https://docs.llamaindex.ai/)
- [Neo4j Documentation](https://neo4j.com/docs/)
- [Ollama Documentation](https://docs.ollama.com/)
- [Finnhub API Docs](https://finnhub.io/docs/api)

### Dataset

- [Kaggle Financial Sentiment Analysis](https://www.kaggle.com/datasets/sbhatti/financial-sentiment-analysis/data) por SBHATTI

---

## Documentación Adicional

| Documento | Descripción |
|-----------|-------------|
| [Manual de Usuario](docs/manual_usuario.md) | Guía completa de instalación y uso |
| [Arquitectura Técnica](docs/arquitectura_tecnica.md) | Detalles de implementación |
| [Casos de Uso](docs/casos_uso.md) | Escenarios detallados |
| [Análisis Crítico](docs/analisis_critico.md) | DAFO completo y reflexiones |
| [Guía de Setup](docs/setup_guide.md) | Instalación paso a paso |

---

## Licencia

MIT License - Ver [LICENSE](LICENSE)

---

## Autor

**Javier Miñambres Calvo**  
GitHub: [@jminac00](https://github.com/jminac00)

---

*Última actualización: Enero 2025*