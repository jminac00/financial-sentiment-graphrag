"""
Script de test para Finnhub Client.

Verifica:
1. Conexión a Finnhub API
2. Obtención de noticias
3. Procesamiento con LLM
4. Guardado en Neo4j
"""

import sys
from pathlib import Path

# Añadir src al path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.data_sources.finnhub_client import finnhub_client
from src.graph.neo4j_manager import neo4j_manager
from src.processors.entity_extractor import EntityExtractor
from src.utils.logger import setup_logger

logger = setup_logger(__name__)


def test_finnhub_connection():
    """Test 1: Conexión a Finnhub API"""
    logger.info("\n" + "="*60)
    logger.info("TEST 1: Conexión a Finnhub API")
    logger.info("="*60)
    
    try:
        if finnhub_client.check_connection():
            logger.info("✅ Finnhub API disponible")
            return True
        else:
            logger.error("❌ Finnhub API no disponible")
            return False
    except Exception as e:
        logger.error(f"❌ Error: {e}")
        return False


def test_get_news():
    """Test 2: Obtener noticias de una empresa"""
    logger.info("\n" + "="*60)
    logger.info("TEST 2: Obtener noticias de Finnhub")
    logger.info("="*60)
    
    try:
        ticker = "AAPL"
        news = finnhub_client.get_company_news(ticker=ticker, days_back=7)
        
        if news:
            logger.info(f"✅ Obtenidas {len(news)} noticias de {ticker}")
            
            # Mostrar primera noticia
            if len(news) > 0:
                first = news[0]
                logger.info("\nPrimera noticia:")
                logger.info(f"  Headline: {first.get('headline', 'N/A')[:80]}...")
                logger.info(f"  Source: {first.get('source', 'N/A')}")
                logger.info(f"  Datetime: {first.get('datetime', 'N/A')}")
            
            return True
        else:
            logger.warning("⚠️ No se encontraron noticias")
            return False
            
    except Exception as e:
        logger.error(f"❌ Error: {e}")
        return False


def test_process_news():
    """Test 3: Procesar noticias con LLM"""
    logger.info("\n" + "="*60)
    logger.info("TEST 3: Procesar noticias con LLM")
    logger.info("="*60)
    
    try:
        ticker = "AAPL"
        extractor = EntityExtractor()
        
        # Obtener solo 2 noticias para test rápido
        news = finnhub_client.get_company_news(ticker=ticker, days_back=7)
        
        if not news:
            logger.warning("⚠️ No hay noticias para procesar")
            return False
        
        # Procesar solo las primeras 2
        test_news = news[:2]
        
        logger.info(f"Procesando {len(test_news)} noticias de prueba...")
        
        stats = finnhub_client.process_and_save_news(
            news_list=test_news,
            ticker=ticker,
            neo4j=neo4j_manager,
            extractor=extractor
        )
        
        logger.info("\n✅ Noticias procesadas exitosamente")
        logger.info(f"  Total procesadas: {stats['total_processed']}")
        logger.info(f"  Empresas extraídas: {len(stats['companies_extracted'])}")
        logger.info(f"  Eventos extraídos: {stats['events_extracted']}")
        logger.info(f"  Confidence promedio: {stats['avg_confidence']:.3f}")
        
        return True
        
    except Exception as e:
        logger.error(f"❌ Error: {e}", exc_info=True)
        return False


def test_verify_neo4j():
    """Test 4: Verificar datos en Neo4j"""
    logger.info("\n" + "="*60)
    logger.info("TEST 4: Verificar datos en Neo4j")
    logger.info("="*60)
    
    try:
        ticker = "AAPL"
        
        # Verificar noticias actuales
        current_news = neo4j_manager.get_current_news_by_company(
            ticker=ticker,
            days_back=7,
            limit=10
        )
        
        logger.info(f"✅ Noticias actuales de {ticker}: {len(current_news)}")
        
        if current_news:
            first = current_news[0]
            # Normalize to a dict-like object and guard against None
            if first is None:
                news_node = {}
            elif isinstance(first, dict):
                news_node = first.get('n', first) if 'n' in first else first
            else:
                # try attribute access, then mapping access, fallback to the object itself
                news_node = getattr(first, 'n', None) or (first.get('n') if hasattr(first, 'get') else None) or first

            # safe accessor
            def _prop(obj, key, default=None):
                if obj is None:
                    return default
                if isinstance(obj, dict):
                    return obj.get(key, default)
                if hasattr(obj, 'get'):
                    try:
                        return obj.get(key, default)
                    except Exception:
                        pass
                return getattr(obj, key, default)

            logger.info("\nPrimera noticia actual:")
            sentiment = _prop(news_node, 'sentiment', 'N/A')
            score = _prop(news_node, 'sentiment_score', 0) or 0
            confidence = _prop(news_node, 'confidence_score', 0) or 0
            is_ref = _prop(news_node, 'is_reference', False)
            source = _prop(news_node, 'source', 'N/A')

            try:
                score_f = float(score)
            except Exception:
                score_f = 0.0
            try:
                conf_f = float(confidence)
            except Exception:
                conf_f = 0.0

            logger.info(f"  Sentimiento: {sentiment}")
            logger.info(f"  Score: {score_f:.3f}")
            logger.info(f"  Confidence: {conf_f:.3f}")
            logger.info(f"  Es referencia: {is_ref}")
            logger.info(f"  Fuente: {source}")
        
        # Verificar noticias de referencia
        ref_news = neo4j_manager.get_reference_news_by_company(
            ticker=ticker,
            limit=10
        )
        
        logger.info(f"\n✅ Noticias de referencia de {ticker}: {len(ref_news)}")
        
        return True
        
    except Exception as e:
        logger.error(f"❌ Error: {e}", exc_info=True)
        return False


def run_all_tests():
    """Ejecuta todos los tests"""
    logger.info("\n" + "="*70)
    logger.info("TESTS DE INTEGRACIÓN - FINNHUB CLIENT")
    logger.info("="*70)
    
    tests = [
        ("Conexión Finnhub API", test_finnhub_connection),
        ("Obtener noticias", test_get_news),
        ("Procesar con LLM", test_process_news),
        ("Verificar Neo4j", test_verify_neo4j),
    ]
    
    results = {}
    
    for test_name, test_func in tests:
        try:
            results[test_name] = test_func()
        except Exception as e:
            logger.error(f"Error ejecutando test {test_name}: {e}")
            results[test_name] = False
    
    # Resumen
    logger.info("\n" + "="*70)
    logger.info("RESUMEN DE TESTS")
    logger.info("="*70)
    
    all_passed = True
    for test_name, passed in results.items():
        status = "✅ PASS" if passed else "❌ FAIL"
        logger.info(f"{test_name:25} {status}")
        if not passed:
            all_passed = False
    
    logger.info("="*70)
    
    if all_passed:
        logger.info("\n🎉 TODOS LOS TESTS PASARON")
        logger.info("\n💡 Siguiente paso:")
        logger.info("   python main.py analyze --ticker AAPL")
        return 0
    else:
        logger.info("\n⚠️  ALGUNOS TESTS FALLARON")
        logger.info("\n💡 Soluciones:")
        logger.info("   1. Verifica FINNHUB_API_KEY en .env")
        logger.info("   2. Verifica que Neo4j esté corriendo")
        logger.info("   3. Verifica que Ollama esté corriendo")
        return 1


if __name__ == "__main__":
    exit_code = run_all_tests()
    sys.exit(exit_code)