"""
Procesador de noticias financieras.

Este módulo centraliza toda la lógica de procesamiento de noticias:
1. Procesamiento individual de noticias
2. Procesamiento en lote con paralelización
3. Deduplicación y optimizaciones
4. Contexto de referencia para mejora de análisis de sentimiento
"""

import time
import hashlib
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
from typing import List, Dict, Optional, TYPE_CHECKING
from src.config.settings import settings
from src.graph.schema import CypherQueries
from src.utils.logger import setup_logger

if TYPE_CHECKING:
    from src.graph.neo4j_manager import Neo4jManager
    from src.processors.entity_extractor import EntityExtractor
    from src.data_sources.finnhub_client import FinnhubClient
    from src.rag.reference_retriever import ReferenceRetriever

logger = setup_logger(__name__)


def _generate_news_hash(headline: str, published_timestamp: int) -> str:
    """
    Genera hash único para noticia basado en headline y timestamp.

    Args:
        headline: Título de la noticia
        published_timestamp: Timestamp de publicación

    Returns:
        Hash MD5 como string hexadecimal
    """
    content = f"{headline}_{published_timestamp}"
    return hashlib.md5(content.encode()).hexdigest()


class NewsProcessor:
    """Procesador de noticias con soporte para paralelización, deduplicación y contexto de referencia"""

    def __init__(
        self,
        neo4j: "Neo4jManager",
        extractor: "EntityExtractor",
        finnhub_client: Optional["FinnhubClient"] = None,
        use_reference_context: Optional[bool] = None
    ):
        """
        Inicializa el procesador de noticias.

        Args:
            neo4j: Instancia de Neo4jManager
            extractor: Instancia de EntityExtractor
            finnhub_client: Instancia de FinnhubClient (opcional, para get_company_info)
            use_reference_context: Si True, usa contexto de noticias de referencia para
                                   mejorar el análisis de sentimiento. Si None, usa settings.
        """
        self.neo4j = neo4j
        self.extractor = extractor
        self.finnhub_client = finnhub_client

        # Configurar uso de contexto de referencia
        if use_reference_context is None:
            self.use_reference_context = getattr(
                settings, 'REFERENCE_CONTEXT_ENABLED', True
            )
        else:
            self.use_reference_context = use_reference_context

        # Inicializar reference retriever si está habilitado
        self._reference_retriever: Optional["ReferenceRetriever"] = None
        if self.use_reference_context:
            logger.info("Contexto de referencia HABILITADO para análisis de sentimiento")

    @property
    def reference_retriever(self) -> Optional["ReferenceRetriever"]:
        """
        Lazy loading del ReferenceRetriever para evitar imports circulares
        y retrasar la inicialización del GraphRAGPipeline hasta que sea necesario.
        """
        if self._reference_retriever is None and self.use_reference_context:
            try:
                from src.rag.reference_retriever import get_reference_retriever
                self._reference_retriever = get_reference_retriever()
                logger.debug("ReferenceRetriever inicializado")
            except Exception as e:
                logger.warning(f"No se pudo inicializar ReferenceRetriever: {e}")
                self.use_reference_context = False
        return self._reference_retriever

    def _process_single_news(
        self,
        news_item: Dict,
        idx: int,
        total: int,
        ticker: str
    ) -> Optional[Dict]:
        """
        Procesa una sola noticia (para uso en ThreadPool).

        Args:
            news_item: Noticia cruda de Finnhub
            idx: Índice de la noticia (1-based)
            total: Total de noticias a procesar
            ticker: Ticker de la empresa principal

        Returns:
            Diccionario con estadísticas de la noticia procesada, o None si hubo error
        """
        try:
            # 1. Extraer datos de Finnhub
            headline = news_item.get('headline', '')
            summary = news_item.get('summary', '')
            published_timestamp = news_item.get('datetime', int(time.time()))
            source = news_item.get('source', 'finnhub')

            # Combinar headline y summary
            text = f"{headline}. {summary}" if summary else headline

            if not text.strip():
                logger.warning(f"Noticia {idx}/{total} sin texto, saltando...")
                return None

            # Generar hash único
            news_hash = _generate_news_hash(headline, published_timestamp)

            # Verificar si ya existe (deduplicación)
            result = self.neo4j.execute_query(
                CypherQueries.CHECK_NEWS_EXISTS,
                {"news_hash": news_hash}
            )
            if result and result[0].get('exists', False):
                # La noticia ya existe, pero intentar vincular con la empresa actual
                # (MERGE no duplica si ya existe, MATCH falla silenciosamente si Company no existe)
                news_id_result = self.neo4j.execute_query(
                    CypherQueries.GET_NEWS_ID_BY_HASH,
                    {"news_hash": news_hash}
                )
                if news_id_result:
                    existing_news_id = news_id_result[0].get('news_id')
                    if existing_news_id:
                        self.neo4j.link_news_to_company(
                            news_id=existing_news_id,
                            company_ticker=ticker.upper(),
                            context=text[:200]
                        )

                logger.info(f"⏭️  Noticia {idx}/{total} ya existe, saltando: {headline[:50]}...")
                return {'skipped': True}

            # Convertir timestamp a ISO format
            published_date = datetime.fromtimestamp(published_timestamp).isoformat()

            logger.info(f"📰 Procesando noticia {idx}/{total}: {headline[:50]}...")

            # 2. Obtener contexto de referencia (si está habilitado)
            reference_context = None
            if self.use_reference_context and self.reference_retriever:
                try:
                    reference_context, refs = self.reference_retriever.get_reference_context(text)
                    if reference_context:
                        # Contar empresas únicas en las referencias
                        ref_companies = set()
                        for ref in refs:
                            companies = ref.get("companies", [])
                            if isinstance(companies, list):
                                ref_companies.update(companies)
                        logger.info(
                            f"  📚 Contexto de referencia: {len(refs)} noticias similares "
                            f"de {len(ref_companies)} empresas"
                        )
                except Exception as e:
                    logger.warning(f"  ⚠️ Error obteniendo contexto de referencia: {e}")
                    reference_context = None

            # 3. Analizar sentimiento con LLM (con o sin contexto de referencia)
            # Pasamos el ticker como target_company para que el análisis sea
            # desde la perspectiva de la empresa consultada por el usuario
            sentiment_analysis = self.extractor.ollama.analyze_sentiment(
                text=text,
                context=reference_context,
                target_company=ticker
            )

            sentiment = sentiment_analysis.get('sentiment', 'neutral')
            sentiment_score = sentiment_analysis.get('score', 0.0)
            confidence_score = sentiment_analysis.get('confidence', 0.0)

            # 4. Extraer entidades (empresas y eventos)
            entities = self.extractor.extract(text)

            # 5. Crear noticia en Neo4j
            news_id = self.neo4j.create_news(
                text=text,
                sentiment=sentiment,
                sentiment_score=sentiment_score,
                confidence_score=confidence_score,
                source=f"finnhub_{source}",
                published_date=published_date,
                news_hash=news_hash,
                is_reference=False
            )

            # 6. Asegurar que el ticker principal esté en las empresas
            companies = entities.get('companies', [])
            ticker_found = any(c.get('ticker', '').upper() == ticker.upper() for c in companies)

            if not ticker_found:
                # Obtener información real de la empresa usando Finnhub API
                if self.finnhub_client:
                    company_info = self.finnhub_client.get_company_info(ticker)
                    if company_info:
                        companies.append({
                            'ticker': company_info['ticker'],
                            'name': company_info['name'],
                            'sector': company_info['sector']
                        })
                    else:
                        # Fallback: usar solo ticker si no se pudo obtener info
                        companies.append({
                            'ticker': ticker.upper(),
                            'name': ticker.upper(),
                            'sector': 'not specified'
                        })
                else:
                    # Sin finnhub_client, usar ticker genérico
                    companies.append({
                        'ticker': ticker.upper(),
                        'name': ticker.upper(),
                        'sector': 'not specified'
                    })

            companies_extracted = set()
            events_extracted = 0

            # 7. Procesar empresas
            for company in companies:
                company_ticker = company.get('ticker', '').strip()
                company_name = company.get('name', '').strip()
                company_sector = company.get('sector', '').strip()

                if not company_ticker or len(company_ticker) < 1:
                    continue

                try:
                    self.neo4j.create_company(
                        ticker=company_ticker,
                        name=company_name or company_ticker,
                        sector=company_sector
                    )

                    self.neo4j.link_news_to_company(
                        news_id=news_id,
                        company_ticker=company_ticker,
                        context=text[:200]
                    )

                    companies_extracted.add(company_ticker)

                except Exception as e:
                    logger.warning(f"Error vinculando empresa {company_ticker}: {e}")

            # 8. Procesar eventos
            for event in entities.get('events', []):
                event_type = event.get('type', 'general').strip()
                event_desc = event.get('description', '').strip()

                if not event_desc:
                    continue

                try:
                    event_id = self.neo4j.create_event(
                        event_type=event_type,
                        description=event_desc
                    )

                    self.neo4j.link_news_to_event(
                        news_id=news_id,
                        event_id=event_id
                    )

                    for company in companies:
                        company_ticker = company.get('ticker', '').strip()
                        if company_ticker and len(company_ticker) > 0:
                            try:
                                self.neo4j.link_event_to_company(
                                    event_id=event_id,
                                    company_ticker=company_ticker,
                                    impact=sentiment
                                )
                            except Exception as e:
                                logger.debug(f"Error vinculando evento a empresa: {e}")

                    events_extracted += 1

                except Exception as e:
                    logger.warning(f"Error procesando evento: {e}")

            logger.info(f"✓ Noticia {idx}/{total} procesada correctamente")

            return {
                'skipped': False,
                'confidence': confidence_score,
                'companies': companies_extracted,
                'events': events_extracted
            }

        except Exception as e:
            logger.error(f"✗ Error procesando noticia {idx}/{total}: {e}")
            return None

    def process_and_save_news(
        self,
        news_list: List[Dict],
        ticker: str,
        use_parallel: bool = True
    ) -> Dict:
        """
        Procesa noticias de Finnhub con LLM y guarda en Neo4j.
        Soporta procesamiento paralelo o secuencial.

        Args:
            news_list: Lista de noticias crudas de Finnhub
            ticker: Ticker de la empresa principal
            use_parallel: Si True, usa ThreadPoolExecutor (default: True)

        Returns:
            Diccionario con estadísticas del procesamiento
        """
        if use_parallel:
            return self._process_parallel(news_list, ticker)
        else:
            return self._process_sequential(news_list, ticker)

    def _process_parallel(
        self,
        news_list: List[Dict],
        ticker: str
    ) -> Dict:
        """
        Procesa noticias en paralelo usando ThreadPoolExecutor.

        Args:
            news_list: Lista de noticias crudas de Finnhub
            ticker: Ticker de la empresa principal

        Returns:
            Diccionario con estadísticas del procesamiento
        """
        logger.info(
            f"Procesando {len(news_list)} noticias de Finnhub con "
            f"{settings.NEWS_PROCESSING_WORKERS} workers..."
        )

        stats = {
            'total_processed': 0,
            'total_skipped': 0,
            'total_errors': 0,
            'companies_extracted': set(),
            'events_extracted': 0,
            'avg_confidence': []
        }

        # Usar ThreadPoolExecutor para procesamiento paralelo
        with ThreadPoolExecutor(max_workers=settings.NEWS_PROCESSING_WORKERS) as executor:
            # Enviar todas las noticias al pool
            futures = {
                executor.submit(
                    self._process_single_news,
                    news_item,
                    idx,
                    len(news_list),
                    ticker
                ): idx
                for idx, news_item in enumerate(news_list, 1)
            }

            # Procesar resultados conforme terminan
            for future in as_completed(futures):
                result = future.result()

                if result is None:
                    stats['total_errors'] += 1
                elif result.get('skipped'):
                    stats['total_skipped'] += 1
                else:
                    stats['total_processed'] += 1
                    stats['companies_extracted'].update(result['companies'])
                    stats['events_extracted'] += result['events']
                    stats['avg_confidence'].append(result['confidence'])

        # Calcular promedio de confidence
        if stats['avg_confidence']:
            avg_conf = sum(stats['avg_confidence']) / len(stats['avg_confidence'])
            stats['avg_confidence'] = avg_conf
        else:
            stats['avg_confidence'] = 0.0

        logger.info(f"✓ Procesadas {stats['total_processed']} noticias de Finnhub")
        logger.info(f"  Saltadas (duplicados): {stats['total_skipped']}")
        logger.info(f"  Errores: {stats['total_errors']}")
        logger.info(f"  Empresas extraídas: {len(stats['companies_extracted'])}")
        logger.info(f"  Eventos extraídos: {stats['events_extracted']}")
        logger.info(f"  Confidence promedio: {stats['avg_confidence']:.3f}")

        return stats

    def _process_sequential(
        self,
        news_list: List[Dict],
        ticker: str
    ) -> Dict:
        """
        Procesa noticias de forma secuencial (legacy, para compatibilidad).

        Args:
            news_list: Lista de noticias crudas de Finnhub
            ticker: Ticker de la empresa principal

        Returns:
            Diccionario con estadísticas del procesamiento
        """
        logger.info(f"Procesando {len(news_list)} noticias de Finnhub (secuencial)...")

        stats = {
            'total_processed': 0,
            'total_skipped': 0,
            'total_errors': 0,
            'companies_extracted': set(),
            'events_extracted': 0,
            'avg_confidence': []
        }

        for idx, news_item in enumerate(news_list, 1):
            result = self._process_single_news(news_item, idx, len(news_list), ticker)

            if result is None:
                stats['total_errors'] += 1
            elif result.get('skipped'):
                stats['total_skipped'] += 1
            else:
                stats['total_processed'] += 1
                stats['companies_extracted'].update(result['companies'])
                stats['events_extracted'] += result['events']
                stats['avg_confidence'].append(result['confidence'])

            # Pausa para no saturar Ollama (solo en modo secuencial)
            time.sleep(0.1)

        # Calcular promedio de confidence
        if stats['avg_confidence']:
            avg_conf = sum(stats['avg_confidence']) / len(stats['avg_confidence'])
            stats['avg_confidence'] = avg_conf
        else:
            stats['avg_confidence'] = 0.0

        logger.info(f"✓ Procesadas {stats['total_processed']} noticias de Finnhub")
        logger.info(f"  Saltadas (duplicados): {stats['total_skipped']}")
        logger.info(f"  Errores: {stats['total_errors']}")
        logger.info(f"  Empresas extraídas: {len(stats['companies_extracted'])}")
        logger.info(f"  Eventos extraídos: {stats['events_extracted']}")
        logger.info(f"  Confidence promedio: {stats['avg_confidence']:.3f}")

        return stats
