"""
Fichero para hacer pruebas independientes al proyecto durante el desarrollo.
"""

import finnhub
import time
from datetime import datetime, timedelta
from typing import List, Dict, Optional
from src.config.settings import settings
from src.graph.neo4j_manager import Neo4jManager
from src.processors.entity_extractor import EntityExtractor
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

        logger.info("FinnhubClient inicializado con librería oficial")

        print(self.client.symbol_lookup('apple'))

