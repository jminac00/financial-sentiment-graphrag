"""
Configuración centralizada del proyecto.
Carga variables de entorno y proporciona acceso a configuración.
"""

import os
from pathlib import Path
from typing import Optional
from dotenv import load_dotenv

# Cargar variables de entorno
load_dotenv()

# Directorio raíz del proyecto
PROJECT_ROOT = Path(__file__).parent.parent.parent
DATA_DIR = PROJECT_ROOT / "data"
LOGS_DIR = PROJECT_ROOT / "logs"
CACHE_DIR = PROJECT_ROOT / ".cache"

# Crear directorios si no existen
DATA_DIR.mkdir(exist_ok=True)
LOGS_DIR.mkdir(exist_ok=True)
CACHE_DIR.mkdir(exist_ok=True)


class Settings:
    """Configuración del proyecto"""
    
    # Entorno
    ENVIRONMENT: str = os.getenv("ENVIRONMENT", "development")
    DEBUG: bool = os.getenv("DEBUG", "false").lower() == "true"
    
    # APIs de Noticias
    FINNHUB_API_KEY: str = os.getenv("FINNHUB_API_KEY", "")
    ALPHA_VANTAGE_API_KEY: str = os.getenv("ALPHA_VANTAGE_API_KEY", "")
    
    # Neo4j
    NEO4J_URI: str = os.getenv("NEO4J_URI", "bolt://localhost:7687")
    NEO4J_USER: str = os.getenv("NEO4J_USER", "neo4j")
    NEO4J_PASSWORD: str = os.getenv("NEO4J_PASSWORD", "")
    NEO4J_DATABASE: str = os.getenv("NEO4J_DATABASE", "neo4j")
    
    # Ollama
    OLLAMA_HOST: str = os.getenv("OLLAMA_HOST", "http://localhost:11434")
    
    # LlamaIndex (GraphRAG)
    # Estrategias soportadas: similarity, keyword
    LLAMAINDEX_RETRIEVER_STRATEGY: str = os.getenv(
        "LLAMAINDEX_RETRIEVER_STRATEGY", "similarity"
    ).lower()
    LLAMAINDEX_RETRIEVER_TOP_K: int = int(os.getenv("LLAMAINDEX_RETRIEVER_TOP_K", "6"))
    
    # Modelos LLM según entorno
    @property
    def OLLAMA_MODEL_ENTITY(self) -> str:
        if self.ENVIRONMENT == "production":
            return os.getenv("OLLAMA_MODEL_ENTITY_PROD", "mistral:7b")
        return os.getenv("OLLAMA_MODEL_ENTITY_DEV", "llama3.2:3b")
    
    @property
    def OLLAMA_MODEL_SENTIMENT(self) -> str:
        if self.ENVIRONMENT == "production":
            return os.getenv("OLLAMA_MODEL_SENTIMENT_PROD", "llama3.1:8b")
        return os.getenv("OLLAMA_MODEL_SENTIMENT_DEV", "llama3.2:3b")
    
    @property
    def OLLAMA_MODEL_EVENT(self) -> str:
        if self.ENVIRONMENT == "production":
            return os.getenv("OLLAMA_MODEL_EVENT_PROD", "mistral:7b")
        return os.getenv("OLLAMA_MODEL_EVENT_DEV", "llama3.2:3b")
    
    # Modelo de embeddings
    OLLAMA_MODEL_EMBEDDING: str = os.getenv("OLLAMA_MODEL_EMBEDDING", "nomic-embed-text")
    
    # Logging
    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")
    LOG_FILE: Path = LOGS_DIR / os.getenv("LOG_FILE", "app.log")
    
    # Cache
    CACHE_DIR: Path = Path(os.getenv("CACHE_DIR", str(CACHE_DIR)))
    CACHE_EXPIRY_HOURS: int = int(os.getenv("CACHE_EXPIRY_HOURS", "24"))
    
    # Procesamiento de noticias
    NEWS_LOOKBACK_DAYS: int = int(os.getenv("NEWS_LOOKBACK_DAYS", "7"))
    NEWS_BATCH_SIZE: int = int(os.getenv("NEWS_BATCH_SIZE", "10"))

    # Procesamiento paralelo de noticias
    NEWS_PROCESSING_WORKERS: int = int(os.getenv("NEWS_PROCESSING_WORKERS", "2"))
    MAX_NEWS_TO_PROCESS: int = int(os.getenv("MAX_NEWS_TO_PROCESS", "20"))

    # Sentimiento
    SENTIMENT_THRESHOLD_POSITIVE: float = float(os.getenv("SENTIMENT_THRESHOLD_POSITIVE", "0.2"))
    SENTIMENT_THRESHOLD_NEGATIVE: float = float(os.getenv("SENTIMENT_THRESHOLD_NEGATIVE", "-0.2"))
    ALERT_THRESHOLD_HIGH: float = float(os.getenv("ALERT_THRESHOLD_HIGH", "0.7"))
    ALERT_THRESHOLD_LOW: float = float(os.getenv("ALERT_THRESHOLD_LOW", "-0.7"))

    # Contexto de referencia para análisis de sentimiento
    # Habilita el uso de noticias de referencia similares como contexto para el LLM
    REFERENCE_CONTEXT_ENABLED: bool = os.getenv(
        "REFERENCE_CONTEXT_ENABLED", "true"
    ).lower() == "true"
    # Número de noticias de referencia similares a recuperar
    REFERENCE_CONTEXT_TOP_K: int = int(os.getenv("REFERENCE_CONTEXT_TOP_K", "3"))
    # Máximo de caracteres para el contexto de referencia
    REFERENCE_CONTEXT_MAX_CHARS: int = int(os.getenv("REFERENCE_CONTEXT_MAX_CHARS", "2000"))

    # Scheduler
    DAILY_REPORT_TIME: str = os.getenv("DAILY_REPORT_TIME", "09:30")
    HOURLY_CHECK_INTERVAL: int = int(os.getenv("HOURLY_CHECK_INTERVAL", "60"))
    TIMEZONE: str = os.getenv("TIMEZONE", "America/New_York")
    
    # Email (opcional)
    ENABLE_EMAIL_REPORTS: bool = os.getenv("ENABLE_EMAIL_REPORTS", "false").lower() == "true"
    SMTP_HOST: str = os.getenv("SMTP_HOST", "smtp.gmail.com")
    SMTP_PORT: int = int(os.getenv("SMTP_PORT", "587"))
    SMTP_USE_TLS: bool = os.getenv("SMTP_USE_TLS", "true").lower() == "true"
    SMTP_USER: str = os.getenv("SMTP_USER", "")
    SMTP_PASSWORD: str = os.getenv("SMTP_PASSWORD", "")
    EMAIL_RECIPIENTS: str = os.getenv("EMAIL_RECIPIENTS", "")
    
    # Rate Limiting
    FINNHUB_RATE_LIMIT_CALLS: int = int(os.getenv("FINNHUB_RATE_LIMIT_CALLS", "60"))
    FINNHUB_RATE_LIMIT_PERIOD: int = int(os.getenv("FINNHUB_RATE_LIMIT_PERIOD", "60"))

    # Validación de empresas con Finnhub
    # Si está habilitado, las empresas extraídas se validan contra Finnhub API
    FINNHUB_VALIDATION_ENABLED: bool = os.getenv(
        "FINNHUB_VALIDATION_ENABLED", "true"
    ).lower() == "true"
    
    ALPHA_VANTAGE_RATE_LIMIT_CALLS: int = int(os.getenv("ALPHA_VANTAGE_RATE_LIMIT_CALLS", "25"))
    ALPHA_VANTAGE_RATE_LIMIT_PERIOD: int = int(os.getenv("ALPHA_VANTAGE_RATE_LIMIT_PERIOD", "86400"))
    
    # S&P500
    SP500_UPDATE_INTERVAL_DAYS: int = int(os.getenv("SP500_UPDATE_INTERVAL_DAYS", "30"))
    
    # Development
    DEV_LIMIT_COMPANIES: int = int(os.getenv("DEV_LIMIT_COMPANIES", "0"))
    
    # Dataset inicial
    INITIAL_DATASET_PATH: Path = DATA_DIR / "initial_data.csv"
    BATCH_PROCESS_SIZE: int = 100  # Procesar de 100 en 100
    
    def validate(self) -> bool:
        """Valida que las configuraciones críticas estén presentes"""
        errors = []
        
        if not self.NEO4J_PASSWORD:
            errors.append("NEO4J_PASSWORD no está configurado")
        
        if not self.INITIAL_DATASET_PATH.exists():
            errors.append(f"Dataset inicial no encontrado en {self.INITIAL_DATASET_PATH}")
            
        if self.LLAMAINDEX_RETRIEVER_TOP_K < 1:
            errors.append("LLAMAINDEX_RETRIEVER_TOP_K debe ser >= 1")
        
        if self.LLAMAINDEX_RETRIEVER_STRATEGY not in {"similarity", "keyword"}:
            errors.append("LLAMAINDEX_RETRIEVER_STRATEGY debe ser 'similarity' o 'keyword'")
        
        if errors:
            print("❌ Errores de configuración:")
            for error in errors:
                print(f"  - {error}")
            return False
        
        return True


# Instancia global de configuración
settings = Settings()


# Función helper para obtener configuración
def get_settings() -> Settings:
    """Retorna la instancia de configuración"""
    return settings