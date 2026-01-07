"""
Inicializador de LLMs y Embeddings para LlamaIndex usando Ollama.
Centraliza la creación de modelos para evitar duplicación.
"""

from typing import Optional

from src.config.settings import settings
from src.utils.logger import setup_logger

logger = setup_logger(__name__)


def _resolve_model_name(model_name: Optional[str], model_type: str) -> str:
    """
    Resuelve el nombre del modelo según tipo y configuración.
    
    Args:
        model_name: Nombre explícito del modelo (opcional)
        model_type: Tipo de modelo (entity, sentiment, event)
        
    Returns:
        Nombre del modelo resuelto
    """
    if model_name:
        return model_name

    model_map = {
        "entity": settings.OLLAMA_MODEL_ENTITY,
        "sentiment": settings.OLLAMA_MODEL_SENTIMENT,
        "event": settings.OLLAMA_MODEL_EVENT,
    }

    if model_type not in model_map:
        raise ValueError(
            f"Tipo de modelo inválido '{model_type}'. Usa: {', '.join(model_map.keys())}."
        )

    return model_map[model_type]


def get_llamaindex_llm(
    model_name: Optional[str] = None,
    model_type: str = "sentiment",
    host: Optional[str] = None,
    **kwargs,
):
    """
    Inicializa y retorna un LLM de LlamaIndex con backend Ollama.

    Args:
        model_name: Nombre explícito del modelo (opcional).
        model_type: Tipo de modelo (entity, sentiment, event).
        host: URL del servidor Ollama (usa settings si no se especifica).
        **kwargs: Parámetros extra para la clase Ollama de LlamaIndex.

    Returns:
        Instancia de Ollama (LlamaIndex).
    """
    ollama_host = host or settings.OLLAMA_HOST
    resolved_model = _resolve_model_name(model_name, model_type)

    logger.info(
        "Inicializando LlamaIndex Ollama LLM: model=%s, host=%s, type=%s",
        resolved_model,
        ollama_host,
        model_type,
    )

    try:
        from llama_index.llms.ollama import Ollama
    except ImportError as exc:
        logger.error(
            "No se pudo importar llama_index.llms.ollama. "
            "Asegura que 'llama-index-llms-ollama' esté instalado."
        )
        raise

    try:
        llm = Ollama(model=resolved_model, base_url=ollama_host, **kwargs)
        logger.info(
            "✓ LlamaIndex Ollama LLM inicializado: model=%s",
            resolved_model,
        )
        return llm
    except Exception as exc:
        logger.error("Error inicializando LlamaIndex Ollama LLM: %s", exc)
        raise


def get_llamaindex_embeddings(
    model_name: Optional[str] = None,
    host: Optional[str] = None,
    **kwargs,
):
    """
    Inicializa y retorna un modelo de embeddings de LlamaIndex con backend Ollama.
    
    Args:
        model_name: Nombre del modelo de embeddings (opcional, usa settings si no se especifica)
        host: URL del servidor Ollama (usa settings si no se especifica)
        **kwargs: Parámetros extra para OllamaEmbedding
        
    Returns:
        Instancia de OllamaEmbedding (LlamaIndex)
    """
    ollama_host = host or settings.OLLAMA_HOST
    embedding_model = model_name or settings.OLLAMA_MODEL_EMBEDDING
    
    logger.info(
        "Inicializando LlamaIndex Ollama Embeddings: model=%s, host=%s",
        embedding_model,
        ollama_host,
    )
    
    try:
        from llama_index.embeddings.ollama import OllamaEmbedding
    except ImportError as exc:
        logger.error(
            "No se pudo importar llama_index.embeddings.ollama. "
            "Asegura que 'llama-index-embeddings-ollama' esté instalado."
        )
        raise
    
    try:
        embed_model = OllamaEmbedding(
            model_name=embedding_model,
            base_url=ollama_host,
            **kwargs
        )
        logger.info(
            "✓ LlamaIndex Ollama Embeddings inicializado: model=%s",
            embedding_model,
        )
        return embed_model
    except Exception as exc:
        logger.error("Error inicializando LlamaIndex Ollama Embeddings: %s", exc)
        raise


# Función de conveniencia para crear ambos (LLM + Embeddings) de una vez
def get_llamaindex_models(
    llm_model_name: Optional[str] = None,
    llm_model_type: str = "sentiment",
    embed_model_name: Optional[str] = None,
    host: Optional[str] = None,
):
    """
    Inicializa y retorna tanto LLM como modelo de embeddings.
    Útil para componentes que necesitan ambos (ej: GraphRAG pipeline).
    
    Args:
        llm_model_name: Nombre del LLM (opcional)
        llm_model_type: Tipo de LLM (entity, sentiment, event)
        embed_model_name: Nombre del modelo de embeddings (opcional)
        host: URL del servidor Ollama (usa settings si no se especifica)
        
    Returns:
        Tupla (llm, embed_model)
    """
    logger.info("Inicializando LLM y Embeddings para LlamaIndex")
    
    llm = get_llamaindex_llm(
        model_name=llm_model_name,
        model_type=llm_model_type,
        host=host,
        request_timeout=120,  # Timeout extendido para LLM
    )
    
    embed_model = get_llamaindex_embeddings(
        model_name=embed_model_name,
        host=host,
        request_timeout=120,  # Timeout extendido para embeddings
    )
    
    logger.info("✓ LLM y Embeddings inicializados correctamente")
    return llm, embed_model