"""
Query Engine - Orquestador principal entre CLI, Finnhub, GraphRAG y Neo4j.

Este módulo es el PUNTO CENTRAL de integración que:
1. Obtiene noticias ACTUALES de Finnhub
2. Procesa con LLM (sentimiento + confidence + eventos)
3. Guarda en Neo4j (is_reference=False)
4. Recupera noticias de REFERENCIA del grafo (is_reference=True)
5. Usa GraphRAG para análisis combinando ambos tipos
6. Retorna resultados estructurados para CLI
"""

from typing import Dict, List, Optional
from datetime import datetime, timedelta

from src.config.settings import settings
from src.data_sources.finnhub_client import finnhub_client
from src.graph.neo4j_manager import neo4j_manager
from src.processors.entity_extractor import EntityExtractor
from src.rag.graph_rag_pipeline import query_graph_rag
from src.rag.retriever_manual import retriever
from src.utils.logger import setup_logger

logger = setup_logger(__name__)


class QueryEngine:
    """
    Motor de consultas que orquesta todo el sistema.
    
    Flujo de analyze_company():
    1. Obtener noticias ACTUALES de Finnhub (últimos X días)
    2. Procesar con LLM → sentiment, confidence, eventos
    3. Guardar en Neo4j (is_reference=False)
    4. Recuperar noticias de REFERENCIA del grafo (is_reference=True)
    5. GraphRAG: Analizar actuales usando referencia como contexto
    6. Retornar resultado estructurado
    """
    
    def __init__(self):
        """Inicializa el query engine"""
        logger.info("Inicializando QueryEngine...")
        
        self.finnhub = finnhub_client
        self.neo4j = neo4j_manager
        self.extractor = EntityExtractor()
        
        logger.info("✓ QueryEngine inicializado")
    
    def analyze_company(
        self,
        ticker: str,
        days_back: int = 4,
        force_refresh: bool = False
    ) -> Dict:
        """
        Analiza el sentimiento actual de una empresa.
        
        FLUJO COMPLETO:
        1. Verificar si hay noticias actuales en caché (últimas 4 horas)
        2. Si no hay o force_refresh: Obtener de Finnhub y procesar
        3. Recuperar noticias de referencia del grafo
        4. Usar GraphRAG para análisis combinado
        5. Obtener estadísticas, empresas relacionadas, eventos
        
        Args:
            ticker: Ticker de la empresa (ej: AAPL)
            days_back: Días hacia atrás para noticias de Finnhub
            force_refresh: Forzar obtención fresh de Finnhub
            
        Returns:
            Diccionario con análisis completo
        """
        logger.info(f"\n{'='*60}")
        logger.info(f"ANALYZE COMPANY: {ticker}")
        logger.info(f"{'='*60}")
        logger.info(f"Días hacia atrás: {days_back}")
        logger.info(f"Force refresh: {force_refresh}")
        
        ticker = ticker.upper()
        
        try:
            # 1. Verificar si empresa existe en Neo4j con el ticker original
            company = self.neo4j.get_company_by_ticker(ticker)

            if not company:
                # 2. NO EXISTE: Validar ticker con Finnhub
                logger.info(f"Empresa {ticker} no encontrada en Neo4j, validando ticker...")

                validated_info = self.finnhub.validate_and_resolve_ticker(ticker)

                if not validated_info:
                    # No se encontró ticker válido
                    logger.error(f"✗ No se encontró ningún ticker similar a '{ticker}'")
                    return {
                        "error": f"Ticker '{ticker}' inválido y sin alternativas disponibles",
                        "ticker": ticker
                    }

                resolved_ticker = validated_info['ticker']

                # 3. Verificar si el ticker resuelto es diferente al original
                if resolved_ticker.upper() != ticker.upper():
                    logger.warning(f"⚠️ Ticker '{ticker}' no encontrado. Ticker sugerido: '{resolved_ticker}' - {validated_info.get('description', '')}")

                    # 4. CRÍTICO: Verificar si el ticker resuelto ya existe en Neo4j
                    company = self.neo4j.get_company_by_ticker(resolved_ticker)

                    if company:
                        logger.info(f"ℹ️ Empresa '{resolved_ticker}' ya existe en el grafo")
                        logger.info(f"   Nombre: {company.get('name', resolved_ticker)}")
                        logger.info(f"   Sector: {company.get('sector', 'N/A')}")
                        # Actualizar ticker para el resto del flujo
                        ticker = resolved_ticker
                    else:
                        # 5. El ticker resuelto NO EXISTE: Obtener info de Finnhub y crear
                        logger.info(f"ℹ️ Ticker resuelto '{resolved_ticker}' tampoco existe en Neo4j")
                        company_info = self.finnhub.get_company_info(resolved_ticker)

                        if company_info:
                            logger.info(f"ℹ️ Creando empresa: {company_info['name']} ({company_info['ticker']}) - Sector: {company_info['sector']}")

                            self.neo4j.create_company(
                                ticker=company_info['ticker'],
                                name=company_info['name'],
                                sector=company_info['sector']
                            )

                            ticker = resolved_ticker  # Actualizar para el resto del flujo
                        else:
                            # Fallback: crear con datos mínimos
                            logger.warning(f"⚠️ No se pudo obtener info de Finnhub para '{resolved_ticker}', creando con datos mínimos")
                            self.neo4j.create_company(
                                ticker=resolved_ticker,
                                name=resolved_ticker,
                                sector="not specified"
                            )
                            ticker = resolved_ticker
                else:
                    # 6. Ticker es válido (coincidencia exacta) pero no existe en Neo4j
                    logger.info(f"✓ Ticker '{ticker}' validado correctamente")

                    company_info = self.finnhub.get_company_info(ticker)

                    if company_info:
                        logger.info(f"ℹ️ Creando empresa: {company_info['name']} ({company_info['ticker']}) - Sector: {company_info['sector']}")

                        self.neo4j.create_company(
                            ticker=company_info['ticker'],
                            name=company_info['name'],
                            sector=company_info['sector']
                        )
                    else:
                        # Fallback: crear con datos mínimos
                        logger.warning(f"⚠️ No se pudo obtener info de Finnhub para '{ticker}', creando con datos mínimos")
                        self.neo4j.create_company(
                            ticker=ticker,
                            name=ticker,
                            sector="not specified"
                        )
            else:
                logger.info(f"✓ Empresa {ticker} encontrada en Neo4j")
            
            # 2. Obtener/Actualizar noticias ACTUALES de Finnhub
            logger.info("\n[1/5] Obteniendo noticias actuales de Finnhub...")
            
            if force_refresh or not self._has_recent_cache(ticker, hours=4):
                finnhub_result = self.finnhub.fetch_and_process_company_news(
                    ticker=ticker,
                    neo4j=self.neo4j,
                    extractor=self.extractor,
                    days_back=days_back
                )
                logger.info(f"✓ Procesadas {finnhub_result['news_count']} noticias de Finnhub")
            else:
                logger.info(f"✓ Usando noticias actuales en caché (< 4 horas)")
            
            # 3. Recuperar noticias de REFERENCIA del grafo
            logger.info("\n[2/5] Recuperando noticias de REFERENCIA del grafo...")
            reference_news = self.neo4j.get_reference_news_by_company(
                ticker=ticker,
                limit=50
            )
            logger.info(f"✓ Recuperadas {len(reference_news)} noticias de referencia")
            
            # 4. Recuperar noticias ACTUALES del grafo
            logger.info("\n[3/5] Recuperando noticias ACTUALES del grafo...")
            current_news = self.neo4j.get_current_news_by_company(
                ticker=ticker,
                days_back=days_back,
                limit=50
            )
            logger.info(f"✓ Recuperadas {len(current_news)} noticias actuales")
            
            if not current_news:
                logger.warning("No hay noticias actuales para analizar")
                return {
                    "error": f"No se encontraron noticias actuales de {ticker} en los últimos {days_back} días",
                    "ticker": ticker
                }
            
            # 5. Análisis con GraphRAG
            logger.info("\n[4/5] Ejecutando análisis GraphRAG...")
            
            # Construir pregunta para GraphRAG
            question = f"Analiza el sentimiento actual de {ticker} basándote en las noticias recientes"
            
            ### TODO: Revisar esta parte para asegurar que GraphRAG usa BOTH current_news y reference_news como contexto.
            
            # GraphRAG recuperará automáticamente subgrafos relevantes
            # que incluyen tanto noticias actuales como de referencia
            graphrag_result = query_graph_rag(
                question=question,
                top_k=settings.LLAMAINDEX_RETRIEVER_TOP_K,
                prompt_type="historical"
            )
            
            logger.info(f"✓ Análisis GraphRAG completado")
            logger.info(f"  Nodos recuperados: {graphrag_result['nodes_retrieved']}")
            
            # 6. Estadísticas y contexto adicional
            logger.info("\n[5/5] Calculando estadísticas y contexto...")
            
            # Estadísticas de noticias actuales
            current_stats = self._calculate_news_stats(current_news)
            
            # Empresas relacionadas (co-mencionadas)
            related_companies = retriever.get_related_companies(ticker, limit=5)
            
            # Eventos recientes
            recent_events = retriever.get_company_events(ticker, limit=5)
            
            # 7. Resultado final
            result = {
                "ticker": ticker,
                "company_name": company.get('name', ticker) if company else ticker,
                "analysis": graphrag_result['answer'],
                "context_stats": {
                    "total_news_current": len(current_news),
                    "total_news_reference": len(reference_news),
                    "avg_sentiment": current_stats['avg_sentiment'],
                    "avg_confidence": current_stats['avg_confidence'],
                    "distribution": current_stats['distribution']
                },
                "related_companies": related_companies,
                "recent_events": recent_events,
                "graphrag_metadata": {
                    "nodes_retrieved": graphrag_result['nodes_retrieved'],
                    "prompt_type": graphrag_result['prompt_type']
                }
            }
            
            logger.info(f"\n{'='*60}")
            logger.info(f"✓ ANÁLISIS DE {ticker} COMPLETADO")
            logger.info(f"{'='*60}\n")
            
            return result
            
        except Exception as e:
            logger.error(f"✗ Error analizando {ticker}: {e}", exc_info=True)
            return {
                "error": f"Error analizando {ticker}: {str(e)}",
                "ticker": ticker
            }
    
    def compare_companies(
        self,
        tickers: List[str],
        days_back: int = 7
    ) -> Dict:
        """
        Compara el sentimiento de múltiples empresas.
        
        Args:
            tickers: Lista de tickers a comparar
            days_back: Días hacia atrás
            
        Returns:
            Diccionario con comparación
        """
        logger.info(f"Comparando empresas: {', '.join(tickers)}")
        
        companies_data = []
        
        for ticker in tickers:
            # Obtener estadísticas actuales de cada empresa
            current_news = self.neo4j.get_current_news_by_company(
                ticker=ticker.upper(),
                days_back=days_back,
                limit=50
            )
            
            if current_news:
                stats = self._calculate_news_stats(current_news)
                companies_data.append({
                    "ticker": ticker.upper(),
                    "total_news": len(current_news),
                    "avg_sentiment": stats['avg_sentiment'],
                    "avg_confidence": stats['avg_confidence'],
                    "distribution": stats['distribution']
                })
            else:
                companies_data.append({
                    "ticker": ticker.upper(),
                    "total_news": 0,
                    "avg_sentiment": 0.0,
                    "avg_confidence": 0.0,
                    "distribution": {"positive": 0, "negative": 0, "neutral": 0}
                })

        ### TODO: Revisar aquí también el uso del prompt y del contexto en GraphRAG.
        
        # Análisis comparativo con GraphRAG
        question = f"Compara el sentimiento actual de {', '.join(tickers)}"
        graphrag_result = query_graph_rag(question, top_k=8)
        
        return {
            "companies": companies_data,
            "analysis": graphrag_result['answer']
        }
    
    def get_top_companies(
        self,
        sentiment_type: str = "positive",
        limit: int = 10,
        min_mentions: int = 3
    ) -> Dict:
        """
        Obtiene las empresas con mejor/peor sentimiento ACTUAL.
        
        Args:
            sentiment_type: 'positive' o 'negative'
            limit: Número de empresas
            min_mentions: Mínimo de noticias actuales requeridas
            
        Returns:
            Diccionario con top empresas
        """
        logger.info(f"Obteniendo top {limit} empresas {sentiment_type}")
        
        # Usar retriever manual para query determinístico
        companies = retriever.get_top_companies(
            sentiment=sentiment_type,
            limit=limit,
            min_mentions=min_mentions
        )
        
        return {
            "sentiment_type": sentiment_type,
            "companies": companies,
            "total": len(companies)
        }
    
    def _has_recent_cache(self, ticker: str, hours: int = 4) -> bool:
        """
        Verifica si hay noticias actuales en caché reciente.
        
        Args:
            ticker: Ticker de la empresa
            hours: Horas máximas de antigüedad del caché
            
        Returns:
            True si hay caché reciente, False si no
        """
        try:
            # Buscar noticias actuales procesadas en las últimas X horas
            cutoff_time = datetime.now() - timedelta(hours=hours)
            cutoff_iso = cutoff_time.isoformat()
            
            ### TODO: Pasar esto a retriever manual.
            
            query = """
            MATCH (n:News)-[:MENTIONS]->(c:Company {ticker: $ticker})
            WHERE n.is_reference = false
            AND n.processed_date >= datetime($cutoff_time)
            RETURN count(n) as recent_count
            """
            
            result = self.neo4j.execute_query(query, {
                "ticker": ticker.upper(),
                "cutoff_time": cutoff_iso
            })
            
            recent_count = result[0]['recent_count'] if result else 0
            
            return recent_count > 0
            
        except Exception as e:
            logger.error(f"Error verificando caché: {e}")
            return False
    
    def _calculate_news_stats(self, news_list: List[Dict]) -> Dict:
        """
        Calcula estadísticas de una lista de noticias.
        
        Args:
            news_list: Lista de noticias
            
        Returns:
            Diccionario con estadísticas
        """
        if not news_list:
            return {
                'avg_sentiment': 0.0,
                'avg_confidence': 0.0,
                'distribution': {"positive": 0, "negative": 0, "neutral": 0}
            }
        
        # Extraer datos
        scores = []
        confidences = []
        sentiments = []
        
        for news in news_list:
            # Obtener el nodo interno si está envuelto
            news_node = news.get('n') if 'n' in news else news
            
            if isinstance(news_node, dict):
                scores.append(news_node.get('sentiment_score', 0.0))
                confidences.append(news_node.get('confidence_score', 0.0))
                sentiments.append(news_node.get('sentiment', 'neutral'))
        
        # Calcular promedios
        avg_sentiment = sum(scores) / len(scores) if scores else 0.0
        avg_confidence = sum(confidences) / len(confidences) if confidences else 0.0
        
        # Distribución
        distribution = {
            'positive': sentiments.count('positive'),
            'negative': sentiments.count('negative'),
            'neutral': sentiments.count('neutral')
        }
        
        return {
            'avg_sentiment': round(avg_sentiment, 3),
            'avg_confidence': round(avg_confidence, 3),
            'distribution': distribution
        }


# Instancia singleton
_query_engine_instance = None


def get_query_engine() -> QueryEngine:
    """
    Obtiene la instancia singleton del query engine.
    
    Returns:
        Instancia de QueryEngine
    """
    global _query_engine_instance
    if _query_engine_instance is None:
        logger.info("Creando nueva instancia de QueryEngine")
        _query_engine_instance = QueryEngine()
    return _query_engine_instance


# Instancia global para importación directa
query_engine = get_query_engine()