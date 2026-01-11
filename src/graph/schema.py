"""
Schema del grafo de conocimiento en Neo4j.
Define nodos, relaciones y constraints.
"""

# Constraints para el grafo
CONSTRAINTS = [
    # Nodos únicos
    "CREATE CONSTRAINT news_id_unique IF NOT EXISTS FOR (n:News) REQUIRE n.id IS UNIQUE",
    "CREATE CONSTRAINT company_ticker_unique IF NOT EXISTS FOR (c:Company) REQUIRE c.ticker IS UNIQUE",
    "CREATE CONSTRAINT event_id_unique IF NOT EXISTS FOR (e:Event) REQUIRE e.id IS UNIQUE",
    
    # Índices para búsquedas
    "CREATE INDEX news_sentiment IF NOT EXISTS FOR (n:News) ON (n.sentiment)",
    "CREATE INDEX news_date IF NOT EXISTS FOR (n:News) ON (n.processed_date)",
    "CREATE INDEX news_published_date IF NOT EXISTS FOR (n:News) ON (n.published_date)",
    "CREATE INDEX news_is_reference IF NOT EXISTS FOR (n:News) ON (n.is_reference)",
    "CREATE INDEX news_source IF NOT EXISTS FOR (n:News) ON (n.source)",
    "CREATE INDEX news_hash IF NOT EXISTS FOR (n:News) ON (n.hash)",
    "CREATE INDEX company_name IF NOT EXISTS FOR (c:Company) ON (c.name)",
    "CREATE INDEX company_ticker IF NOT EXISTS FOR (c:Company) ON (c.ticker)",
    "CREATE INDEX company_sector IF NOT EXISTS FOR (c:Company) ON (c.sector)",
]


