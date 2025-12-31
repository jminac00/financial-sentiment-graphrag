"""
Script principal para procesar el dataset inicial y construir el grafo de conocimiento.

Usage:
    python scripts/process_initial_dataset.py --batch-size 100 --limit 500
    python scripts/process_initial_dataset.py --reset  # Limpia y reprocesa todo
"""

import sys
import argparse
import time
from pathlib import Path
from tqdm import tqdm
from typing import Optional

# Añadir src al path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.config.settings import settings
from src.data_sources.initial_dataset_loader import InitialDatasetLoader
from src.processors.entity_extractor import EntityExtractor
from src.graph.neo4j_manager import Neo4jManager
from src.utils.logger import setup_logger

logger = setup_logger(__name__)


class DatasetProcessor:
    """Procesador del dataset inicial"""
    
    def __init__(self, batch_size: int = 100):
        """
        Args:
            batch_size: Tamaño de cada batch a procesar
        """
        self.batch_size = batch_size
        self.loader = InitialDatasetLoader()
        self.extractor = EntityExtractor()
        self.neo4j = Neo4jManager()
        
        self.stats = {
            'total_processed': 0,
            'total_errors': 0,
            'companies_created': set(),
            'events_created': 0
        }
    
    def setup(self, reset: bool = False):
        """
        Prepara el entorno.
        
        Args:
            reset: Si True, limpia la base de datos antes de empezar
        """
        logger.info("="*60)
        logger.info("SETUP - Procesamiento de Dataset Inicial")
        logger.info("="*60)
        
        # Validar configuración
        if not settings.validate():
            logger.error("Configuración inválida. Abortando.")
            sys.exit(1)
        
        # Verificar Ollama
        if not self.extractor.ollama.check_connection():
            logger.error("Ollama no está disponible. Inicia los servicios Docker.")
            sys.exit(1)
        
        # Crear constraints en Neo4j
        self.neo4j.create_constraints()
        
        # Resetear si se solicita
        if reset:
            logger.warning("⚠️  MODO RESET ACTIVADO")
            response = input("¿Estás seguro de que quieres eliminar todo el grafo? (si/no): ")
            if response.lower() in ['si', 'yes', 's', 'y']:
                self.neo4j.clear_database()
                logger.info("✓ Base de datos reseteada")
            else:
                logger.info("Reset cancelado")
        
        logger.info("✓ Setup completado\n")
    
    def process_news_item(
        self,
        text: str,
        sentiment: str
    ) -> bool:
        """
        Procesa una noticia individual.
        
        Args:
            text: Texto de la noticia
            sentiment: Sentimiento clasificado
            
        Returns:
            True si se procesó correctamente, False si hubo error
        """
        try:
            # 1. Normalizar sentimiento
            sentiment_normalized = self.loader.normalize_sentiment(sentiment)
            sentiment_score = self.loader.sentiment_to_score(sentiment)
            
            # 2. Crear nodo de noticia en Neo4j
            news_id = self.neo4j.create_news(
                text=text,
                sentiment=sentiment_normalized,
                sentiment_score=sentiment_score,
                source="initial_dataset"
            )
            
            # 3. Extraer entidades con LLM
            entities = self.extractor.extract(text)
            
            # 4. Procesar empresas encontradas
            companies_processed = 0
            for company in entities.get('companies', []):
                company_name = company.get('name', '').strip()
                company_ticker = company.get('ticker', '').strip()
                
                # VALIDACIÓN: Solo procesar si hay ticker Y nombre válidos
                if not company_ticker or not company_name:
                    logger.debug(f"Empresa inválida (sin ticker o nombre): {company}")
                    continue
                
                # VALIDACIÓN: Ticker debe tener al menos 1 carácter
                if len(company_ticker) < 1:
                    logger.debug(f"Ticker muy corto: '{company_ticker}'")
                    continue
                
                # VALIDACIÓN: Evitar tickers genéricos inválidos
                invalid_tickers = ['NONE', 'NULL', 'N/A', 'NA', 'UNKNOWN']
                if company_ticker.upper() in invalid_tickers:
                    logger.debug(f"Ticker inválido: {company_ticker}")
                    continue
                
                # Solo procesar si hay ticker o nombre
                if not company_ticker and not company_name:
                    continue
                
                try:
                    # Crear/actualizar empresa en Neo4j
                    self.neo4j.create_company(
                        ticker=company_ticker,
                        name=company_name
                    )
                    
                    # Vincular noticia con empresa
                    self.neo4j.link_news_to_company(
                        news_id=news_id,
                        company_ticker=company_ticker,
                        context=text[:200]  # Primeros 100 caracteres como contexto
                    )
                    
                    self.stats['companies_created'].add(company_ticker)
                    companies_processed += 1
                except Exception as e:
                    logger.warning(f"Error procesando empresa {company_ticker}: {e}")
                    continue
                
            # Log si no se encontraron empresas
            if companies_processed == 0:
                logger.debug(f"Noticia sin empresas válidas: {text[:100]}...")
                
            # 5. Procesar eventos encontrados
            events_processed = 0
            for event in entities.get('events', []):
                event_type = event.get('type', 'general').strip()
                event_desc = event.get('description', '').strip()
                
                if not event_desc:
                    continue
                
                try:
                    # Crear evento
                    event_id = self.neo4j.create_event(
                        event_type=event_type,
                        description=event_desc
                    )
                    
                    # Vincular noticia con evento
                    self.neo4j.link_news_to_event(
                        news_id=news_id,
                        event_id=event_id
                    )
                    
                    # Vincular evento con empresas afectadas
                    for company in entities.get('companies', []):
                        company_ticker = company.get('ticker', '').strip()
                        if company_ticker and len(company_ticker) > 0:
                            try:
                                self.neo4j.link_event_to_company(
                                    event_id=event_id,
                                    company_ticker=company_ticker,
                                    impact=sentiment_normalized
                                )
                            except Exception as e:
                                logger.debug(f"Error vinculando evento a empresa: {e}")
                    
                    self.stats['events_created'] += 1
                    events_processed += 1
                    
                except Exception as e:
                    logger.warning(f"Error procesando evento: {e}")
                    continue
            
            self.stats['total_processed'] += 1
            return True
            
        except Exception as e:
            logger.error(f"Error procesando noticia: {e}")
            self.stats['total_errors'] += 1
            return False
    
    def process_batch(self, batch_df):
        """
        Procesa un batch de noticias.
        
        Args:
            batch_df: DataFrame con el batch
        """
        logger.info(f"Procesando batch de {len(batch_df)} noticias...")
        
        # Usar tqdm para mostrar progreso
        for idx, row in tqdm(batch_df.iterrows(), total=len(batch_df), desc="Procesando"):
            text = row['Sentence']
            sentiment = row['Sentiment']
            
            self.process_news_item(text, sentiment)
            
            # Pausa pequeña para no saturar Ollama
            time.sleep(0.1)
    
    def process_all(self, limit: Optional[int] = None):
        """
        Procesa todo el dataset.
        
        Args:
            limit: Límite de noticias a procesar (None = todas)
        """
        logger.info("="*60)
        logger.info("INICIANDO PROCESAMIENTO DEL DATASET")
        logger.info("="*60)
        
        # Cargar dataset
        self.loader.load()
        self.loader.preview(n=3)
        
        # Obtener total a procesar
        if self.loader.df is None:
            logger.error("No se pudo cargar el dataset")
            sys.exit(1)
        total_news = len(self.loader.df)
        if limit:
            total_news = min(total_news, limit)
            logger.info(f"⚠️  MODO LIMITADO: Procesando solo {limit} noticias")
        
        logger.info(f"\n📊 Total a procesar: {total_news} noticias")
        logger.info(f"📦 Tamaño de batch: {self.batch_size}")
        logger.info(f"🔄 Batches estimados: {(total_news + self.batch_size - 1) // self.batch_size}\n")
        
        # Procesar por batches
        start_time = time.time()
        
        for start_idx in range(0, total_news, self.batch_size):
            end_idx = min(start_idx + self.batch_size, total_news)
            
            logger.info(f"\n{'='*60}")
            logger.info(f"BATCH {start_idx}-{end_idx} ({end_idx}/{total_news})")
            logger.info(f"{'='*60}")
            
            batch = self.loader.get_batch(start_idx, self.batch_size)
            self.process_batch(batch)
            
            # Mostrar progreso
            elapsed = time.time() - start_time
            processed = self.stats['total_processed']
            rate = processed / elapsed if elapsed > 0 else 0
            
            logger.info(f"\n📈 Progreso:")
            logger.info(f"  Procesadas: {processed}/{total_news} ({(processed/total_news)*100:.1f}%)")
            logger.info(f"  Errores: {self.stats['total_errors']}")
            logger.info(f"  Empresas únicas: {len(self.stats['companies_created'])}")
            logger.info(f"  Eventos creados: {self.stats['events_created']}")
            logger.info(f"  Velocidad: {rate:.2f} noticias/seg")
            logger.info(f"  Tiempo transcurrido: {elapsed/60:.1f} min")
            
            if processed < total_news:
                remaining = (total_news - processed) / rate if rate > 0 else 0
                logger.info(f"  Tiempo estimado restante: {remaining/60:.1f} min")
        
        # Resultados finales
        total_time = time.time() - start_time
        self.print_summary(total_time)
    
    def print_summary(self, total_time: float):
        """
        Imprime resumen final del procesamiento.
        
        Args:
            total_time: Tiempo total en segundos
        """
        logger.info("\n" + "="*60)
        logger.info("RESUMEN FINAL")
        logger.info("="*60)
        
        logger.info(f"✓ Procesamiento completado en {total_time/60:.1f} minutos")
        logger.info(f"\n📊 Estadísticas de procesamiento:")
        logger.info(f"  Noticias procesadas: {self.stats['total_processed']}")
        logger.info(f"  Errores: {self.stats['total_errors']}")
        logger.info(f"  Empresas únicas: {len(self.stats['companies_created'])}")
        logger.info(f"  Eventos creados: {self.stats['events_created']}")
        
        # Estadísticas del grafo
        logger.info(f"\n📈 Estadísticas del grafo Neo4j:")
        self.neo4j.print_stats()
        
        logger.info("="*60 + "\n")


