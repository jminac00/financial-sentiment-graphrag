# 🏗️ Arquitectura Técnica - Financial Sentiment GraphRAG

## Índice

1. [Visión General](#visión-general)
2. [Componentes del Sistema](#componentes-del-sistema)
3. [Flujo de Datos](#flujo-de-datos)
4. [Esquema de Base de Datos](#esquema-de-base-de-datos)
5. [Integración LlamaIndex](#integración-llamaindex)
6. [Sistema de Prompts](#sistema-de-prompts)
7. [Configuración y Variables de Entorno](#configuración-y-variables-de-entorno)
8. [Diagramas de Secuencia](#diagramas-de-secuencia)

---

## Visión General

Financial Sentiment GraphRAG implementa una arquitectura de microservicios containerizados con los siguientes principios:

- **Separación de responsabilidades**: Cada módulo tiene una función específica
- **Inyección de dependencias**: Configuración centralizada en `settings.py`
- **Abstracción de servicios**: Interfaces claras entre componentes
- **Tolerancia a fallos**: Manejo de excepciones y logging exhaustivo

### Diagrama de Arquitectura

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                              CAPA DE PRESENTACIÓN                            │
│  ┌─────────────────┐  ┌─────────────────┐  ┌─────────────────────────────┐  │
│  │   main.py       │  │  CLI Commands   │  │  (Futuro: Web Dashboard)    │  │
│  │   (Entry Point) │  │  (Rich/Click)   │  │  (Streamlit/Dash)           │  │
│  └────────┬────────┘  └────────┬────────┘  └─────────────────────────────┘  │
│           │                    │                                             │
├───────────┴────────────────────┴─────────────────────────────────────────────┤
│                              CAPA DE ORQUESTACIÓN                            │
│  ┌─────────────────────────────────────────────────────────────────────────┐ │
│  │                         QueryEngine                                      │ │
│  │  ┌─────────────┐  ┌─────────────────┐  ┌────────────────────────────┐   │ │
│  │  │ analyze_    │  │ compare_        │  │ get_top_companies()        │   │ │
│  │  │ company()   │  │ companies()     │  │                            │   │ │
│  │  └──────┬──────┘  └────────┬────────┘  └─────────────┬──────────────┘   │ │
│  │         │                  │                         │                   │ │
│  └─────────┼──────────────────┼─────────────────────────┼───────────────────┘ │
│            │                  │                         │                     │
├────────────┼──────────────────┼─────────────────────────┼─────────────────────┤
│            │     CAPA DE PROCESAMIENTO                  │                     │
│  ┌─────────┴─────────────────────────────┐  ┌──────────┴──────────────────┐  │
│  │         GraphRAGPipeline              │  │     ManualRetriever         │  │
│  │  ┌─────────────────────────────────┐  │  │  (Cypher queries)           │  │
│  │  │ retrieve_subgraph()             │  │  └─────────────────────────────┘  │
│  │  │ retrieve_similar_reference()    │  │                                   │
│  │  │ build_context()                 │  │  ┌─────────────────────────────┐  │
│  │  │ _query()                        │  │  │     NewsProcessor           │  │
│  │  └─────────────────────────────────┘  │  │  (Paralelo/Secuencial)      │  │
│  └───────────────────────────────────────┘  └─────────────────────────────┘  │
│                                                                               │
├───────────────────────────────────────────────────────────────────────────────┤
│                              CAPA DE DATOS                                    │
│  ┌─────────────────┐  ┌─────────────────┐  ┌─────────────────────────────┐  │
│  │  FinnhubClient  │  │ DatasetLoader   │  │     Neo4jManager            │  │
│  │  (API externa)  │  │ (CSV local)     │  │  (CRUD + Cypher)            │  │
│  └────────┬────────┘  └────────┬────────┘  └─────────────┬───────────────┘  │
│           │                    │                         │                   │
├───────────┴────────────────────┴─────────────────────────┴───────────────────┤
│                              CAPA DE INFRAESTRUCTURA                         │
│  ┌─────────────────┐  ┌─────────────────┐  ┌─────────────────────────────┐  │
│  │   Finnhub API   │  │    Neo4j DB     │  │       Ollama Server         │  │
│  │   (Cloud)       │  │   (Docker)      │  │       (Docker)              │  │
│  └─────────────────┘  └─────────────────┘  └─────────────────────────────┘  │
└───────────────────────────────────────────────────────────────────────────────┘
```

---

## Componentes del Sistema

### 1. Capa de Presentación

#### main.py
```python
# Punto de entrada principal
# Usa Click para definir comandos CLI
# Delega a comandos específicos en src/cli/commands.py

@cli.command()
def analyze(ticker, days):
    """Analiza el sentimiento de una empresa"""
    analyze_command(ticker, days)
```

#### src/cli/commands.py
```python
# Implementación de comandos
# Usa Rich para output formateado
# Maneja errores y muestra progreso

def analyze_command(ticker: str, days: int):
    result = query_engine.analyze_company(ticker, days_back=days)
    # Formatea y muestra resultado con Rich
```

### 2. Capa de Orquestación

#### src/rag/query_engine.py

El **QueryEngine** es el orquestador principal que coordina:

```python
class QueryEngine:
    def __init__(self):
        self.finnhub = FinnhubClient()
        self.neo4j = Neo4jManager()
        self.extractor = EntityExtractor()
    
    def analyze_company(self, ticker: str, days_back: int) -> Dict:
        """
        Flujo completo de análisis:
        1. Validar ticker con Finnhub
        2. Obtener/actualizar noticias actuales
        3. Recuperar noticias actuales del grafo
        4. Calcular sentimiento ponderado
        5. Generar explicación con LLM
        """
```

### 3. Capa de Procesamiento

#### src/rag/graph_rag_pipeline.py

Pipeline GraphRAG que integra LlamaIndex:

```python
class GraphRAGPipeline:
    def __init__(self):
        # Conecta Neo4j via Neo4jGraphStore
        self.graph_store = Neo4jGraphStore(...)
        
        # Inicializa LLM y Embeddings de Ollama
        self.llm, self.embed_model = get_llamaindex_models()
        
        # Carga índice de noticias de referencia
        self._reference_index = self._load_reference_index()
    
    def retrieve_similar_reference_news(self, news_text: str, top_k: int) -> List[Dict]:
        """Busca noticias de referencia semánticamente similares"""
        retriever = self._reference_index.as_retriever(similarity_top_k=top_k)
        nodes = retriever.retrieve(news_text)
        return self._format_nodes(nodes)
```

#### src/processors/news_processor.py

Procesamiento de noticias con soporte para paralelización:

```python
class NewsProcessor:
    def process_and_save_news(self, news_list, ticker, use_parallel=True):
        if use_parallel:
            with ThreadPoolExecutor(max_workers=settings.NEWS_PROCESSING_WORKERS) as executor:
                futures = {executor.submit(self._process_single_news, ...): idx for ...}
                for future in as_completed(futures):
                    result = future.result()
```

#### src/processors/entity_extractor.py

Extracción de entidades con LLM:

```python
class EntityExtractor:
    def extract(self, text: str) -> Dict:
        """
        Extrae:
        - companies: [{name, ticker, sector}]
        - events: [{type, description}]
        """
        entities = self.ollama.extract_entities(text)
        entities = self._validate_entities(entities)
        entities["companies"] = self._filter_companies_in_text(...)
        return entities
```

### 4. Capa de Datos

#### src/data_sources/finnhub_client.py

Cliente para Finnhub API:

```python
class FinnhubClient:
    def get_company_news(self, ticker: str, days_back: int) -> List[Dict]:
        """Obtiene noticias de Finnhub API"""
        
    def validate_and_resolve_ticker(self, ticker: str) -> Optional[Dict]:
        """Valida y resuelve ticker usando symbol_lookup"""
        
    def get_company_info(self, ticker: str) -> Optional[Dict]:
        """Obtiene perfil de empresa con company_profile2"""
```

#### src/graph/neo4j_manager.py

Gestor de operaciones Neo4j:

```python
class Neo4jManager:
    def create_news(self, text, sentiment, ...) -> str:
        """Crea nodo News y retorna ID"""
        
    def link_news_to_company(self, news_id, company_ticker, context):
        """Crea relación MENTIONS"""
        
    def get_current_news_by_company(self, ticker, days_back, limit) -> List[Dict]:
        """Recupera noticias actuales (is_reference=false)"""
```

### 5. Capa de IA

#### src/llm/ollama_client.py

Cliente para Ollama:

```python
class OllamaClient:
    def extract_entities(self, text: str) -> Dict:
        """Extrae entidades con modelo configurado"""
        
    def analyze_sentiment(self, text: str, context: str = None) -> Dict:
        """Analiza sentimiento, opcionalmente con contexto de referencia"""
        
    def generate_sentiment_explanation(self, ticker, sentiment, ...) -> str:
        """Genera explicación en lenguaje natural"""
```

#### src/llm/llamaindex_llm.py

Inicialización de modelos LlamaIndex:

```python
def get_llamaindex_models(llm_model_type="sentiment"):
    """
    Retorna tupla (llm, embed_model) configurados para Ollama
    """
    llm = Ollama(model=resolved_model, base_url=ollama_host)
    embed_model = OllamaEmbedding(model_name=embedding_model, base_url=ollama_host)
    return llm, embed_model
```

---

## Flujo de Datos

### Flujo 1: Procesamiento de Dataset Inicial

```
┌──────────────┐     ┌──────────────┐     ┌──────────────┐     ┌──────────────┐
│ initial_data │     │  Dataset     │     │   Entity     │     │    Neo4j     │
│    .csv      │────▶│   Loader     │────▶│  Extractor   │────▶│   Manager    │
└──────────────┘     └──────────────┘     └──────────────┘     └──────────────┘
     5,842                                      │                     │
    noticias                                    │                     │
                                                ▼                     ▼
                                         ┌──────────────┐     ┌──────────────┐
                                         │    Ollama    │     │   Neo4j DB   │
                                         │  (entities)  │     │   (grafo)    │
                                         └──────────────┘     └──────────────┘
```

### Flujo 2: Análisis de Empresa (analyze_company)

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                           analyze_company("AAPL")                            │
└─────────────────────────────────────────────────────────────────────────────┘
                                      │
                                      ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│  1. Validar ticker con Finnhub                                               │
│     finnhub.validate_and_resolve_ticker("AAPL")                              │
│     → {"ticker": "AAPL", "name": "Apple Inc."}                               │
└─────────────────────────────────────────────────────────────────────────────┘
                                      │
                                      ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│  2. Obtener noticias de Finnhub (si no en caché)                             │
│     finnhub.fetch_and_process_company_news("AAPL", neo4j, extractor)         │
│     → 23 noticias obtenidas                                                  │
└─────────────────────────────────────────────────────────────────────────────┘
                                      │
                                      ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│  3. Para cada noticia nueva:                                                 │
│     a) Buscar referencia similar                                             │
│        reference_retriever.get_reference_context(news_text)                  │
│        → 3 noticias históricas similares                                     │
│     b) Analizar sentimiento con contexto                                     │
│        ollama.analyze_sentiment(text, context, target_company="AAPL")        │
│        → {"sentiment": "positive", "score": 0.72, "confidence": 0.85}        │
│     c) Extraer entidades                                                     │
│        extractor.extract(text)                                               │
│        → {"companies": [...], "events": [...]}                               │
│     d) Guardar en Neo4j                                                      │
│        neo4j.create_news(...), neo4j.link_news_to_company(...)               │
└─────────────────────────────────────────────────────────────────────────────┘
                                      │
                                      ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│  4. Recuperar todas las noticias actuales de AAPL                            │
│     neo4j.get_current_news_by_company("AAPL", days_back=7)                   │
│     → 23 noticias con sentiment_score y confidence_score                     │
└─────────────────────────────────────────────────────────────────────────────┘
                                      │
                                      ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│  5. Calcular sentimiento global ponderado                                    │
│     _calculate_weighted_sentiment(current_news)                              │
│     → weight = confidence × recency_factor                                   │
│     → global_score = Σ(score × weight) / Σ(weight)                           │
│     → {"global_sentiment": "positive", "score": 0.542, "confidence": 0.823}  │
└─────────────────────────────────────────────────────────────────────────────┘
                                      │
                                      ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│  6. Generar explicación con LLM                                              │
│     ollama.generate_sentiment_explanation(ticker, sentiment, top_news, ...)  │
│     → "El sentimiento de Apple es positivo debido a..."                      │
└─────────────────────────────────────────────────────────────────────────────┘
```

### Flujo 3: Consulta GraphRAG (graph-query)

```
┌──────────────────────────────────────────────────────────────────────────┐
│  query_graph_rag("¿Cuál es el sentimiento sobre Apple?")                  │
└──────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌──────────────────────────────────────────────────────────────────────────┐
│  1. Recuperar subgrafos relevantes (LlamaIndex VectorStoreIndex)          │
│     pipeline.retrieve_subgraph(question, top_k=6)                         │
│     → [NodeWithScore(...), NodeWithScore(...), ...]                       │
└──────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌──────────────────────────────────────────────────────────────────────────┐
│  2. Construir contexto desde nodos                                        │
│     pipeline.build_context(nodes)                                         │
│     → "### Subgrafo 1 (relevancia=0.85)\nContenido: Apple reported..."    │
└──────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌──────────────────────────────────────────────────────────────────────────┐
│  3. Generar respuesta con LLM                                             │
│     llm.complete(GRAPHRAG_QUERY_PROMPT.format(question, context))         │
│     → "Basándome en las noticias del grafo, el sentimiento hacia Apple..."│
└──────────────────────────────────────────────────────────────────────────┘
```

---

## Esquema de Base de Datos

### Nodos

```cypher
// Nodo News - Noticia financiera
(:News {
    id: String,                    // UUID único
    text: String,                  // Texto completo de la noticia
    sentiment: String,             // "positive" | "negative" | "neutral"
    sentiment_score: Float,        // -1.0 a 1.0
    confidence_score: Float,       // 0.0 a 1.0
    source: String,                // "initial_dataset" | "finnhub_*"
    published_date: DateTime,      // Fecha de publicación
    processed_date: DateTime,      // Fecha de procesamiento
    is_reference: Boolean,         // true = dataset profesional
    hash: String                   // MD5 para deduplicación
})

// Nodo Company - Empresa
(:Company {
    ticker: String,                // PRIMARY KEY (ej: "AAPL")
    name: String,                  // "Apple Inc."
    sector: String,                // "technology"
    created_date: DateTime
})

// Nodo Event - Evento financiero
(:Event {
    id: String,                    // UUID
    type: String,                  // "earnings" | "merger" | "layoff" | ...
    description: String,           // Descripción del evento
    date: DateTime
})
```

### Relaciones

```cypher
// Noticia menciona empresa
(News)-[:MENTIONS {context: String}]->(Company)

// Noticia describe evento
(News)-[:DESCRIBES]->(Event)

// Evento afecta empresa
(Event)-[:AFFECTS {impact: String}]->(Company)

// Noticias similares (opcional, para clustering)
(News)-[:SIMILAR_TO {score: Float}]-(News)
```

### Índices y Constraints

```cypher
// Constraints de unicidad
CREATE CONSTRAINT news_id_unique FOR (n:News) REQUIRE n.id IS UNIQUE
CREATE CONSTRAINT company_ticker_unique FOR (c:Company) REQUIRE c.ticker IS UNIQUE
CREATE CONSTRAINT event_id_unique FOR (e:Event) REQUIRE e.id IS UNIQUE

// Índices para búsquedas
CREATE INDEX news_sentiment FOR (n:News) ON (n.sentiment)
CREATE INDEX news_is_reference FOR (n:News) ON (n.is_reference)
CREATE INDEX news_hash FOR (n:News) ON (n.hash)
CREATE INDEX company_sector FOR (c:Company) ON (c.sector)
```

---

## Integración LlamaIndex

### Componentes Usados

| Componente | Versión | Propósito |
|------------|---------|-----------|
| `VectorStoreIndex` | 0.10.13 | Índice de noticias de referencia |
| `Neo4jGraphStore` | 0.2.4 | Conexión a Neo4j |
| `OllamaEmbedding` | 0.1.2 | Generación de embeddings |
| `Ollama` (LLM) | 0.1.3 | Generación de texto |

### Construcción del Índice de Referencia

```python
# scripts/build_reference_index.py

# 1. Configurar embeddings
embed_model = OllamaEmbedding(
    model_name="nomic-embed-text",
    base_url="http://localhost:11434"
)
Settings.embed_model = embed_model

# 2. Obtener noticias de referencia de Neo4j
query = """
MATCH (n:News)-[:MENTIONS]->(c:Company)
WHERE n.is_reference = true
RETURN n.id, n.text, n.sentiment, collect(c.ticker) as companies
"""
reference_news = neo4j_manager.execute_query(query)

# 3. Crear documentos LlamaIndex
documents = []
for news in reference_news:
    doc = Document(
        text=news["text"],
        doc_id=news["id"],
        extra_info={
            "sentiment": news["sentiment"],
            "companies": news["companies"],
            "is_reference": True
        }
    )
    documents.append(doc)

# 4. Construir y persistir índice
index = VectorStoreIndex.from_documents(documents, show_progress=True)
index.storage_context.persist(persist_dir=".cache/app/reference_index")
```

### Uso del Índice

```python
# src/rag/graph_rag_pipeline.py

def retrieve_similar_reference_news(self, news_text: str, top_k: int = 5):
    # Cargar retriever desde índice
    retriever = self._reference_index.as_retriever(similarity_top_k=top_k)
    
    # Buscar noticias similares
    nodes = retriever.retrieve(news_text)
    
    # Formatear resultados
    return [{
        "text": node.node.get_content()[:700],
        "sentiment": node.node.metadata.get("sentiment"),
        "similarity_score": node.score,
        "companies": node.node.metadata.get("companies", [])
    } for node in nodes]
```

---

## Sistema de Prompts

### Ubicación: `src/llm/prompts.py`

### Prompt de Extracción de Entidades

```python
ENTITY_EXTRACTION_PROMPT = """You are a financial information extraction system.

Task: Extract entities from the following financial news text.

Text: "{text}"

Rules (STRICT):
- Extract ONLY information explicitly stated in the text.
- DO NOT infer, assume, or guess.
- Output ONLY valid JSON.

Entities to extract:
1. companies: [{"name": string, "ticker": string|null, "sector": string}]
2. events: [{"type": string, "description": string}]

Return ONLY valid JSON."""
```

### Prompt de Análisis de Sentimiento con Contexto

```python
SENTIMENT_WITH_REFERENCE_CONTEXT_PROMPT = """You are a financial sentiment classification system.

Task: Determine the sentiment FROM THE PERSPECTIVE OF {target_company}.

REFERENCE EXAMPLES (expert-labeled):
{context}

NEWS TO ANALYZE:
"{text}"

IMPORTANT: The same news can have different sentiment for different companies.
Analyze how this specifically affects {target_company}.

OUTPUT FORMAT (MANDATORY):
{{
  "sentiment": "positive"|"negative"|"neutral",
  "score": number (-1.0 to 1.0),
  "confidence": number (0.0 to 1.0),
  "reasoning": string (2-3 sentences)
}}"""
```

### Prompt de Consulta GraphRAG

```python
GRAPHRAG_QUERY_PROMPT = """You are a financial question-answering system.

Task: Answer the QUESTION using the provided CONTEXT.
If context is insufficient, use general knowledge carefully.

QUESTION: {question}

CONTEXT: {context}

Rules:
- Prefer provided context when relevant
- Be concise, factual, direct
- Respond in the same language as the question

ANSWER:"""
```

---

## Configuración y Variables de Entorno

### Archivo: `src/config/settings.py`

```python
class Settings:
    # Entorno
    ENVIRONMENT: str = os.getenv("ENVIRONMENT", "development")
    
    # Neo4j
    NEO4J_URI: str = os.getenv("NEO4J_URI", "bolt://localhost:7687")
    NEO4J_USER: str = os.getenv("NEO4J_USER", "neo4j")
    NEO4J_PASSWORD: str = os.getenv("NEO4J_PASSWORD", "")
    
    # Ollama
    OLLAMA_HOST: str = os.getenv("OLLAMA_HOST", "http://localhost:11434")
    
    # Modelos dinámicos según entorno
    @property
    def OLLAMA_MODEL_SENTIMENT(self) -> str:
        if self.ENVIRONMENT == "production":
            return os.getenv("OLLAMA_MODEL_SENTIMENT_PROD", "llama3.1:8b")
        return os.getenv("OLLAMA_MODEL_SENTIMENT_DEV", "llama3.2:3b")
    
    # LlamaIndex
    LLAMAINDEX_RETRIEVER_TOP_K: int = int(os.getenv("LLAMAINDEX_RETRIEVER_TOP_K", "6"))
    
    # Procesamiento
    NEWS_PROCESSING_WORKERS: int = int(os.getenv("NEWS_PROCESSING_WORKERS", "2"))
    REFERENCE_CONTEXT_ENABLED: bool = os.getenv("REFERENCE_CONTEXT_ENABLED", "true") == "true"
```

### Variables de Entorno Clave

| Variable | Descripción | Default |
|----------|-------------|---------|
| `FINNHUB_API_KEY` | API key de Finnhub | Requerido |
| `NEO4J_PASSWORD` | Contraseña de Neo4j | Requerido |
| `ENVIRONMENT` | development/production | development |
| `NEWS_LOOKBACK_DAYS` | Días hacia atrás | 7 |
| `MAX_NEWS_TO_PROCESS` | Límite de noticias | 20 |
| `REFERENCE_CONTEXT_ENABLED` | Usar contexto de referencia | true |
| `REFERENCE_CONTEXT_TOP_K` | Noticias similares a recuperar | 3 |

---

## Diagramas de Secuencia

### Secuencia: Análisis de Empresa

```
┌─────┐     ┌──────────┐     ┌─────────┐     ┌──────────┐     ┌───────┐
│ CLI │     │QueryEngine│     │ Finnhub │     │NewsProc  │     │ Neo4j │
└──┬──┘     └────┬─────┘     └────┬────┘     └────┬─────┘     └───┬───┘
   │             │                │               │               │
   │ analyze()   │                │               │               │
   │────────────▶│                │               │               │
   │             │                │               │               │
   │             │ validate_ticker│               │               │
   │             │───────────────▶│               │               │
   │             │                │               │               │
   │             │◀───────────────│               │               │
   │             │                │               │               │
   │             │ get_company_news               │               │
   │             │───────────────▶│               │               │
   │             │                │               │               │
   │             │◀───────────────│ [23 noticias] │               │
   │             │                │               │               │
   │             │ process_and_save_news          │               │
   │             │───────────────────────────────▶│               │
   │             │                │               │               │
   │             │                │               │ create_news   │
   │             │                │               │──────────────▶│
   │             │                │               │               │
   │             │                │               │◀──────────────│
   │             │                │               │               │
   │             │◀───────────────────────────────│ [stats]       │
   │             │                │               │               │
   │             │ get_current_news               │               │
   │             │───────────────────────────────────────────────▶│
   │             │                │               │               │
   │             │◀───────────────────────────────────────────────│
   │             │                │               │               │
   │             │ [calcular ponderado]           │               │
   │             │                │               │               │
   │◀────────────│ [resultado]    │               │               │
   │             │                │               │               │
```

---

*Este documento describe la arquitectura a Enero 2025. Actualizaciones futuras pueden modificar componentes.*