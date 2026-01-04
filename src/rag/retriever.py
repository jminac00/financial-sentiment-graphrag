"""
Retriever para GraphRAG - Recupera información relevante del grafo.
"""

from typing import List, Dict, Optional
from src.config.settings import settings
from src.graph.neo4j_manager import neo4j_manager
from src.utils.logger import setup_logger

logger = setup_logger(__name__)

# Manual retrieval stays for structured, deterministic queries: get_company_news,
# get_company_summary, get_related_companies, get_top_companies,
# search_news_by_text, get_company_events.
# Prefer GraphRAG (LlamaIndex) when it is more efficient or better;
# otherwise use manual retrieval.
DEFAULT_GRAPH_RAG_TOP_K = settings.LLAMAINDEX_RETRIEVER_TOP_K


class GraphRetriever:
    """Manual retrieval via Cypher for structured queries.

    Use this for deterministic filters and analytics.
    For open-ended questions or semantic retrieval, use GraphRAGRetriever.
    """
    
    def __init__(self):
        """Inicializa el retriever"""
        self.neo4j = neo4j_manager
    
    def get_company_news(
        self,
        ticker: str,
        limit: int = 20,
        sentiment_filter: Optional[str] = None
    ) -> List[Dict]:
        """
        Obtiene noticias de una empresa.
        
        Args:
            ticker: Ticker de la empresa
            sentiment_filter: 'positive', 'negative', 'neutral' o None
            limit: Número máximo de noticias
            
        Returns:
            Lista de noticias con sus datos
        """
        logger.info("[retrieval:manual] Recuperando noticias de %s", ticker)
        
        # Query base
        if sentiment_filter:
            query = """
            MATCH (n:News)-[:MENTIONS]->(c:Company {ticker: $ticker})
            WHERE n.sentiment = $sentiment
            RETURN n.id as id,
                   n.text as text,
                   n.sentiment as sentiment,
                   n.sentiment_score as score,
                   n.processed_date as date
            ORDER BY n.processed_date DESC
            LIMIT $limit
            """
            params = {
                "ticker": ticker.upper(),
                "sentiment": sentiment_filter,
                "limit": limit
            }
        else:
            query = """
            MATCH (n:News)-[:MENTIONS]->(c:Company {ticker: $ticker})
            RETURN n.id as id,
                   n.text as text,
                   n.sentiment as sentiment,
                   n.sentiment_score as score,
                   n.processed_date as date
            ORDER BY n.processed_date DESC
            LIMIT $limit
            """
            params = {
                "ticker": ticker.upper(),
                "limit": limit
            }
        
        results = self.neo4j.execute_query(query, params)
        
        logger.info("[retrieval:manual] Recuperadas %s noticias de %s", len(results), ticker)
        return results
    
    def get_company_summary(self, ticker: str) -> Optional[Dict]:
        """
        Obtiene un resumen de la empresa.
        
        Args:
            ticker: Ticker de la empresa
            
        Returns:
            Diccionario con información de la empresa
        """
        query = """
        MATCH (c:Company {ticker: $ticker})
        OPTIONAL MATCH (n:News)-[:MENTIONS]->(c)
        WITH c, 
             count(n) as total_news,
             avg(n.sentiment_score) as avg_sentiment,
             collect(n.sentiment) as sentiments
        RETURN c.ticker as ticker,
               c.name as name,
               c.sector as sector,
               total_news,
               avg_sentiment,
               sentiments
        """
        
        results = self.neo4j.execute_query(query, {"ticker": ticker.upper()})
        
        if not results:
            logger.warning("[retrieval:manual] Empresa %s no encontrada", ticker)
            return None
        
        data = results[0]
        
        # Calcular distribución de sentimientos
        sentiments = data.get('sentiments', [])
        sentiment_dist = {
            'positive': sentiments.count('positive'),
            'negative': sentiments.count('negative'),
            'neutral': sentiments.count('neutral')
        }
        
        summary = {
            'ticker': data['ticker'],
            'name': data['name'],
            'sector': data.get('sector'),
            'total_news': data['total_news'],
            'avg_sentiment': round(data['avg_sentiment'], 3) if data['avg_sentiment'] else 0.0,
            'sentiment_distribution': sentiment_dist
        }
        
        logger.info(
            "[retrieval:manual] Resumen de %s: %s noticias, sentimiento promedio: %s",
            ticker,
            summary["total_news"],
            summary["avg_sentiment"],
        )
        
        return summary
    
    def get_related_companies(
        self,
        ticker: str,
        limit: int = 5
    ) -> List[Dict]:
        """
        Encuentra empresas relacionadas (co-mencionadas en noticias).
        
        Args:
            ticker: Ticker de la empresa
            limit: Número de empresas relacionadas
            
        Returns:
            Lista de empresas relacionadas
        """
        query = """
        MATCH (c1:Company {ticker: $ticker})<-[:MENTIONS]-(n:News)-[:MENTIONS]->(c2:Company)
        WHERE c1 <> c2
        WITH c2, count(DISTINCT n) as co_mentions
        MATCH (n2:News)-[:MENTIONS]->(c2)
        RETURN c2.ticker as ticker,
               c2.name as name,
               co_mentions,
               avg(n2.sentiment_score) as avg_sentiment,
               count(n2) as total_news
        ORDER BY co_mentions DESC
        LIMIT $limit
        """
        
        results = self.neo4j.execute_query(
            query,
            {"ticker": ticker.upper(), "limit": limit}
        )
        
        logger.info("[retrieval:manual] Encontradas %s empresas relacionadas con %s", len(results), ticker)
        return results
    
    def get_top_companies(
        self,
        sentiment: str,
        limit: int = 10,
        min_mentions: int = 3
    ) -> List[Dict]:
        """
        Obtiene las empresas con mejor/peor sentimiento.
        
        Args:
            sentiment: 'positive' o 'negative'
            limit: Número de empresas
            min_mentions: Mínimo de menciones requeridas
            
        Returns:
            Lista de empresas ordenadas por sentimiento
        """
        if sentiment == 'positive':
            order = "DESC"
        else:
            order = "ASC"
        
        query = f"""
        MATCH (n:News)-[:MENTIONS]->(c:Company)
        WITH c,
             count(n) as mentions,
             avg(n.sentiment_score) as avg_score,
             collect(n.sentiment) as sentiments
        WHERE mentions >= $min_mentions
        RETURN c.ticker as ticker,
               c.name as name,
               mentions,
               avg_score,
               sentiments
        ORDER BY avg_score {order}
        LIMIT $limit
        """
        
        results = self.neo4j.execute_query(
            query,
            {"min_mentions": min_mentions, "limit": limit}
        )
        
        # Calcular distribución
        for result in results:
            sentiments = result.get('sentiments', [])
            result['positive_count'] = sentiments.count('positive')
            result['negative_count'] = sentiments.count('negative')
            result['neutral_count'] = sentiments.count('neutral')
            result['avg_score'] = round(result['avg_score'], 3)
        
        logger.info("[retrieval:manual] Top %s empresas con sentimiento %s", len(results), sentiment)
        return results
    
    def search_news_by_text(
        self,
        search_term: str,
        limit: int = 10
    ) -> List[Dict]:
        """
        Busca noticias que contengan un término.
        
        Args:
            search_term: Término a buscar
            limit: Número máximo de resultados
            
        Returns:
            Lista de noticias
        """
        query = """
        MATCH (n:News)
        WHERE toLower(n.text) CONTAINS toLower($search_term)
        OPTIONAL MATCH (n)-[:MENTIONS]->(c:Company)
        RETURN n.text as text,
               n.sentiment as sentiment,
               n.sentiment_score as score,
               collect(c.ticker) as companies
        LIMIT $limit
        """
        
        results = self.neo4j.execute_query(
            query,
            {"search_term": search_term, "limit": limit}
        )
        
        logger.info(f"Encontradas {len(results)} noticias con término '{search_term}'")
        return results
    
    def get_company_events(
        self,
        ticker: str,
        limit: int = 10
    ) -> List[Dict]:
        """
        Obtiene eventos relacionados con una empresa.
        
        Args:
            ticker: Ticker de la empresa
            limit: Número de eventos
            
        Returns:
            Lista de eventos
        """
        query = """
        MATCH (e:Event)-[:AFFECTS]->(c:Company {ticker: $ticker})
        MATCH (n:News)-[:DESCRIBES]->(e)
        RETURN e.type as type,
               e.description as description,
               e.date as date,
               n.sentiment as sentiment,
               n.text as news_text
        ORDER BY e.date DESC
        LIMIT $limit
        """
        
        results = self.neo4j.execute_query(
            query,
            {"ticker": ticker.upper(), "limit": limit}
        )
        
        logger.info("[retrieval:manual] Encontrados %s eventos para %s", len(results), ticker)
        return results


class LlamaIndexGraphRAGRetriever:
    """LlamaIndex GraphRAG retrieval for open-ended questions.

    Prefer this when semantic context or graph traversal is more effective than a
    direct Cypher query.
    """

    def __init__(self, default_top_k: int = DEFAULT_GRAPH_RAG_TOP_K):
        self.default_top_k = default_top_k

    def query(self, question: str, top_k: Optional[int] = None) -> Dict:
        """Run a GraphRAG query via LlamaIndex."""
        top_k = top_k or self.default_top_k
        logger.info("[retrieval:llamaindex] Querying GraphRAG (top_k=%s)", top_k)
        from src.rag.graph_rag_pipeline import query_graph_rag
        return query_graph_rag(question, top_k=top_k)


# Instancia global
retriever = GraphRetriever()

graph_rag_retriever = LlamaIndexGraphRAGRetriever()