"""
Cliente para Finnhub API - Obtiene noticias financieras recientes.

Este módulo maneja:
1. Conexión a Finnhub API
2. Obtención de noticias por empresa/ticker
3. Procesamiento con LLM (sentimiento, confidence, eventos)
4. Guardado en Neo4j
"""

import finnhub
from datetime import datetime, timedelta
from typing import List, Dict, Optional
from src.config.settings import settings
from src.graph.neo4j_manager import Neo4jManager
from src.processors.entity_extractor import EntityExtractor
from src.processors.news_processor import NewsProcessor
from src.utils.logger import setup_logger

logger = setup_logger(__name__)


class FinnhubClient:
    """Cliente para Finnhub API usando la librería oficial finnhub-python"""

    def __init__(self, api_key: Optional[str] = None):
        """
        Inicializa el cliente de Finnhub.

        Args:
            api_key: API key de Finnhub (usa settings si no se especifica)
        """
        self.api_key = api_key or settings.FINNHUB_API_KEY

        if not self.api_key:
            raise ValueError("FINNHUB_API_KEY no está configurado en .env")

        # Inicializar cliente oficial de Finnhub
        self.client = finnhub.Client(api_key=self.api_key)

        # Caché de empresas para evitar consultas repetidas
        self._company_info_cache = {}

        logger.info("FinnhubClient inicializado con librería oficial")
    
    def company_news(
        self,
        symbol: str,
        _from: str,
        to: str
    ) -> List[Dict]:
        """
        Obtiene noticias de una empresa desde Finnhub (método compatible con API oficial).

        Args:
            symbol: Ticker de la empresa (ej: AAPL)
            _from: Fecha de inicio (YYYY-MM-DD)
            to: Fecha de fin (YYYY-MM-DD)

        Returns:
            Lista de noticias crudas de Finnhub
        """
        logger.info(f"Obteniendo noticias de Finnhub: {symbol} desde {_from} hasta {to}")

        try:
            news = self.client.company_news(symbol.upper(), _from=_from, to=to)

            if not isinstance(news, list):
                logger.error(f"Respuesta inesperada de Finnhub: {news}")
                return []

            logger.info(f"✓ Obtenidas {len(news)} noticias de Finnhub para {symbol}")
            return news

        except Exception as e:
            logger.error(f"✗ Error obteniendo noticias de Finnhub: {e}")
            return []

    def _symbol_lookup_best_match(self, query: str, *, exact_symbol: Optional[str] = None) -> Optional[Dict]:
        """
        Ejecuta symbol_lookup y selecciona el mejor resultado.

        - Si exact_symbol está presente, prioriza coincidencia exacta por símbolo.
        - Si no, devuelve el primer resultado.
        """
        query = (query or '').strip()
        if not query:
            return None

        try:
            results = self.client.symbol_lookup(query)
        except Exception as e:
            logger.error(f"✗ Error en symbol_lookup para '{query}': {e}")
            return None

        if not results or not isinstance(results, dict):
            return None

        result_list = results.get('result')
        if not result_list or not isinstance(result_list, list):
            return None

        if exact_symbol:
            exact_upper = exact_symbol.strip().upper()
            exact_match = next(
                (r for r in result_list if r.get('symbol', '').upper() == exact_upper),
                None
            )
            if exact_match:
                return exact_match

        return result_list[0]

    def validate_and_resolve_ticker(self, ticker: str) -> Optional[Dict]:
        """
        Valida un ticker usando symbol_lookup de Finnhub.

        Args:
            ticker: Ticker a validar

        Returns:
            Dict con {'ticker', 'name'} del ticker más cercano, o None si no se encuentra
        """
        ticker = (ticker or '').strip()
        if not ticker:
            return None

        logger.debug(f"Validando ticker con Finnhub: {ticker}")

        best_match = self._symbol_lookup_best_match(ticker, exact_symbol=ticker)
        if not best_match:
            logger.warning(f"⚠️ No se encontraron resultados para '{ticker}'")
            return None

        resolved_ticker = best_match.get('symbol', '')
        if not resolved_ticker:
            return None

        if resolved_ticker.upper() == ticker.upper():
            logger.debug(f"✓ Coincidencia exacta encontrada: {resolved_ticker}")
        else:
            logger.debug(f"ℹ️ Usando primer resultado: {resolved_ticker}")

        return {
            'ticker': resolved_ticker,
            'name': best_match.get('description', '')
        }

    def search_company_by_name(self, name: str) -> Optional[Dict]:
        """
        Busca una empresa por nombre usando symbol_lookup de Finnhub.
        Si encuentra resultado, obtiene info completa con get_company_info.

        Args:
            name: Nombre de la empresa a buscar

        Returns:
            Dict con {'ticker', 'name', 'sector'} o None si no se encuentra
        """
        name = (name or '').strip()
        if not name:
            return None

        logger.debug(f"Buscando empresa por nombre: {name}")

        best_match = self._symbol_lookup_best_match(name)
        if not best_match:
            logger.debug(f"No se encontraron resultados para nombre '{name}'")
            return None

        ticker = best_match.get('symbol', '')
        if not ticker:
            return None

        company_info = self.get_company_info(ticker)
        if company_info:
            logger.debug(f"Empresa encontrada por nombre: {company_info['ticker']} - {company_info['name']}")

        return company_info

    def get_company_info(self, ticker: str) -> Optional[Dict]:
        """
        Obtiene información de una empresa usando company_profile2 de Finnhub.
        Usa caché para evitar consultas repetidas.

        Args:
            ticker: Ticker de la empresa

        Returns:
            Dict con {'ticker', 'name', 'sector'} o None si falla
        """
        # Verificar caché primero
        ticker_upper = ticker.upper()
        if ticker_upper in self._company_info_cache:
            logger.debug(f"✓ Usando caché para empresa {ticker_upper}")
            return self._company_info_cache[ticker_upper]

        try:
            logger.debug(f"Obteniendo información de empresa para {ticker}...")

            profile = self.client.company_profile2(symbol=ticker)

            if not profile or not isinstance(profile, dict):
                logger.warning(f"⚠️ No se obtuvo perfil para '{ticker}'")
                return None

            name = profile.get('name', ticker)
            sector = profile.get('finnhubIndustry', 'not specified')

            # Normalizar sector a minúsculas
            if sector and sector != 'not specified':
                sector = sector.lower()

            logger.debug(f"✓ Info obtenida: {name} - Sector: {sector}")

            result = {
                'ticker': ticker_upper,
                'name': name,
                'sector': sector
            }

            # Guardar en caché
            self._company_info_cache[ticker_upper] = result

            return result

        except Exception as e:
            logger.error(f"✗ Error obteniendo info de '{ticker}': {e}")
            return None

    def get_company_news(
        self,
        ticker: str,
        from_date: Optional[str] = None,
        to_date: Optional[str] = None,
        days_back: int = 7
    ) -> List[Dict]:
        """
        Obtiene noticias de una empresa desde Finnhub con parámetros opcionales.

        Args:
            ticker: Ticker de la empresa (ej: AAPL)
            from_date: Fecha de inicio (YYYY-MM-DD) o None para calcular desde days_back
            to_date: Fecha de fin (YYYY-MM-DD) o None para usar hoy
            days_back: Días hacia atrás si no se especifica from_date

        Returns:
            Lista de noticias crudas de Finnhub
        """
        # Calcular fechas si no se especifican
        if to_date is None:
            to_date = datetime.now().strftime("%Y-%m-%d")

        if from_date is None:
            from_dt = datetime.now() - timedelta(days=days_back)
            from_date = from_dt.strftime("%Y-%m-%d")

        # Validar ticker antes de obtener noticias
        validated_info = self.validate_and_resolve_ticker(ticker)

        if not validated_info:
            logger.warning(f"⚠️ No se pudo validar el ticker '{ticker}', intentando de todos modos...")
            # Intentar con el ticker original como fallback
            return self.company_news(ticker, _from=from_date, to=to_date)

        resolved_ticker = validated_info['ticker']

        if resolved_ticker.upper() != ticker.upper():
            logger.warning(f"⚠️ Ticker '{ticker}' no coincide exactamente. Usando ticker resuelto: '{resolved_ticker}'")
            ticker = resolved_ticker
        else:
            logger.debug(f"✓ Ticker '{ticker}' validado correctamente")

        return self.company_news(ticker, _from=from_date, to=to_date)

    def process_and_save_news(
        self,
        news_list: List[Dict],
        ticker: str,
        neo4j: Neo4jManager,
        extractor: EntityExtractor,
        use_parallel: bool = True
    ) -> Dict:
        """
        Procesa noticias de Finnhub con LLM y guarda en Neo4j.
        Delega el procesamiento a NewsProcessor.

        Args:
            news_list: Lista de noticias crudas de Finnhub
            ticker: Ticker de la empresa principal
            neo4j: Instancia de Neo4jManager
            extractor: Instancia de EntityExtractor
            use_parallel: Si True, usa procesamiento paralelo (default: True)

        Returns:
            Diccionario con estadísticas del procesamiento
        """
        # Crear procesador de noticias
        processor = NewsProcessor(neo4j, extractor, finnhub_client=self)

        # Delegar al procesador
        return processor.process_and_save_news(news_list, ticker, use_parallel=use_parallel)
    
    def fetch_and_process_company_news(
        self,
        ticker: str,
        neo4j: Neo4jManager,
        extractor: EntityExtractor,
        days_back: int = 4
    ) -> Dict:
        """
        Función todo-en-uno: Obtiene de Finnhub, procesa con LLM y guarda en Neo4j.
        
        Args:
            ticker: Ticker de la empresa
            neo4j: Instancia de Neo4jManager
            extractor: Instancia de EntityExtractor
            days_back: Días hacia atrás a buscar
            
        Returns:
            Diccionario con estadísticas y noticias procesadas
        """
        logger.info(f"Fetch and process: {ticker} (últimos {days_back} días)")

        # 1. Obtener noticias de Finnhub
        news_list = self.get_company_news(ticker=ticker, days_back=days_back)

        # Aplicar límite configurable
        max_news = settings.MAX_NEWS_TO_PROCESS
        if len(news_list) > max_news:
            logger.info(f"Limitando noticias de {len(news_list)} a {max_news}")
            news_list = news_list[:max_news]

        if not news_list:
            logger.warning(f"No se encontraron noticias de Finnhub para {ticker}")
            return {
                'ticker': ticker,
                'news_count': 0,
                'stats': None
            }
        
        # 2. Procesar y guardar
        stats = self.process_and_save_news(
            news_list=news_list,
            ticker=ticker,
            neo4j=neo4j,
            extractor=extractor,
            use_parallel=False # Desactivar paralelo para fetch_and_process, activar si dispones de buen hardware
        )
        
        return {
            'ticker': ticker,
            'news_count': len(news_list),
            'stats': stats
        }
    
    def check_connection(self) -> bool:
        """
        Verifica que la API de Finnhub esté disponible.

        Returns:
            True si está disponible, False si no
        """
        try:
            # Intentar obtener símbolos de la bolsa US como test de conexión
            symbols = self.client.stock_symbols("US")

            if isinstance(symbols, list):
                logger.info("✓ Finnhub API disponible")
                return True
            else:
                logger.error("✗ Respuesta inesperada de Finnhub API")
                return False

        except Exception as e:
            logger.error(f"✗ Finnhub API no disponible: {e}")
            return False


# Instancia global
finnhub_client = FinnhubClient()
