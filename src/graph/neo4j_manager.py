"""
Gestor de conexión y operaciones con Neo4j.
"""

import uuid
from datetime import datetime
from typing import List, Dict, Optional, Any, cast, LiteralString
from neo4j import GraphDatabase, Driver, Session
from src.config.settings import settings
from src.graph.schema import CONSTRAINTS, CypherQueries
from src.utils.logger import setup_logger

logger = setup_logger(__name__)


class Neo4jManager:
    """Gestor de operaciones con Neo4j"""
    
    def __init__(
        self,
        uri: Optional[str] = None,
        user: Optional[str] = None,
        password: Optional[str] = None,
        database: Optional[str] = None
    ):
        """
        Inicializa la conexión con Neo4j.
        
        Args:
            uri: URI de Neo4j (usa settings si no se especifica)
            user: Usuario (usa settings si no se especifica)
            password: Contraseña (usa settings si no se especifica)
            database: Base de datos (usa settings si no se especifica)
        """
        self.uri = uri or settings.NEO4J_URI
        self.user = user or settings.NEO4J_USER
        self.password = password or settings.NEO4J_PASSWORD
        self.database = database or settings.NEO4J_DATABASE
        
        self.driver: Optional[Driver] = None
        self._connect()
    
    def _connect(self):
        """Establece la conexión con Neo4j"""
        try:
            self.driver = GraphDatabase.driver(
                self.uri,
                auth=(self.user, self.password)
            )
            
            # Verificar conexión
            self.driver.verify_connectivity()
            logger.info(f"✓ Conectado a Neo4j en {self.uri}")
            
        except Exception as e:
            logger.error(f"✗ Error conectando a Neo4j: {e}")
            raise
    
    def close(self):
        """Cierra la conexión"""
        if self.driver:
            self.driver.close()
            logger.info("Conexión a Neo4j cerrada")
    
    def create_constraints(self):
        """Crea los constraints e índices del schema"""
        logger.info("Creando constraints e índices...")
        
        if self.driver is None:
            raise RuntimeError("Driver de Neo4j no inicializado")
        
        with self.driver.session(database=self.database) as session:
            for constraint in CONSTRAINTS:
                try:
                    session.run(cast(LiteralString, constraint))
                    logger.debug(f"Constraint creado: {constraint[:50]}...")
                except Exception as e:
                    logger.warning(f"Error creando constraint: {e}")
        
        logger.info("✓ Constraints e índices configurados")
    
    def execute_query(
        self,
        query: str,
        parameters: Optional[Dict] = None
    ) -> List[Dict]:
        """
        Ejecuta una query de lectura.
        
        Args:
            query: Query Cypher
            parameters: Parámetros de la query
            
        Returns:
            Lista de resultados
        """
        parameters = parameters or {}
        
        if self.driver is None:
            raise RuntimeError("Driver de Neo4j no inicializado")
        
        with self.driver.session(database=self.database) as session:
            result = session.run(cast(LiteralString, query), parameters)
            return [record.data() for record in result]
    
    def execute_write(
        self,
        query: str,
        parameters: Optional[Dict] = None
    ) -> List[Dict]:
        """
        Ejecuta una query de escritura.
        
        Args:
            query: Query Cypher
            parameters: Parámetros de la query
            
        Returns:
            Lista de resultados
        """
        parameters = parameters or {}
        
        if self.driver is None:
            raise RuntimeError("Driver de Neo4j no inicializado")
        
        with self.driver.session(database=self.database) as session:
            result = session.write_transaction(
                lambda tx: list(tx.run(cast(LiteralString, query), parameters))
            )
            return [record.data() for record in result]
    
    # ===== OPERACIONES CON NOTICIAS =====
    
    def create_news(
        self,
        text: str,
        sentiment: str,
        sentiment_score: float,
        confidence_score: float,
        source: str = "initial_dataset",
        published_date: Optional[str] = None,
        is_reference: bool = True,
        news_hash: Optional[str] = None
    ) -> str:
        """
        Crea un nodo de noticia.

        Args:
            text: Texto de la noticia
            sentiment: Sentimiento ('positive', 'negative', 'neutral')
            sentiment_score: Score de -1 a 1
            confidence_score: Confianza del LLM de 0 a 1
            source: Fuente de la noticia
            published_date: Fecha de publicación (ISO format) o None para usar fecha genérica
            is_reference: Es noticia de referencia profesional?
            news_hash: Hash único para deduplicación (opcional)

        Returns:
            ID del nodo creado
        """
        news_id = str(uuid.uuid4())

        # Si no hay published_date, usar fecha genérica para referencia
        if published_date is None:
            if is_reference:
                published_date = "2023-01-01T00:00:00Z"
            else:
                published_date = datetime.now().isoformat()

        # Si no hay hash, generar uno por defecto basado en el ID
        if news_hash is None:
            news_hash = news_id

        parameters = {
            "id": news_id,
            "text": text,
            "sentiment": sentiment,
            "sentiment_score": sentiment_score,
            "confidence_score": confidence_score,
            "source": source,
            "published_date": published_date,
            "processed_date": datetime.now().isoformat(),
            "is_reference": is_reference,
            "hash": news_hash
        }

        self.execute_write(CypherQueries.CREATE_NEWS, parameters)
        logger.debug(f"Noticia creada: {news_id} (ref={is_reference}, conf={confidence_score:.2f})")
        
        return news_id
    
    def get_news_by_id(self, news_id: str) -> Optional[Dict]:
        """Obtiene una noticia por ID"""
        result = self.execute_query(
            CypherQueries.GET_NEWS_BY_ID,
            {"news_id": news_id}
        )
        return result[0].get("n") if result else None
    
    def get_reference_news_by_company(
        self,
        ticker: str,
        limit: int = 50
    ) -> List[Dict]:
        """
        Obtiene noticias de REFERENCIA de una empresa.
        
        Args:
            ticker: Ticker de la empresa
            limit: Número máximo de noticias
            
        Returns:
            Lista de noticias de referencia (profesionales)
        """
        return self.execute_query(
            CypherQueries.GET_REFERENCE_NEWS_BY_COMPANY,
            {"ticker": ticker.upper(), "limit": limit}
        )
    
    def get_current_news_by_company(
        self,
        ticker: str,
        days_back: int = 7,
        limit: int = 50
    ) -> List[Dict]:
        """
        Obtiene noticias ACTUALES de una empresa.
        
        Args:
            ticker: Ticker de la empresa
            days_back: Días hacia atrás desde hoy
            limit: Número máximo de noticias
            
        Returns:
            Lista de noticias actuales (de APIs)
        """
        return self.execute_query(
            CypherQueries.GET_CURRENT_NEWS_BY_COMPANY,
            {"ticker": ticker.upper(), "days_back": days_back, "limit": limit}
        )
    
    # ===== OPERACIONES CON EMPRESAS =====
    
    def create_company(
        self,
        ticker: str,
        name: str,
        sector: Optional[str] = None
    ) -> Dict:
        """
        Crea o actualiza una empresa.
        
        Args:
            ticker: Ticker de la empresa (ej: AAPL)
            name: Nombre de la empresa
            sector: Sector (opcional)
            
        Returns:
            Diccionario con datos de la empresa
        """
        parameters = {
            "ticker": ticker.upper(),
            "name": name,
            "sector": sector
        }
        
        result = self.execute_write(CypherQueries.CREATE_COMPANY, parameters)
        logger.debug(f"Empresa creada/actualizada: {ticker}")
        
        return cast(Dict[str, Any], result[0].get("c") or {})
    
    def get_company_by_ticker(self, ticker: str) -> Optional[Dict]:
        """Obtiene una empresa por ticker"""
        result = self.execute_query(
            CypherQueries.GET_COMPANY_BY_TICKER,
            {"ticker": ticker.upper()}
        )
        return result[0].get("c") if result else None
    
    # ===== OPERACIONES CON EVENTOS =====
    
    def create_event(
        self,
        event_type: str,
        description: str
    ) -> str:
        """
        Crea un evento.
        
        Args:
            event_type: Tipo de evento
            description: Descripción
            
        Returns:
            ID del evento
        """
        event_id = str(uuid.uuid4())
        
        parameters = {
            "id": event_id,
            "type": event_type,
            "description": description
        }
        
        self.execute_write(CypherQueries.CREATE_EVENT, parameters)
        logger.debug(f"Evento creado: {event_id}")
        
        return event_id
    
    # ===== OPERACIONES CON RELACIONES =====
    
    def link_news_to_company(
        self,
        news_id: str,
        company_ticker: str,
        context: str = ""
    ):
        """
        Crea una relación MENTIONS entre noticia y empresa.
        
        Args:
            news_id: ID de la noticia
            company_ticker: Ticker de la empresa
            context: Contexto de la mención
        """
        parameters = {
            "news_id": news_id,
            "company_ticker": company_ticker.upper(),
            "context": context
        }
        
        self.execute_write(CypherQueries.LINK_NEWS_TO_COMPANY, parameters)
        logger.debug(f"Noticia {news_id} vinculada a {company_ticker}")
    
    def link_news_to_event(self, news_id: str, event_id: str):
        """Crea una relación DESCRIBES entre noticia y evento"""
        parameters = {
            "news_id": news_id,
            "event_id": event_id
        }
        
        self.execute_write(CypherQueries.LINK_NEWS_TO_EVENT, parameters)
        logger.debug(f"Noticia {news_id} vinculada a evento {event_id}")
    
    def link_event_to_company(
        self,
        event_id: str,
        company_ticker: str,
        impact: str = "neutral"
    ):
        """Crea una relación AFFECTS entre evento y empresa"""
        parameters = {
            "event_id": event_id,
            "company_ticker": company_ticker.upper(),
            "impact": impact
        }
        
        self.execute_write(CypherQueries.LINK_EVENT_TO_COMPANY, parameters)
    
    # ===== QUERIES DE ANÁLISIS =====
    
    def get_company_news(
        self,
        ticker: str,
        limit: int = 10
    ) -> List[Dict]:
        """
        Obtiene noticias de una empresa (todas).
        
        Args:
            ticker: Ticker de la empresa
            limit: Número máximo de noticias
            
        Returns:
            Lista de noticias
        """
        result = self.execute_query(
            CypherQueries.GET_NEWS_BY_COMPANY,
            {"ticker": ticker.upper(), "limit": limit}
        )
        return [cast(Dict[str, Any], (r.get("n") or {})) for r in result]
    
    def get_company_sentiment_history(
        self,
        ticker: str,
        limit: int = 50
    ) -> List[Dict]:
        """
        Obtiene el histórico de sentimientos de una empresa.
        
        Args:
            ticker: Ticker de la empresa
            limit: Número de registros
            
        Returns:
            Lista con histórico de sentimientos
        """
        return self.execute_query(
            CypherQueries.GET_COMPANY_SENTIMENT_HISTORY,
            {"ticker": ticker.upper(), "limit": limit}
        )
    
    def get_company_avg_sentiment(
        self,
        ticker: str,
        is_reference: Optional[bool] = None
    ) -> Optional[Dict]:
        """
        Obtiene el sentimiento promedio de una empresa.
        
        Args:
            ticker: Ticker de la empresa
            is_reference: Filtrar por tipo (None = ambos, True = referencia, False = actuales)
            
        Returns:
            Diccionario con promedios
        """
        if is_reference is None:
            # Calcular promedio de todos
            query = """
            MATCH (n:News)-[:MENTIONS]->(c:Company {ticker: $ticker})
            RETURN c.ticker as ticker,
                   c.name as name,
                   avg(n.sentiment_score) as avg_sentiment,
                   avg(n.confidence_score) as avg_confidence,
                   count(n) as total_news
            """
            params = {"ticker": ticker.upper()}
        else:
            # Filtrar por tipo
            params = {"ticker": ticker.upper(), "is_reference": is_reference}
            query = CypherQueries.COMPANY_AVERAGE_SENTIMENT
        
        result = self.execute_query(query, params)
        return result[0] if result else None
    
    def get_top_positive_companies(
        self,
        limit: int = 10,
        is_reference: bool = False
    ) -> List[Dict]:
        """Obtiene las empresas con mejor sentimiento"""
        return self.execute_query(
            CypherQueries.TOP_POSITIVE_COMPANIES,
            {"limit": limit, "is_reference": is_reference}
        )
    
    def get_top_negative_companies(
        self,
        limit: int = 10,
        is_reference: bool = False
    ) -> List[Dict]:
        """Obtiene las empresas con peor sentimiento"""
        return self.execute_query(
            CypherQueries.TOP_NEGATIVE_COMPANIES,
            {"limit": limit, "is_reference": is_reference}
        )
    
    # ===== ESTADÍSTICAS =====
    
    def get_stats(self) -> Dict:
        """
        Obtiene estadísticas del grafo.
        
        Returns:
            Diccionario con estadísticas
        """
        stats = {}
        
        # Total de noticias
        result = self.execute_query(CypherQueries.COUNT_ALL_NEWS)
        stats['total_news'] = result[0]['total'] if result else 0
        
        # Noticias de referencia
        result = self.execute_query(CypherQueries.COUNT_REFERENCE_NEWS)
        stats['reference_news'] = result[0]['total'] if result else 0
        
        # Noticias actuales
        result = self.execute_query(CypherQueries.COUNT_CURRENT_NEWS)
        stats['current_news'] = result[0]['total'] if result else 0
        
        # Total de empresas
        result = self.execute_query(CypherQueries.COUNT_ALL_COMPANIES)
        stats['total_companies'] = result[0]['total'] if result else 0
        
        # Distribución de sentimientos por tipo
        result = self.execute_query(CypherQueries.SENTIMENT_DISTRIBUTION_BY_TYPE)
        stats['sentiment_by_type'] = result
        
        # Top empresas mencionadas
        result = self.execute_query(
            CypherQueries.TOP_MENTIONED_COMPANIES,
            {"limit": 10}
        )
        stats['top_companies'] = result
        
        return stats
    
    def print_stats(self):
        """Imprime estadísticas del grafo"""
        stats = self.get_stats()
        
        logger.info("\n" + "="*60)
        logger.info("ESTADÍSTICAS DEL GRAFO")
        logger.info("="*60)
        logger.info(f"Total de noticias: {stats['total_news']}")
        logger.info(f"  - Referencia (profesionales): {stats['reference_news']}")
        logger.info(f"  - Actuales (APIs): {stats['current_news']}")
        logger.info(f"Total de empresas: {stats['total_companies']}")
        
        logger.info(f"\nDistribución por tipo:")
        for item in stats.get('sentiment_by_type', []):
            ref_label = "REFERENCIA" if item['is_reference'] else "ACTUALES"
            logger.info(f"  {ref_label} - {item['sentiment']}: {item['count']} "
                       f"(conf promedio: {item.get('avg_confidence', 0):.2f})")
        
        if stats['top_companies']:
            logger.info(f"\nTop 5 empresas más mencionadas:")
            for i, company in enumerate(stats['top_companies'][:5], 1):
                logger.info(f"  {i}. {company['ticker']} ({company.get('name', 'N/A')}): "
                           f"{company['mentions']} menciones")
        logger.info("="*60 + "\n")
    
    # ===== MIGRACIÓN =====
    
    def migrate_mark_as_reference(self) -> int:
        """
        Marca noticias del dataset inicial como referencia.
        
        Returns:
            Número de noticias migradas
        """
        logger.info("Migrando noticias existentes a formato de referencia...")
        result = self.execute_write(CypherQueries.MIGRATE_MARK_AS_REFERENCE)
        count = result[0].get('migrated_count', 0) if result else 0
        logger.info(f"✓ {count} noticias marcadas como referencia")
        return count
    
    # ===== UTILIDADES =====
    
    def clear_database(self):
        """CUIDADO: Elimina todos los nodos y relaciones"""
        logger.warning("⚠️  ELIMINANDO TODA LA BASE DE DATOS...")
        self.execute_write(CypherQueries.DELETE_ALL)
        logger.info("✓ Base de datos limpiada")


# Instancia global
neo4j_manager = Neo4jManager()