# Queries Cypher útiles
class CypherQueries:
    """Colección de queries Cypher comunes"""
    
    # ===== CREACIÓN DE NODOS =====
    
    CREATE_NEWS = """
    CREATE (n:News {
        id: $id,
        text: $text,
        sentiment: $sentiment,
        sentiment_score: $sentiment_score,
        confidence_score: $confidence_score,
        source: $source,
        published_date: datetime($published_date),
        processed_date: datetime($processed_date),
        is_reference: $is_reference,
        hash: $hash
    })
    RETURN n
    """
    
    CREATE_COMPANY = """
    MERGE (c:Company {ticker: $ticker})
    ON CREATE SET 
        c.name = $name,
        c.sector = $sector,
        c.created_date = datetime()
    ON MATCH SET
        c.name = COALESCE($name, c.name),
        c.sector = COALESCE($sector, c.sector)
    RETURN c
    """
    
    CREATE_EVENT = """
    CREATE (e:Event {
        id: $id,
        type: $type,
        description: $description,
        date: datetime()
    })
    RETURN e
    """
    
    # ===== CREACIÓN DE RELACIONES =====
    
    LINK_NEWS_TO_COMPANY = """
    MATCH (n:News {id: $news_id})
    MATCH (c:Company {ticker: $company_ticker})
    MERGE (n)-[r:MENTIONS {context: $context}]->(c)
    RETURN r
    """
    
    LINK_NEWS_TO_EVENT = """
    MATCH (n:News {id: $news_id})
    MATCH (e:Event {id: $event_id})
    MERGE (n)-[r:DESCRIBES]->(e)
    RETURN r
    """
    
    LINK_EVENT_TO_COMPANY = """
    MATCH (e:Event {id: $event_id})
    MATCH (c:Company {ticker: $company_ticker})
    MERGE (e)-[r:AFFECTS {impact: $impact}]->(c)
    RETURN r
    """
    
    LINK_SIMILAR_NEWS = """
    MATCH (n1:News {id: $news_id_1})
    MATCH (n2:News {id: $news_id_2})
    MERGE (n1)-[r:SIMILAR_TO {score: $similarity_score}]-(n2)
    RETURN r
    """
    
    # ===== QUERIES DE BÚSQUEDA =====
    
    GET_NEWS_BY_ID = """
    MATCH (n:News {id: $news_id})
    RETURN n
    """
    
    GET_COMPANY_BY_TICKER = """
    MATCH (c:Company {ticker: $ticker})
    RETURN c
    """

    CHECK_NEWS_EXISTS = """
    MATCH (n:News {hash: $news_hash})
    RETURN count(n) > 0 as exists
    """

    GET_NEWS_ID_BY_HASH = """
    MATCH (n:News {hash: $news_hash})
    RETURN n.id as news_id
    """

    CHECK_NEWS_MENTIONS_COMPANY = """
    MATCH (n:News {id: $news_id})-[:MENTIONS]->(c:Company {ticker: $company_ticker})
    RETURN count(*) > 0 as exists
    """

    GET_COMPANIES_BY_SECTOR = """
    MATCH (c:Company {sector: $sector})
    RETURN c
    ORDER BY c.name ASC
    LIMIT $limit
    """
    
    GET_NEWS_BY_COMPANY = """
    MATCH (n:News)-[:MENTIONS]->(c:Company {ticker: $ticker})
    RETURN n
    ORDER BY n.processed_date DESC
    LIMIT $limit
    """
    
    # Filtrar por tipo de noticia (referencia vs actual)
    GET_REFERENCE_NEWS_BY_COMPANY = """
    MATCH (n:News)-[:MENTIONS]->(c:Company {ticker: $ticker})
    WHERE n.is_reference = true
    RETURN n
    ORDER BY n.processed_date DESC
    LIMIT $limit
    """
    
    GET_CURRENT_NEWS_BY_COMPANY = """
    MATCH (n:News)-[:MENTIONS]->(c:Company {ticker: $ticker})
    WHERE n.is_reference = false
    AND n.published_date >= datetime() - duration({days: $days_back})
    RETURN n
    ORDER BY n.published_date DESC
    LIMIT $limit
    """
    
    GET_COMPANY_SENTIMENT_HISTORY = """
    MATCH (n:News)-[:MENTIONS]->(c:Company {ticker: $ticker})
    RETURN n.sentiment as sentiment, 
           n.sentiment_score as score,
           n.confidence_score as confidence,
           n.published_date as published_date,
           n.processed_date as processed_date,
           n.text as text,
           n.is_reference as is_reference
    ORDER BY n.published_date DESC
    LIMIT $limit
    """
    
    GET_SIMILAR_NEWS = """
    MATCH (n:News {id: $news_id})-[r:SIMILAR_TO]-(similar:News)
    RETURN similar, r.score as similarity_score
    ORDER BY r.score DESC
    LIMIT $limit
    """
    
    GET_COMPANY_EVENTS = """
    MATCH (c:Company {ticker: $ticker})<-[:AFFECTS]-(e:Event)
    RETURN e
    ORDER BY e.date DESC
    LIMIT $limit
    """
    
    # ===== ESTADÍSTICAS =====
    
    COUNT_ALL_NEWS = """
    MATCH (n:News)
    RETURN count(n) as total
    """
    
    COUNT_REFERENCE_NEWS = """
    MATCH (n:News {is_reference: true})
    RETURN count(n) as total
    """
    
    COUNT_CURRENT_NEWS = """
    MATCH (n:News {is_reference: false})
    RETURN count(n) as total
    """
    
    COUNT_ALL_COMPANIES = """
    MATCH (c:Company)
    RETURN count(c) as total
    """
    
    SENTIMENT_DISTRIBUTION = """
    MATCH (n:News)
    RETURN n.sentiment as sentiment, count(n) as count
    ORDER BY count DESC
    """
    
    SENTIMENT_DISTRIBUTION_BY_TYPE = """
    MATCH (n:News)
    RETURN n.is_reference as is_reference,
           n.sentiment as sentiment,
           count(n) as count,
           avg(n.confidence_score) as avg_confidence
    ORDER BY n.is_reference DESC, count DESC
    """
    
    TOP_MENTIONED_COMPANIES = """
    MATCH (n:News)-[:MENTIONS]->(c:Company)
    RETURN c.ticker as ticker, 
           c.name as name, 
           count(n) as mentions
    ORDER BY mentions DESC
    LIMIT $limit
    """
    
    COMPANY_AVERAGE_SENTIMENT = """
    MATCH (n:News)-[:MENTIONS]->(c:Company {ticker: $ticker})
    WHERE n.is_reference = $is_reference
    RETURN c.ticker as ticker,
           c.name as name,
           avg(n.sentiment_score) as avg_sentiment,
           avg(n.confidence_score) as avg_confidence,
           count(n) as total_news
    """
    
    TOP_POSITIVE_COMPANIES = """
    MATCH (n:News)-[:MENTIONS]->(c:Company)
    WHERE n.sentiment = 'positive'
    AND n.is_reference = $is_reference
    RETURN c.ticker as ticker,
           c.name as name,
           count(n) as positive_news,
           avg(n.sentiment_score) as avg_score,
           avg(n.confidence_score) as avg_confidence
    ORDER BY avg_score DESC
    LIMIT $limit
    """
    
    TOP_NEGATIVE_COMPANIES = """
    MATCH (n:News)-[:MENTIONS]->(c:Company)
    WHERE n.sentiment = 'negative'
    AND n.is_reference = $is_reference
    RETURN c.ticker as ticker,
           c.name as name,
           count(n) as negative_news,
           avg(n.sentiment_score) as avg_score,
           avg(n.confidence_score) as avg_confidence
    ORDER BY avg_score ASC
    LIMIT $limit
    """
    
    # ===== UTILIDADES =====
    
    DELETE_ALL = """
    MATCH (n)
    DETACH DELETE n
    """
    
    GET_GRAPH_STATS = """
    MATCH (n)
    RETURN labels(n) as label, count(n) as count
    ORDER BY count DESC
    """
    
    # Migración - Marcar noticias existentes como referencia
    MIGRATE_MARK_AS_REFERENCE = """
    MATCH (n:News)
    WHERE n.source = 'initial_dataset'
    AND n.is_reference IS NULL
    SET n.is_reference = true,
        n.published_date = datetime('2023-01-01T00:00:00Z')
    RETURN count(n) as migrated_count
    """


