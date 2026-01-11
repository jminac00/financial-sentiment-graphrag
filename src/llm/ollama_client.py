"""
Cliente para interactuar con Ollama (LLM local).
"""

import json
import re
import requests
from typing import Dict, Optional, List
from src.config.settings import settings
from src.utils.logger import setup_logger

logger = setup_logger(__name__)


class OllamaClient:
    """Cliente para Ollama API"""
    
    def __init__(self, host: Optional[str] = None):
        """
        Args:
            host: URL del servidor Ollama (usa settings si no se especifica)
        """
        self.host = host or settings.OLLAMA_HOST
        self.timeout = 180  
        # 3 minutos
        
    def _make_request(
        self,
        model: str,
        prompt: str,
        system: Optional[str] = None,
        temperature: float = 0.7,
        top_p: Optional[float] = None,
        repeat_penalty: Optional[float] = None,
        max_tokens: int = 2000,
        force_json: bool = False
    ) -> str:
        """
        Hace una petición a Ollama.

        Args:
            model: Nombre del modelo
            prompt: Prompt del usuario
            system: System prompt (opcional)
            temperature: Temperatura (0-1)
            top_p: Top-p para muestreo
            repeat_penalty: Penalización por repetición
            max_tokens: Máximo de tokens
            force_json: Si es True, fuerza respuesta en JSON válido

        Returns:
            Respuesta del modelo
        """
        url = f"{self.host}/api/generate"

        payload = {
            "model": model,
            "prompt": prompt,
            "stream": False,
            "options": {
                "temperature": temperature,
                "top_p": top_p,
                "repeat_penalty": repeat_penalty,
                "num_predict": max_tokens
            }
        }

        # Añadir opciones top_p y repeat_penalty si no son None
        if top_p is not None:
            payload["options"]["top_p"] = top_p

        if repeat_penalty is not None:
            payload["options"]["repeat_penalty"] = repeat_penalty

        # Forzar formato JSON si se solicita
        if force_json:
            payload["format"] = "json"

        if system:
            payload["system"] = system
        
        try:
            logger.debug(f"Llamando a Ollama: modelo={model}, prompt_len={len(prompt)}")
            
            response = requests.post(
                url,
                json=payload,
                timeout=self.timeout
            )
            response.raise_for_status()
            
            result = response.json()
            answer = result.get("response", "")
            
            logger.debug(f"Respuesta recibida: {len(answer)} caracteres")
            return answer
            
        except requests.exceptions.Timeout:
            logger.error(f"Timeout al llamar a Ollama (>{self.timeout}s)")
            raise
        except requests.exceptions.RequestException as e:
            logger.error(f"Error en petición a Ollama: {e}")
            raise
        except Exception as e:
            logger.error(f"Error inesperado en Ollama: {e}")
            raise

    def _parse_json_response(self, response: str):
        """
        Extrae y parsea el primer bloque JSON encontrado en la respuesta.
        """
        text = response.strip()

        # Prefer fenced JSON blocks if present
        fenced_match = re.search(
            r"```(?:json)?\s*([\s\S]*?)\s*```",
            text,
            flags=re.IGNORECASE
        )
        if fenced_match:
            text = fenced_match.group(1).strip()
        else:
            # Fallback: find the first JSON object/array start
            start_candidates = [idx for idx in (text.find("{"), text.find("[")) if idx != -1]
            if start_candidates:
                text = text[min(start_candidates):]

        decoder = json.JSONDecoder()
        parsed, _ = decoder.raw_decode(text)
        return parsed
    
    def extract_entities(self, text: str) -> Dict:
        """
        Extrae entidades de un texto usando el modelo configurado.
        
        Args:
            text: Texto financiero
            
        Returns:
            Diccionario con entidades extraídas
        """
        from src.llm.prompts import ENTITY_EXTRACTION_PROMPT
        
        model = settings.OLLAMA_MODEL_ENTITY
        prompt = ENTITY_EXTRACTION_PROMPT.format(text=text)
        
        logger.info(f"Extrayendo entidades con modelo {model}")
        
        response = self._make_request(
            model=model,
            prompt=prompt,
            temperature=0.3,  # Baja temperatura para extracción
            max_tokens=3000,  # Aumentar límite para entidades complejas
            force_json=True   # Forzar JSON válido
        )
        
        # Parsear respuesta JSON
        try:
            entities = self._parse_json_response(response)
            logger.debug(f"Entidades extraídas: {entities}")
            return entities
            
        except json.JSONDecodeError as e:
            logger.error(f"Error parseando JSON de entidades: {e}")
            logger.error(f"Respuesta cruda: {response}")
            # Retornar estructura vacía
            return {
                "companies": [],
                "events": []
            }
    
    def analyze_sentiment(
        self,
        text: str,
        context: Optional[str] = None,
        use_reference_prompt: bool = True,
        target_company: Optional[str] = None
    ) -> Dict:
        """
        Analiza el sentimiento de un texto.

        Args:
            text: Texto a analizar
            context: Contexto de noticias de referencia similares (opcional)
            use_reference_prompt: Si True y hay contexto, usa prompt especializado
                                  para noticias de referencia
            target_company: Empresa objetivo para el análisis de sentimiento.
                           El mismo texto puede tener diferente sentimiento
                           dependiendo de la empresa analizada.

        Returns:
            Diccionario con análisis de sentimiento
        """
        model = settings.OLLAMA_MODEL_SENTIMENT
        company_label = target_company or "the company"

        # Seleccionar prompt según si hay contexto de referencia
        if context and use_reference_prompt:
            # Usar prompt especializado para contexto de noticias de referencia
            from src.llm.prompts import SENTIMENT_WITH_REFERENCE_CONTEXT_PROMPT
            prompt = SENTIMENT_WITH_REFERENCE_CONTEXT_PROMPT.format(
                context=context,
                text=text,
                target_company=company_label
            )
            logger.info(
                f"Analizando sentimiento para {company_label} con modelo {model} "
                f"(CON contexto de referencia: {len(context)} chars)"
            )
        else:
            # Usar prompt básico sin contexto
            from src.llm.prompts import SENTIMENT_ANALYSIS_PROMPT
            prompt = SENTIMENT_ANALYSIS_PROMPT.format(
                text=text,
                target_company=company_label
            )
            logger.info(f"Analizando sentimiento para {company_label} con modelo {model} (sin contexto)")

        response = self._make_request(
            model=model,
            prompt=prompt,
            temperature=0.2,  # Baja temperatura para análisis consistente
            top_p=0.9,
            repeat_penalty=1.1,
            force_json=True  # Forzar JSON válido
        )

        # Parsear respuesta JSON
        try:
            sentiment = self._parse_json_response(response)
            logger.debug(f"Sentimiento: {sentiment}")
            return sentiment

        except json.JSONDecodeError as e:
            logger.error(f"Error parseando JSON de sentimiento: {e}")
            logger.error(f"Respuesta cruda: {response}")
            # Retornar neutral por defecto
            return {
                "sentiment": "neutral",
                "score": 0.0,
                "confidence": 0.0,
                "reasoning": "Error al procesar"
            }
    
    def detect_events(self, text: str) -> List[Dict]:
        """
        Detecta eventos financieros en un texto.
        
        Args:
            text: Texto financiero
            
        Returns:
            Lista de eventos detectados
        """
        from src.llm.prompts import EVENT_DETECTION_PROMPT
        
        model = settings.OLLAMA_MODEL_EVENT
        prompt = EVENT_DETECTION_PROMPT.format(text=text)
        
        logger.info(f"Detectando eventos con modelo {model}")
        
        response = self._make_request(
            model=model,
            prompt=prompt,
            temperature=0.4,
            force_json=True  # Forzar JSON válido
        )
        
        try:
            result = self._parse_json_response(response)
            events = result.get("events", [])
            logger.debug(f"Eventos detectados: {len(events)}")
            return events
            
        except json.JSONDecodeError as e:
            logger.error(f"Error parseando JSON de eventos: {e}")
            return []
    
    def check_connection(self) -> bool:
        """
        Verifica que Ollama esté disponible.
        
        Returns:
            True si está disponible, False si no
        """
        try:
            url = f"{self.host}/api/tags"
            response = requests.get(url, timeout=5)
            response.raise_for_status()
            
            models = response.json().get("models", [])
            logger.info(f"Ollama disponible con {len(models)} modelos")
            return True
            
        except Exception as e:
            logger.error(f"Ollama no disponible: {e}")
            return False
    
    def list_models(self) -> List[str]:
        """
        Lista los modelos disponibles en Ollama.

        Returns:
            Lista de nombres de modelos
        """
        try:
            url = f"{self.host}/api/tags"
            response = requests.get(url, timeout=5)
            response.raise_for_status()

            models_data = response.json().get("models", [])
            models = [m.get("name", "") for m in models_data]

            logger.info(f"Modelos disponibles: {models}")
            return models

        except Exception as e:
            logger.error(f"Error listando modelos: {e}")
            return []

    def generate_sentiment_explanation(
        self,
        ticker: str,
        sentiment: str,
        score: float,
        confidence: float,
        top_news: List[Dict],
        distribution: Dict[str, int]
    ) -> str:
        """
        Genera una explicación del sentimiento calculado usando LLM.

        Args:
            ticker: Ticker de la empresa
            sentiment: Sentimiento global calculado ('positive', 'negative', 'neutral')
            score: Score de sentimiento (-1 a 1)
            confidence: Confianza global (0 a 1)
            top_news: Lista de noticias más relevantes con campos:
                      headline, sentiment, sentiment_score, impact_weight
            distribution: Distribución {positive, negative, neutral}

        Returns:
            Explicación en español
        """
        from src.llm.prompts import SENTIMENT_EXPLANATION_PROMPT

        # Formatear noticias para el prompt
        news_list = "\n".join([
            f"- [{n.get('sentiment', 'neutral').upper()}] "
            f"(score: {n.get('sentiment_score', 0):.2f}, "
            f"weight: {n.get('impact_weight', 0):.2f}): "
            f"{n.get('headline', 'No headline')[:100]}..."
            for n in top_news
        ])

        prompt = SENTIMENT_EXPLANATION_PROMPT.format(
            ticker=ticker,
            sentiment=sentiment,
            score=f"{score:.2f}",
            confidence=f"{confidence:.2f}",
            news_list=news_list,
            positive_count=distribution.get('positive', 0),
            negative_count=distribution.get('negative', 0),
            neutral_count=distribution.get('neutral', 0)
        )

        model = settings.OLLAMA_MODEL_SENTIMENT

        logger.info(f"Generando explicación de sentimiento para {ticker} con modelo {model}")

        response = self._make_request(
            model=model,
            prompt=prompt,
            temperature=0.4,  # Un poco más creativo para texto narrativo
            max_tokens=500
        )

        return response.strip()

    def generate_comparison_analysis(
        self,
        companies_data: List[Dict]
    ) -> str:
        """
        Genera un análisis comparativo de múltiples empresas usando LLM.

        Args:
            companies_data: Lista de diccionarios con datos de cada empresa:
                           ticker, name, sentiment_score, global_sentiment,
                           confidence_score, total_news, distribution

        Returns:
            Análisis comparativo en español
        """
        from src.llm.prompts import COMPARISON_ANALYSIS_PROMPT

        # Formatear datos de empresas para el prompt
        companies_str = "\n".join([
            f"- {c.get('ticker', 'N/A')} ({c.get('name', 'N/A')}): "
            f"Sentimiento: {c.get('global_sentiment', 'neutral').upper()}, "
            f"Score: {c.get('sentiment_score', 0.0):+.2f}, "
            f"Confianza: {c.get('confidence_score', 0.0):.0%}, "
            f"Noticias: {c.get('total_news', 0)}, "
            f"Distribución: +{c.get('distribution', {}).get('positive', 0)}/"
            f"-{c.get('distribution', {}).get('negative', 0)}/"
            f"~{c.get('distribution', {}).get('neutral', 0)}"
            for c in companies_data
        ])

        prompt = COMPARISON_ANALYSIS_PROMPT.format(companies_data=companies_str)

        model = settings.OLLAMA_MODEL_SENTIMENT

        logger.info(f"Generando análisis comparativo para {len(companies_data)} empresas")

        response = self._make_request(
            model=model,
            prompt=prompt,
            temperature=0.4,
            max_tokens=400
        )

        return response.strip()


# Instancia global
ollama_client = OllamaClient()
