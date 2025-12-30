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
    "CREATE INDEX company_name IF NOT EXISTS FOR (c:Company) ON (c.name)",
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
        source: $source,
        processed_date: datetime($processed_date)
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
    
    GET_NEWS_BY_COMPANY = """
    MATCH (n:News)-[:MENTIONS]->(c:Company {ticker: $ticker})
    RETURN n
    ORDER BY n.processed_date DESC
    LIMIT $limit
    """
    
    GET_COMPANY_SENTIMENT_HISTORY = """
    MATCH (n:News)-[:MENTIONS]->(c:Company {ticker: $ticker})
    RETURN n.sentiment as sentiment, 
           n.sentiment_score as score, 
           n.processed_date as date,
           n.text as text
    ORDER BY n.processed_date DESC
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
    
    COUNT_ALL_COMPANIES = """
    MATCH (c:Company)
    RETURN count(c) as total
    """
    
    SENTIMENT_DISTRIBUTION = """
    MATCH (n:News)
    RETURN n.sentiment as sentiment, count(n) as count
    ORDER BY count DESC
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
    RETURN c.ticker as ticker,
           c.name as name,
           avg(n.sentiment_score) as avg_sentiment,
           count(n) as total_news
    """
    
    TOP_POSITIVE_COMPANIES = """
    MATCH (n:News)-[:MENTIONS]->(c:Company)
    WHERE n.sentiment = 'positive'
    RETURN c.ticker as ticker,
           c.name as name,
           count(n) as positive_news,
           avg(n.sentiment_score) as avg_score
    ORDER BY avg_score DESC
    LIMIT $limit
    """
    
    TOP_NEGATIVE_COMPANIES = """
    MATCH (n:News)-[:MENTIONS]->(c:Company)
    WHERE n.sentiment = 'negative'
    RETURN c.ticker as ticker,
           c.name as name,
           count(n) as negative_news,
           avg(n.sentiment_score) as avg_score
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


# Propiedades de nodos
class NodeProperties:
    """Define las propiedades de cada tipo de nodo"""
    
    NEWS = [
        "id",              # string (uuid)
        "text",            # string
        "sentiment",       # string ('positive', 'negative', 'neutral')
        "sentiment_score", # float (-1 to 1)
        "source",          # string ('initial_dataset', 'finnhub', etc.)
        "processed_date"   # datetime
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