# Propiedades de nodos
class NodeProperties:
    """Define las propiedades de cada tipo de nodo"""
    
    NEWS = [
        "id",                  # string (uuid)
        "text",                # string
        "sentiment",           # string ('positive', 'negative', 'neutral')
        "sentiment_score",     # float (-1 to 1)
        "confidence_score",    # float (0 to 1) - NUEVO
        "source",              # string ('initial_dataset', 'finnhub', etc.)
        "published_date",      # datetime - Fecha real de publicación
        "processed_date",      # datetime - Fecha de procesamiento
        "is_reference",        # boolean - Es noticia de referencia profesional?
        "hash"                 # string - Hash único para deduplicación
    ]
    
    COMPANY = [
        "ticker",          # string (primary key)
        "name",            # string
        "sector",          # string (optional)
        "created_date"     # datetime
    ]
    
    EVENT = [
        "id",              # string (uuid)
        "type",            # string (earnings, merger, etc.)
        "description",     # string
        "date"             # datetime
    ]


# Tipos de relaciones
class RelationshipTypes:
    """Define los tipos de relaciones en el grafo"""
    
    MENTIONS = "MENTIONS"           # News -> Company
    DESCRIBES = "DESCRIBES"         # News -> Event
    AFFECTS = "AFFECTS"            # Event -> Company
    SIMILAR_TO = "SIMILAR_TO"      # News -> News


# Propiedades de relaciones
class RelationshipProperties:
    """Define las propiedades de cada tipo de relación"""
    
    MENTIONS = [
        "context"          # string (contexto de la mención)
    ]
    
    AFFECTS = [
        "impact"           # string ('positive', 'negative', 'neutral')
    ]
    
    SIMILAR_TO = [
        "score"            # float (0 to 1, similarity score)
    ]