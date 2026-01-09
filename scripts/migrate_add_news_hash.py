"""
Script de migración: Añadir índice de hash a noticias existentes.

Este script:
1. Crea el índice para News.hash
2. Añade hash a noticias existentes que no lo tienen
"""

from src.graph.neo4j_manager import Neo4jManager
from src.utils.logger import setup_logger
import hashlib

logger = setup_logger(__name__)


def generate_hash_from_text(text: str, published_date: str) -> str:
    """
    Genera hash para noticias existentes basándose en text y published_date.

    Args:
        text: Texto de la noticia
        published_date: Fecha de publicación

    Returns:
        Hash MD5
    """
    content = f"{text}_{published_date}"
    return hashlib.md5(content.encode()).hexdigest()


def migrate_add_news_hash():
    """Añade hash a noticias existentes que no lo tienen"""
    logger.info("Iniciando migración: Añadir hash a noticias...")

    neo4j = Neo4jManager()

    try:
        # 1. Crear índice si no existe (ya está en CONSTRAINTS)
        logger.info("El índice de hash ya debe estar creado en schema.py")
        neo4j.create_constraints()

        # 2. Obtener noticias sin hash
        query = """
        MATCH (n:News)
        WHERE n.hash IS NULL
        RETURN n.id as id, n.text as text, n.published_date as published_date
        """

        news_without_hash = neo4j.execute_query(query)

        if not news_without_hash:
            logger.info("✓ No hay noticias sin hash. Migración no necesaria.")
            return

        logger.info(f"Encontradas {len(news_without_hash)} noticias sin hash")

        # 3. Añadir hash a cada noticia
        update_query = """
        MATCH (n:News {id: $id})
        SET n.hash = $hash
        RETURN n.id as id
        """

        updated_count = 0
        for idx, news in enumerate(news_without_hash, 1):
            try:
                news_id = news['id']
                text = news['text']
                published_date = str(news['published_date'])

                # Generar hash
                news_hash = generate_hash_from_text(text, published_date)

                # Actualizar noticia
                neo4j.execute_write(update_query, {
                    'id': news_id,
                    'hash': news_hash
                })

                updated_count += 1

                if idx % 100 == 0:
                    logger.info(f"Progreso: {idx}/{len(news_without_hash)} noticias procesadas")

            except Exception as e:
                logger.error(f"Error actualizando noticia {news_id}: {e}")

        logger.info(f"✓ Migración completada: {updated_count} noticias actualizadas")

    except Exception as e:
        logger.error(f"✗ Error en migración: {e}")
        raise

    finally:
        neo4j.close()


if __name__ == "__main__":
    migrate_add_news_hash()
