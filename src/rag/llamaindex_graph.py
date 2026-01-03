"""
Factory para configurar y reutilizar Neo4jGraphStore (LlamaIndex).
"""

from __future__ import annotations

from typing import Optional

from src.config.settings import settings
from src.utils.logger import setup_logger

logger = setup_logger(__name__)

_graph_store: Optional["Neo4jGraphStore"] = None


def _build_graph_store() -> "Neo4jGraphStore":
    """Construye una instancia de Neo4jGraphStore con la configuración actual."""
    try:
        from llama_index.graph_stores.neo4j import Neo4jGraphStore
    except ImportError as exc:
        logger.error(
            "No se pudo importar Neo4jGraphStore. "
            "Instala llama-index-graph-stores-neo4j para habilitarlo."
        )
        raise ImportError(
            "Dependencia faltante: llama-index-graph-stores-neo4j"
        ) from exc

    try:
        graph_store = Neo4jGraphStore(
            url=settings.NEO4J_URI,
            username=settings.NEO4J_USER,
            password=settings.NEO4J_PASSWORD,
            database=settings.NEO4J_DATABASE,
        )
    except Exception as exc:
        logger.error("Error configurando Neo4jGraphStore: %s", exc)
        raise

    logger.info(
        "Neo4jGraphStore configurado (uri=%s, db=%s)",
        settings.NEO4J_URI,
        settings.NEO4J_DATABASE,
    )
    return graph_store


def get_graph_store() -> "Neo4jGraphStore":
    """Obtiene una instancia reutilizable de Neo4jGraphStore."""
    global _graph_store

    if _graph_store is None:
        if not settings.NEO4J_PASSWORD:
            logger.warning("NEO4J_PASSWORD está vacío; la conexión puede fallar")
        _graph_store = _build_graph_store()

    return _graph_store


class GraphStoreProvider:
    """Proveedor reutilizable de Neo4jGraphStore."""

    _instance: Optional["Neo4jGraphStore"] = None

    @classmethod
    def get(cls) -> "Neo4jGraphStore":
        """Devuelve una instancia singleton de Neo4jGraphStore."""
        if cls._instance is None:
            cls._instance = get_graph_store()
        return cls._instance
