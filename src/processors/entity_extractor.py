"""
Extractor de entidades de noticias financieras usando LLM.
"""

from typing import Dict, List, Optional, TYPE_CHECKING
import re
from src.llm.ollama_client import ollama_client
from src.config.settings import settings
from src.utils.logger import setup_logger

if TYPE_CHECKING:
    from src.data_sources.finnhub_client import FinnhubClient

logger = setup_logger(__name__)


class EntityExtractor:
    """Extrae entidades de textos financieros usando LLM"""

    def __init__(self, finnhub_client: Optional["FinnhubClient"] = None):
        """
        Inicializa el extractor.

        Args:
            finnhub_client: Cliente de Finnhub opcional para validar empresas
        """
        self.ollama = ollama_client
        self._finnhub = finnhub_client
        self._validated_cache: Dict[str, Optional[Dict]] = {}
    
    def extract(self, text: str) -> Dict:
        """
        Extrae entidades de un texto.
        
        Args:
            text: Texto financiero
            
        Returns:
            Diccionario con entidades extraídas
        """
        logger.info("Extrayendo entidades...")
        
        try:
            entities = self.ollama.extract_entities(text)
            
            # Validar y limpiar entidades
            entities = self._validate_entities(entities)
            # Filtrar empresas no presentes en el texto
            entities["companies"] = self._filter_companies_in_text(
                entities.get("companies", []),
                text
            )
            
            logger.info(f"Entidades extraídas: "
                       f"{len(entities.get('companies', []))} empresas, "
                       f"{len(entities.get('events', []))} eventos ")
            
            return entities
            
        except Exception as e:
            logger.error(f"Error extrayendo entidades: {e}")
            return self._empty_entities()
    
    def _validate_entities(self, entities: Dict) -> Dict:
        """
        Valida y limpia las entidades extraídas.
        
        Args:
            entities: Diccionario de entidades
            
        Returns:
            Diccionario validado
        """
        # Asegurar que existan todas las claves
        validated = {
            "companies": entities.get("companies", []),
            "events": entities.get("events", []),
        }
        
        # Limpiar empresas (normalizar tickers)
        if validated["companies"]:
            validated["companies"] = self._normalize_companies(validated["companies"])
        
        # Validar eventos
        if validated["events"]:
            validated["events"] = self._validate_events(validated["events"])
        
        return validated

    def _validate_with_finnhub(self, company: Dict) -> Optional[Dict]:
        """
        Valida y enriquece datos de empresa usando Finnhub API.

        Estrategia:
        1. Si hay ticker, validar con validate_and_resolve_ticker()
        2. Si ticker falla, buscar por nombre con search_company_by_name()
        3. Si ambos fallan, retornar None (empresa descartada)

        Args:
            company: Diccionario con datos de empresa del LLM

        Returns:
            Diccionario con datos oficiales de Finnhub, o None si no se encuentra
        """
        if not self._finnhub:
            return company  # Sin cliente Finnhub, retornar sin validar

        ticker = (company.get("ticker") or "").strip().upper()
        name = (company.get("name") or "").strip()

        # Clave de caché combinando ticker y nombre
        cache_key = f"{ticker}|{name}"
        if cache_key in self._validated_cache:
            return self._validated_cache[cache_key]

        validated = None

        # Estrategia 1: Validar por ticker
        if ticker:
            ticker_info = self._finnhub.validate_and_resolve_ticker(ticker)
            if ticker_info:
                # Obtener información completa de la empresa
                company_info = self._finnhub.get_company_info(ticker_info['ticker'])
                if company_info:
                    validated = company_info

        # Estrategia 2: Buscar por nombre si ticker falló
        if not validated and name:
            logger.debug(f"Ticker '{ticker}' no encontrado, buscando por nombre: {name}")
            validated = self._finnhub.search_company_by_name(name)

        # Guardar en caché (incluyendo None para evitar búsquedas repetidas)
        self._validated_cache[cache_key] = validated

        if validated:
            logger.debug(f"Empresa validada con Finnhub: {validated['ticker']} - {validated['name']}")
        else:
            logger.debug(f"Empresa no encontrada en Finnhub: ticker='{ticker}', name='{name}'")

        return validated

    def _normalize_companies(self, companies: List[Dict]) -> List[Dict]:
        """
        Normaliza información de empresas.
        Si hay cliente Finnhub disponible y validación habilitada,
        valida cada empresa contra Finnhub API.

        Args:
            companies: Lista de empresas

        Returns:
            Lista normalizada (con datos de Finnhub si validación está activa)
        """
        normalized = []
        seen_tickers = set()  # Evitar duplicados

        for company in companies:
            # Asegurar estructura
            if isinstance(company, str):
                company = {"name": company, "ticker": "", "sector": "None"}

            # Obtener valores (usar 'or' para manejar null del LLM)
            ticker = company.get("ticker") or ""
            name = company.get("name") or ""
            sector = company.get("sector") or "Not Specified"

            # Si no hay ni ticker ni nombre, skip
            if not ticker and not name:
                continue

            # Si validación Finnhub está habilitada y hay cliente disponible
            if settings.FINNHUB_VALIDATION_ENABLED and self._finnhub:
                validated = self._validate_with_finnhub(company)
                if validated:
                    validated_ticker = validated['ticker']
                    if validated_ticker not in seen_tickers:
                        seen_tickers.add(validated_ticker)
                        normalized.append({
                            "name": validated['name'],
                            "ticker": validated_ticker,
                            "sector": validated.get('sector', 'not specified')
                        })
                # Si no se validó, la empresa se descarta
                continue

            # Fallback: normalización local (sin Finnhub)
            # Normalizar ticker
            if ticker:
                # Quitar $ y otros símbolos
                ticker = ticker.replace("$", "").replace("#", "").strip()
                # Solo letras, números, puntos y guiones
                ticker = "".join(c for c in ticker if c.isalnum() or c in ".-")
                # Uppercase
                ticker = ticker.upper()

            # Si no hay ticker, usar nombre como ticker
            if not ticker and name:
                # Crear ticker desde nombre (primeras letras, max 10 chars)
                ticker = "".join(c for c in name if c.isalnum())[:10].upper()

            # Normalizar nombre
            name = name.strip() if name else ticker

            # Normalizar sector
            sector = sector.strip() if sector else "Not Specified"

            # Validar que ticker no sea vacío después de limpieza
            if ticker and len(ticker) > 0:
                if ticker not in seen_tickers:
                    seen_tickers.add(ticker)
                    normalized.append({
                        "name": name,
                        "ticker": ticker,
                        "sector": sector
                    })

        return normalized
    
    def _validate_events(self, events: List[Dict]) -> List[Dict]:
        """
        Valida eventos extraídos.
        
        Args:
            events: Lista de eventos
            
        Returns:
            Lista validada
        """
        valid_event_types = [
            "earnings", "merger", "acquisition", "product_launch",
            "layoff", "expansion", "partnership", "lawsuit",
            "bankruptcy", "dividend", "stock_split", "leadership_change", "general"
        ]
        validated = []
        
        for event in events:
            # Asegurar estructura
            if isinstance(event, str):
                event = {"type": "general", "description": event}
            
            event_type = (event.get("type") or "general").lower()

            # Validar tipo de evento
            if event_type not in valid_event_types:
                event_type = "general"

            description = (event.get("description") or "").strip()
            
            if description:  # Solo agregar si hay descripción
                validated.append({
                    "type": event_type,
                    "description": description
                })
        
        return validated

    def _filter_companies_in_text(self, companies: List[Dict], text: str) -> List[Dict]:
        """
        Filtra empresas que no aparecen en el texto por nombre o ticker.
        """
        if not companies:
            return []

        text_lower = text.lower()
        text_normalized = self._normalize_company_name(text_lower)
        filtered = []

        for company in companies:
            name = (company.get("name") or "").strip()
            ticker = (company.get("ticker") or "").strip()

            name_in_text = False
            if name:
                name_lower = name.lower()
                name_in_text = name_lower in text_lower
                if not name_in_text:
                    name_normalized = self._normalize_company_name(name_lower)
                    name_in_text = bool(name_normalized) and name_normalized in text_normalized
            ticker_in_text = False

            if ticker:
                ticker_pattern = r"\b" + re.escape(ticker.lower()) + r"\b"
                ticker_in_text = re.search(ticker_pattern, text_lower) is not None

            if name_in_text or ticker_in_text:
                filtered.append(company)

        return filtered

    def _normalize_company_name(self, name: str) -> str:
        """
        Normaliza nombres eliminando sufijos y puntuacion para comparar variantes.
        """
        suffixes = [
            "inc", "incorporated", "corp", "corporation", "co", "company",
            "ltd", "limited", "plc", "llc", "s.a", "s.a.", "sa", "sarl"
        ]
        normalized = name.lower()
        normalized = re.sub(r"[^\w\s]", " ", normalized)
        normalized = re.sub(r"\s+", " ", normalized).strip()

        parts = [p for p in normalized.split(" ") if p and p not in suffixes]
        return " ".join(parts).strip()
    
    def _empty_entities(self) -> Dict:
        """
        Retorna estructura vacía de entidades.
        
        Returns:
            Diccionario vacío
        """
        return {
            "companies": [],
            "events": [],
            "people": [],
            "products": []
        }
    
    def extract_and_analyze(self, text: str, sentiment: str) -> Dict:
        """
        Extrae entidades y las combina con el sentimiento.
        
        Args:
            text: Texto de la noticia
            sentiment: Sentimiento clasificado
            
        Returns:
            Diccionario completo con entidades y sentimiento
        """
        logger.info("Extrayendo entidades y analizando...")
        
        # Extraer entidades
        entities = self.extract(text)
        
        # Normalizar sentimiento
        sentiment_normalized = self._normalize_sentiment(sentiment)
        
        # Calcular score
        sentiment_score = self._sentiment_to_score(sentiment_normalized)
        
        # Combinar todo
        result = {
            "text": text,
            "sentiment": sentiment_normalized,
            "sentiment_score": sentiment_score,
            "entities": entities
        }
        
        return result
    
    def _normalize_sentiment(self, sentiment: str) -> str:
        """
        Normaliza el sentimiento a formato estándar.
        
        Args:
            sentiment: Sentimiento original
            
        Returns:
            'positive', 'negative', 'neutral'
        """
        sentiment = sentiment.lower().strip()
        
        if any(word in sentiment for word in ['positive', 'bullish', 'pos']):
            return 'positive'
        elif any(word in sentiment for word in ['negative', 'bearish', 'neg']):
            return 'negative'
        else:
            return 'neutral'
    
    def _sentiment_to_score(self, sentiment: str) -> float:
        """
        Convierte sentimiento a score numérico.
        
        Args:
            sentiment: 'positive', 'negative', 'neutral'
            
        Returns:
            Score de -1 a 1
        """
        score_map = {
            'positive': 0.8,
            'negative': -0.8,
            'neutral': 0.0
        }
        return score_map.get(sentiment.lower(), 0.0)
    
    def batch_extract(self, texts: List[str], sentiments: List[str]) -> List[Dict]:
        """
        Extrae entidades de múltiples textos.
        
        Args:
            texts: Lista de textos
            sentiments: Lista de sentimientos correspondientes
            
        Returns:
            Lista de resultados
        """
        logger.info(f"Procesando batch de {len(texts)} textos...")
        
        results = []
        
        for i, (text, sentiment) in enumerate(zip(texts, sentiments)):
            logger.info(f"Procesando texto {i+1}/{len(texts)}")
            
            try:
                result = self.extract_and_analyze(text, sentiment)
                results.append(result)
            except Exception as e:
                logger.error(f"Error procesando texto {i+1}: {e}")
                # Agregar resultado vacío para mantener el orden
                results.append({
                    "text": text,
                    "sentiment": self._normalize_sentiment(sentiment),
                    "sentiment_score": self._sentiment_to_score(sentiment),
                    "entities": self._empty_entities(),
                    "error": str(e)
                })
        
        logger.info(f"Batch completado: {len(results)} textos procesados")
        return results


# Instancia global
entity_extractor = EntityExtractor()