def main():
    """Función principal"""
    parser = argparse.ArgumentParser(
        description="Procesa el dataset inicial y construye el grafo de conocimiento"
    )
    parser.add_argument(
        '--batch-size',
        type=int,
        default=100,
        help='Tamaño de cada batch (default: 100)'
    )
    parser.add_argument(
        '--limit',
        type=int,
        default=None,
        help='Limitar número de noticias a procesar (default: todas)'
    )
    parser.add_argument(
        '--reset',
        action='store_true',
        help='Limpiar base de datos antes de procesar'
    )
    
    args = parser.parse_args()
    
    # Crear procesador
    processor = DatasetProcessor(batch_size=args.batch_size)
    
    # Setup
    processor.setup(reset=args.reset)
    
    # Procesar
    try:
        processor.process_all(limit=args.limit)
        
        logger.info("✅ PROCESO COMPLETADO EXITOSAMENTE")
        
    except KeyboardInterrupt:
        logger.warning("\n⚠️  Proceso interrumpido por el usuario")
        logger.info(f"Procesadas {processor.stats['total_processed']} noticias antes de interrumpir")
        sys.exit(0)
        
    except Exception as e:
        logger.error(f"❌ Error fatal: {e}", exc_info=True)
        sys.exit(1)
    
    finally:
        # Cerrar conexiones
        processor.neo4j.close()


if __name__ == "__main__":
    main()