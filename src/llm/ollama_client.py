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
        self.timeout = 180  # 3 minutos timeout para modelos cloud grandes
        
    def _make_request(
        self,
        model: str,
        prompt: str,
        system: Optional[str] = None,
        temperature: float = 0.7,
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
                "num_predict": max_tokens
            }
        }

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
    
    def analyze_sentiment(self, text: str, context: Optional[str] = None) -> Dict:
        """
        Analiza el sentimiento de un texto.
        
        Args:
            text: Texto a analizar
            context: Contexto adicional (opcional)
            
        Returns:
            Diccionario con análisis de sentimiento
        """
        from src.llm.prompts import SENTIMENT_ANALYSIS_PROMPT
        
        model = settings.OLLAMA_MODEL_SENTIMENT
        
        # Construir prompt con contexto si existe
        if context:
            full_text = f"Contexto:\n{context}\n\nTexto a analizar:\n{text}"
        else:
            full_text = text
        
        prompt = SENTIMENT_ANALYSIS_PROMPT.format(text=full_text)
        
        logger.info(f"Analizando sentimiento con modelo {model}")
        
        response = self._make_request(
            model=model,
            prompt=prompt,
            temperature=0.5,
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


# Instancia global
ollama_client = OllamaClient()
