"""
Retriever Manual para GraphRAG - Recupera información estructurada del grafo.

Este módulo complementa el GraphRAG pipeline (graph_rag_pipeline.py) con queries
Cypher determinísticas para análisis estructurados, estadísticas y reportes.

USO RECOMENDADO:
- Queries GraphRAG (LlamaIndex): Preguntas abiertas en lenguaje natural
- Retriever Manual: Análisis estructurados, estadísticas, rankings

EJEMPLOS:
- GraphRAG: "¿Cuál es el sentimiento general de Apple últimamente?"
- Manual: retriever.get_company_summary("AAPL")
"""

from typing import List, Dict, Optional

from src.config.settings import settings
from src.graph.neo4j_manager import neo4j_manager
from src.utils.logger import setup_logger

logger = setup_logger(__name__)

DEFAULT_GRAPH_RAG_TOP_K = settings.LLAMAINDEX_RETRIEVER_TOP_K


class ManualRetriever:
    """
    Retriever manual para queries determinísticas sobre Neo4j.
    
    Complementa el GraphRAG pipeline con análisis estructurados que no requieren LLM.
    Útil para dashboards, reportes y consultas que necesitan resultados predecibles.
    """
    
    def __init__(self):
        """Inicializa el retriever con conexión a Neo4j."""
        self.neo4j = neo4j_manager
        logger.info("ManualRetriever inicializado")
    
    def get_company_news(
        self,
        ticker: str,
        limit: int = 20,
        sentiment_filter: Optional[str] = None
    ) -> List[Dict]:
        """
        Obtiene noticias de una empresa.
        
        Args:
            ticker: Ticker de la empresa (ej: AAPL)
            limit: Número máximo de noticias
            sentiment_filter: Filtro opcional: 'positive', 'negative', 'neutral'
            
        Returns:
            Lista de noticias con metadata
        """
        logger.info(
            "[retrieval:manual] Obteniendo noticias de %s (limit=%d, sentiment=%s)",
            ticker, limit, sentiment_filter or "all"
        )
        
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
        
        try:
            results = self.neo4j.execute_query(query, params)
            logger.info(
                "[retrieval:manual] ✓ Recuperadas %d noticias de %s",
                len(results), ticker
            )
            return results
        except Exception as e:
            logger.error(
                "[retrieval:manual] ✗ Error obteniendo noticias de %s: %s",
                ticker, e
            )
            return []
    
    def get_company_summary(self, ticker: str) -> Optional[Dict]:
        """
        Obtiene un resumen estadístico de la empresa.
        
        Args:
            ticker: Ticker de la empresa
            
        Returns:
            Diccionario con estadísticas o None si no existe
        """
        logger.info("[retrieval:manual] Obteniendo resumen de %s", ticker)
        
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
        
        try:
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
                "[retrieval:manual] ✓ Resumen de %s: %d noticias, sentimiento=%.3f",
                ticker,
                summary["total_news"],
                summary["avg_sentiment"],
            )
            
            return summary
            
        except Exception as e:
            logger.error(
                "[retrieval:manual] ✗ Error obteniendo resumen de %s: %s",
                ticker, e
            )
            return None
    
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
            Lista de empresas relacionadas con estadísticas
        """
        logger.info(
            "[retrieval:manual] Buscando empresas relacionadas con %s (limit=%d)",
            ticker, limit
        )
        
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
        
        try:
            results = self.neo4j.execute_query(
                query,
                {"ticker": ticker.upper(), "limit": limit}
            )
            
            logger.info(
                "[retrieval:manual] ✓ Encontradas %d empresas relacionadas con %s",
                len(results), ticker
            )
            
            return results
            
        except Exception as e:
            logger.error(
                "[retrieval:manual] ✗ Error buscando empresas relacionadas: %s", e
            )
            return []
    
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
        logger.info(
            "[retrieval:manual] Obteniendo top %d empresas con sentimiento %s (min_mentions=%d)",
            limit, sentiment, min_mentions
        )
        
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
        
        try:
            results = self.neo4j.execute_query(
                query,
                {"min_mentions": min_mentions, "limit": limit}
            )
            
            # Calcular distribución para cada empresa
            for result in results:
                sentiments = result.get('sentiments', [])
                result['positive_count'] = sentiments.count('positive')
                result['negative_count'] = sentiments.count('negative')
                result['neutral_count'] = sentiments.count('neutral')
                result['avg_score'] = round(result['avg_score'], 3)
            
            logger.info(
                "[retrieval:manual] ✓ Recuperadas %d empresas con sentimiento %s",
                len(results), sentiment
            )
            
            return results
            
        except Exception as e:
            logger.error(
                "[retrieval:manual] ✗ Error obteniendo top empresas: %s", e
            )
            return []
    
    def search_news_by_text(
        self,
        search_term: str,
        limit: int = 10
    ) -> List[Dict]:
        """
        Busca noticias que contengan un término específico.
        
        Args:
            search_term: Término a buscar
            limit: Número máximo de resultados
            
        Returns:
            Lista de noticias que contienen el término
        """
        logger.info(
            "[retrieval:manual] Buscando noticias con término '%s' (limit=%d)",
            search_term, limit
        )
        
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
        
        try:
            results = self.neo4j.execute_query(
                query,
                {"search_term": search_term, "limit": limit}
            )
            
            logger.info(
                "[retrieval:manual] ✓ Encontradas %d noticias con término '%s'",
                len(results), search_term
            )
            
            return results
            
        except Exception as e:
            logger.error(
                "[retrieval:manual] ✗ Error buscando noticias: %s", e
            )
            return []
    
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
            Lista de eventos con detalles
        """
        logger.info(
            "[retrieval:manual] Obteniendo eventos de %s (limit=%d)",
            ticker, limit
        )
        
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
        
        try:
            results = self.neo4j.execute_query(
                query,
                {"ticker": ticker.upper(), "limit": limit}
            )
            
            logger.info(
                "[retrieval:manual] ✓ Encontrados %d eventos para %s",
                len(results), ticker
            )
            
            return results
            
        except Exception as e:
            logger.error(
                "[retrieval:manual] ✗ Error obteniendo eventos: %s", e
            )
            return []
    
    def get_sentiment_trend(
        self,
        ticker: str,
        period_days: int = 30
    ) -> List[Dict]:
        """
        Obtiene la tendencia de sentimiento de una empresa en un período.
        
        Args:
            ticker: Ticker de la empresa
            period_days: Días hacia atrás a analizar
            
        Returns:
            Lista de datos de sentimiento ordenados por fecha
        """
        logger.info(
            "[retrieval:manual] Obteniendo tendencia de sentimiento para %s (%d días)",
            ticker, period_days
        )
        
        query = """
        MATCH (n:News)-[:MENTIONS]->(c:Company {ticker: $ticker})
        WHERE n.processed_date >= datetime() - duration({days: $period_days})
        RETURN n.processed_date as date,
               n.sentiment as sentiment,
               n.sentiment_score as score
        ORDER BY n.processed_date ASC
        """
        
        try:
            results = self.neo4j.execute_query(
                query,
                {"ticker": ticker.upper(), "period_days": period_days}
            )
            
            logger.info(
                "[retrieval:manual] ✓ Recuperados %d puntos de datos para tendencia de %s",
                len(results), ticker
            )
            
            return results
            
        except Exception as e:
            logger.error(
                "[retrieval:manual] ✗ Error obteniendo tendencia: %s", e
            )
            return []


# Instancia global del retriever
retriever = ManualRetriever()