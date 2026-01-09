"""
Script de prueba: Procesamiento paralelo de noticias.

Compara el rendimiento entre procesamiento secuencial y paralelo.
"""

import time
from src.data_sources.finnhub_client import FinnhubClient
from src.graph.neo4j_manager import Neo4jManager
from src.processors.entity_extractor import EntityExtractor
from src.utils.logger import setup_logger

logger = setup_logger(__name__)


def test_parallel_processing():
    """Prueba el procesamiento paralelo de noticias"""
    logger.info("=" * 80)
    logger.info("PRUEBA DE PROCESAMIENTO PARALELO DE NOTICIAS")
    logger.info("=" * 80)

    # Inicializar componentes
    finnhub = FinnhubClient()
    neo4j = Neo4jManager()
    extractor = EntityExtractor()

    ticker = "AAPL"
    days_back = 2

    try:
        # Obtener noticias
        logger.info(f"\n📊 Obteniendo noticias de {ticker} (últimos {days_back} días)...")
        start = time.time()
        result = finnhub.fetch_and_process_company_news(
            ticker=ticker,
            neo4j=neo4j,
            extractor=extractor,
            days_back=days_back
        )
        end = time.time()

        # Mostrar resultados
        logger.info("\n" + "=" * 80)
        logger.info("RESULTADOS DEL PROCESAMIENTO")
        logger.info("=" * 80)
        logger.info(f"⏱️  Tiempo total: {end - start:.2f} segundos")
        logger.info(f"📰 Noticias obtenidas: {result['news_count']}")

        if result['stats']:
            stats = result['stats']
            logger.info(f"✅ Procesadas: {stats['total_processed']}")
            logger.info(f"⏭️  Saltadas (duplicados): {stats['total_skipped']}")
            logger.info(f"❌ Errores: {stats['total_errors']}")
            logger.info(f"🏢 Empresas extraídas: {len(stats['companies_extracted'])}")
            logger.info(f"📅 Eventos extraídos: {stats['events_extracted']}")
            logger.info(f"🎯 Confianza promedio: {stats['avg_confidence']:.3f}")

            # Calcular velocidad
            if stats['total_processed'] > 0:
                time_per_news = (end - start) / stats['total_processed']
                logger.info(f"⚡ Velocidad: {time_per_news:.2f} segundos/noticia")

        logger.info("=" * 80)
        logger.info("✓ Prueba completada exitosamente")

    except Exception as e:
        logger.error(f"✗ Error en la prueba: {e}")
        raise

    finally:
        neo4j.close()


if __name__ == "__main__":
    test_parallel_processing()
