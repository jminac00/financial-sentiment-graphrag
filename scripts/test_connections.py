"""
Script para testear todas las conexiones y servicios del proyecto.

Usage:
    python scripts/test_connections.py
"""

import sys
from pathlib import Path

# Añadir src al path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.config.settings import settings
from src.data_sources.initial_dataset_loader import InitialDatasetLoader
from src.llm.ollama_client import OllamaClient
from src.graph.neo4j_manager import Neo4jManager
from src.utils.logger import setup_logger

logger = setup_logger(__name__)


def test_configuration():
    """Test de configuración"""
    logger.info("\n" + "="*60)
    logger.info("TEST 1: Configuración")
    logger.info("="*60)
    
    try:
        logger.info(f"Entorno: {settings.ENVIRONMENT}")
        logger.info(f"Neo4j URI: {settings.NEO4J_URI}")
        logger.info(f"Ollama Host: {settings.OLLAMA_HOST}")
        logger.info(f"Dataset path: {settings.INITIAL_DATASET_PATH}")
        
        # Validar configuración
        if settings.validate():
            logger.info("✅ Configuración válida")
            return True
        else:
            logger.error("❌ Configuración inválida")
            return False
            
    except Exception as e:
        logger.error(f"❌ Error en configuración: {e}")
        return False


def test_dataset():
    """Test de carga del dataset"""
    logger.info("\n" + "="*60)
    logger.info("TEST 2: Dataset Inicial")
    logger.info("="*60)
    
    try:
        loader = InitialDatasetLoader()
        loader.load()
        
        # Estadísticas
        stats = loader.get_statistics()
        logger.info(f"Total de noticias: {stats['total_news']}")
        logger.info(f"Distribución:")
        for sentiment, count in stats['sentiment_distribution'].items():
            logger.info(f"  {sentiment}: {count}")
        
        # Preview
        loader.preview(n=2)
        
        logger.info("✅ Dataset cargado correctamente")
        return True
        
    except Exception as e:
        logger.error(f"❌ Error cargando dataset: {e}")
        return False


def test_ollama():
    """Test de conexión con Ollama"""
    logger.info("\n" + "="*60)
    logger.info("TEST 3: Ollama (LLM)")
    logger.info("="*60)
    
    try:
        client = OllamaClient()
        
        # Verificar conexión
        if not client.check_connection():
            logger.error("❌ Ollama no está disponible")
            logger.info("💡 Inicia Ollama con: docker-compose up -d ollama")
            return False
        
        # Listar modelos
        models = client.list_models()
        logger.info(f"Modelos disponibles ({len(models)}):")
        for model in models[:5]:  # Mostrar primeros 5
            logger.info(f"  - {model}")
        
        # Test simple de extracción
        logger.info("\nTest de extracción de entidades...")
        test_text = "Apple Inc. reported strong Q4 earnings, beating expectations."
        entities = client.extract_entities(test_text)
        
        logger.info(f"Empresas extraídas: {len(entities.get('companies', []))}")
        logger.info(f"Eventos extraídos: {len(entities.get('events', []))}")
        
        logger.info("✅ Ollama funcionando correctamente")
        return True
        
    except Exception as e:
        logger.error(f"❌ Error con Ollama: {e}")
        return False


def test_neo4j():
    """Test de conexión con Neo4j"""
    logger.info("\n" + "="*60)
    logger.info("TEST 4: Neo4j (Graph Database)")
    logger.info("="*60)
    
    try:
        neo4j = Neo4jManager()
        
        # Test de escritura
        logger.info("Creando nodo de prueba...")
        test_id = neo4j.create_news(
            text="Test news for connection check",
            sentiment="neutral",
            sentiment_score=0.0,
            source="test"
        )
        logger.info(f"Nodo creado con ID: {test_id}")
        
        # Test de lectura
        logger.info("Leyendo nodo de prueba...")
        node = neo4j.get_news_by_id(test_id)
        if node:
            logger.info(f"Nodo recuperado: {node['text'][:50]}...")
        
        # Estadísticas
        stats = neo4j.get_stats()
        logger.info(f"\nEstadísticas del grafo:")
        logger.info(f"  Total de noticias: {stats.get('total_news', 0)}")
        logger.info(f"  Total de empresas: {stats.get('total_companies', 0)}")
        
        # Limpiar nodo de prueba
        logger.info("\nEliminando nodo de prueba...")
        neo4j.execute_write(
            "MATCH (n:News {id: $test_id}) DELETE n",
            {"test_id": test_id}
        )
        
        neo4j.close()
        logger.info("✅ Neo4j funcionando correctamente")
        return True
        
    except Exception as e:
        logger.error(f"❌ Error con Neo4j: {e}")
        logger.info("💡 Inicia Neo4j con: docker-compose up -d neo4j")
        return False


def run_all_tests():
    """Ejecuta todos los tests"""
    logger.info("\n" + "="*70)
    logger.info("VERIFICACIÓN DE SERVICIOS - FINANCIAL SENTIMENT GRAPHRAG")
    logger.info("="*70)
    
    tests = [
        ("Configuración", test_configuration),
        ("Dataset", test_dataset),
        ("Ollama (LLM)", test_ollama),
        ("Neo4j (Graph DB)", test_neo4j),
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
        logger.info(f"{test_name:20} {status}")
        if not passed:
            all_passed = False
    
    logger.info("="*70)
    
    if all_passed:
        logger.info("\n🎉 TODOS LOS TESTS PASARON")
        logger.info("\n💡 Siguiente paso:")
        logger.info("   python scripts/process_initial_dataset.py --limit 100")
        return 0
    else:
        logger.info("\n⚠️  ALGUNOS TESTS FALLARON")
        logger.info("\n💡 Soluciones:")
        logger.info("   1. Verifica que Docker esté corriendo")
        logger.info("   2. Inicia servicios: docker-compose up -d")
        logger.info("   3. Verifica .env con las credenciales correctas")
        logger.info("   4. Ejecuta: python scripts/download_models.py")
        return 1


if __name__ == "__main__":
    exit_code = run_all_tests()
    sys.exit(exit_code)