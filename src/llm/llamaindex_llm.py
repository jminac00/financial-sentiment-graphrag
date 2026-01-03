"""
Inicializador de LLMs para LlamaIndex usando Ollama.
"""

from typing import Optional

from src.config.settings import settings
from src.utils.logger import setup_logger

logger = setup_logger(__name__)


def _resolve_model_name(model_name: Optional[str], model_type: str) -> str:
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
        "Inicializando LlamaIndex Ollama: model=%s host=%s type=%s",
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
        logger.info("LlamaIndex Ollama inicializado correctamente.")
        return llm
    except Exception as exc:
        logger.error("Error inicializando LlamaIndex Ollama: %s", exc)
        raise