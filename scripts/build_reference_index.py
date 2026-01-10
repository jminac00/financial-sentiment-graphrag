"""
Script para construir el indice vectorial de noticias de referencia.
Usa LlamaIndex VectorStoreIndex con embeddings de Ollama.

Este script debe ejecutarse una vez despues de cargar el dataset inicial
para crear el indice que permite busqueda semantica rapida.

Usage:
    python scripts/build_reference_index.py          # Construir si no existe
    python scripts/build_reference_index.py --force  # Reconstruir
"""

import sys
from pathlib import Path
from typing import cast

# Add project root to path for imports
PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from llama_index.core import (
    Document,
    VectorStoreIndex,
    StorageContext,
    Settings,
    load_index_from_storage,
)
from llama_index.embeddings.ollama import OllamaEmbedding

from src.graph.neo4j_manager import neo4j_manager
from src.config.settings import settings
from src.utils.logger import setup_logger

logger = setup_logger(__name__)

# Path for persistent storage
INDEX_STORAGE_PATH = settings.CACHE_DIR / "reference_index"


def build_reference_index(force_rebuild: bool = False) -> None:
    """
    Construye el indice vectorial de noticias de referencia.

    Lee las noticias de referencia desde Neo4j, crea documentos de LlamaIndex,
    genera embeddings con Ollama y persiste el indice en disco.

    Args:
        force_rebuild: Si True, reconstruye incluso si existe
    """
    # Check if index already exists
    if INDEX_STORAGE_PATH.exists() and not force_rebuild:
        logger.info("Indice existente encontrado en %s", INDEX_STORAGE_PATH)
        logger.info("Usa --force para reconstruir")
        return

    logger.info("=" * 60)
    logger.info("CONSTRUYENDO INDICE DE NOTICIAS DE REFERENCIA")
    logger.info("=" * 60)

    # 1. Configure LlamaIndex settings
    logger.info("[1/4] Configurando modelo de embeddings...")
    embed_model = OllamaEmbedding(
        model_name=settings.OLLAMA_MODEL_EMBEDDING,
        base_url=settings.OLLAMA_HOST,
    )
    Settings.embed_model = embed_model
    Settings.chunk_size = 1024

    logger.info("  Modelo: %s", settings.OLLAMA_MODEL_EMBEDDING)
    logger.info("  Host: %s", settings.OLLAMA_HOST)

    # 2. Fetch reference news from Neo4j
    logger.info("[2/4] Obteniendo noticias de referencia de Neo4j...")
    query = """
    MATCH (n:News)-[:MENTIONS]->(c:Company)
    WHERE n.is_reference = true
    RETURN n.id AS id,
           n.text AS text,
           n.sentiment AS sentiment,
           n.sentiment_score AS sentiment_score,
           collect(DISTINCT c.ticker) AS companies
    """
    reference_news = neo4j_manager.execute_query(query)
    logger.info("  Encontradas %d noticias de referencia", len(reference_news))

    if not reference_news:
        logger.warning("No se encontraron noticias de referencia en Neo4j")
        logger.warning("Asegurate de haber ejecutado: python scripts/process_initial_dataset.py")
        return

    # 3. Create LlamaIndex Documents
    logger.info("[3/4] Creando documentos de LlamaIndex...")
    documents = []
    for news in reference_news:
        # Validate text content
        text = news.get("text", "")
        if not text or len(text.strip()) < 10:
            continue

        doc = Document(
            text=text,
            doc_id=news["id"],
            extra_info={
                "sentiment": news.get("sentiment"),
                "sentiment_score": news.get("sentiment_score"),
                "companies": news.get("companies", []),
                "is_reference": True,
            },
        )
        documents.append(doc)

    logger.info("  Creados %d documentos validos", len(documents))

    if not documents:
        logger.error("No se pudieron crear documentos validos")
        return

    # 4. Build and persist VectorStoreIndex
    logger.info("[4/4] Construyendo VectorStoreIndex (esto puede tardar varios minutos)...")
    logger.info("  Generando embeddings para %d documentos...", len(documents))

    index = VectorStoreIndex.from_documents(
        documents,
        show_progress=True,
    )

    # Persist to disk
    INDEX_STORAGE_PATH.mkdir(parents=True, exist_ok=True)
    index.storage_context.persist(persist_dir=str(INDEX_STORAGE_PATH))

    logger.info("=" * 60)
    logger.info("INDICE CONSTRUIDO Y GUARDADO")
    logger.info("=" * 60)
    logger.info("  Ubicacion: %s", INDEX_STORAGE_PATH)
    logger.info("  Documentos indexados: %d", len(documents))
    logger.info("")
    logger.info("Ahora puedes ejecutar: python main.py analyze --ticker AAPL")


def load_reference_index() -> VectorStoreIndex:
    """
    Carga el indice de referencia desde disco.

    Returns:
        VectorStoreIndex cargado

    Raises:
        FileNotFoundError: Si el indice no existe
    """
    if not INDEX_STORAGE_PATH.exists():
        raise FileNotFoundError(
            f"Indice no encontrado en {INDEX_STORAGE_PATH}. "
            "Ejecuta primero: python scripts/build_reference_index.py"
        )

    # Configure embeddings for loading
    embed_model = OllamaEmbedding(
        model_name=settings.OLLAMA_MODEL_EMBEDDING,
        base_url=settings.OLLAMA_HOST,
    )
    Settings.embed_model = embed_model

    # Load from disk
    storage_context = StorageContext.from_defaults(persist_dir=str(INDEX_STORAGE_PATH))
    index = load_index_from_storage(storage_context)

    return index


def get_index_stats() -> dict:
    """
    Obtiene estadisticas del indice existente.

    Returns:
        Diccionario con estadisticas o None si no existe
    """
    if not INDEX_STORAGE_PATH.exists():
        return {"exists": False}

    # Check files
    files = list(INDEX_STORAGE_PATH.glob("*.json"))
    total_size = sum(f.stat().st_size for f in files)

    return {
        "exists": True,
        "path": str(INDEX_STORAGE_PATH),
        "files": [f.name for f in files],
        "total_size_mb": round(total_size / (1024 * 1024), 2),
    }


if __name__ == "__main__":
    force = "--force" in sys.argv

    if "--stats" in sys.argv:
        stats = get_index_stats()
        if stats["exists"]:
            print(f"Indice encontrado en: {stats['path']}")
            print(f"Archivos: {', '.join(stats['files'])}")
            print(f"Tamano total: {stats['total_size_mb']} MB")
        else:
            print("Indice no encontrado. Ejecuta sin --stats para construirlo.")
    else:
        build_reference_index(force_rebuild=force)
