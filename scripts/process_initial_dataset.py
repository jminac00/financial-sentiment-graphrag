"""
Script para resetear Neo4j y procesar el dataset inicial completo.

Este script:
1. Hace backup opcional de la base de datos actual
2. Limpia Neo4j completamente
3. Recrea constraints con nuevo schema
4. Procesa las 5842 noticias del dataset con:
   - sentiment_score
   - confidence_score (1.0 para este dataset profesional)
   - published_date (genérica: 2023-01-01)
   - is_reference (true)
   - Extracción de eventos

Usage:
    python scripts/reprocess_initial_dataset.py --confirm
    python scripts/reprocess_initial_dataset.py --batch-size 50 --limit 1000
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
    """Procesa el dataset inicial con el nuevo schema"""
    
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
            'events_created': 0,
            'avg_confidence': []
        }
    
    def reset_database(self):
        """Limpia Neo4j completamente"""
        logger.warning("="*60)
        logger.warning("⚠️  ATENCIÓN: RESETEO COMPLETO DE NEO4J")
        logger.warning("="*60)
        logger.warning("Esto eliminará TODOS los datos actuales")
        logger.info("Puedes hacer un backup antes si lo deseas")
        
        response = input("\n¿Confirmas el reseteo completo? Escribe 'CONFIRMO' para continuar: ")
        
        if response != "CONFIRMO":
            logger.error("Reseteo cancelado por el usuario")
            sys.exit(0)
        
        logger.info("\nEliminando todos los nodos y relaciones...")
        self.neo4j.clear_database()
        
        logger.info("Creando constraints e índices...")
        self.neo4j.create_constraints()
        
        logger.info("✓ Base de datos reseteada correctamente\n")
    
    def process_news_item(
        self,
        text: str,
        sentiment: str
    ) -> bool:
        """
        Procesa una noticia individual.
        
        Args:
            text: Texto de la noticia
            sentiment: Sentimiento clasificado por profesionales
            
        Returns:
            True si se procesó correctamente, False si hubo error
        """
        try:
            # 1. Normalizar sentimiento del dataset
            sentiment_normalized = self.loader.normalize_sentiment(sentiment)
            sentiment_score = self.loader.sentiment_to_score(sentiment)

            # 2. Asignar confidence_score fijo (1.0) para dataset profesional
            confidence_score = 1.0

            # 3. Crear nodo de noticia en Neo4j
            news_id = self.neo4j.create_news(
                text=text,
                sentiment=sentiment_normalized,
                sentiment_score=sentiment_score,
                confidence_score=confidence_score,
                source="initial_dataset",
                published_date="2023-01-01T00:00:00Z",  # Fecha genérica antigua
                is_reference=True  # Es noticia de referencia profesional
            )
            
            # 4. Extraer entidades con LLM
            entities = self.extractor.extract(text)
            
            # 5. Procesar empresas encontradas
            companies_processed = 0
            for company in entities.get('companies', []):
                company_name = company.get('name', '').strip()
                company_ticker = company.get('ticker', '').strip()
                company_sector = company.get('sector', '').strip()
                
                # Validación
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
                    continue
                
                try:
                    # Crear/actualizar empresa
                    self.neo4j.create_company(
                        ticker=company_ticker,
                        name=company_name,
                        sector=company_sector
                    )
                    
                    # Vincular noticia con empresa
                    self.neo4j.link_news_to_company(
                        news_id=news_id,
                        company_ticker=company_ticker,
                        context=text[:200]
                    )
                    
                    self.stats['companies_created'].add(company_ticker)
                    companies_processed += 1
                except Exception as e:
                    logger.warning(f"Error procesando empresa {company_ticker}: {e}")
                    continue
            
            # 6. Procesar eventos encontrados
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
            
            # Guardar confidence_score para estadísticas
            self.stats['avg_confidence'].append(confidence_score)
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
        logger.info(f"🔄 Batches estimados: {(total_news + self.batch_size - 1) // self.batch_size}")
        logger.info(f"🆕 Nuevo schema con: sentiment_score, confidence_score, published_date, is_reference")
        logger.info("")
        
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
            
            avg_conf = sum(self.stats['avg_confidence']) / len(self.stats['avg_confidence']) if self.stats['avg_confidence'] else 0
            
            logger.info(f"\n📈 Progreso:")
            logger.info(f"  Procesadas: {processed}/{total_news} ({(processed/total_news)*100:.1f}%)")
            logger.info(f"  Errores: {self.stats['total_errors']}")
            logger.info(f"  Empresas únicas: {len(self.stats['companies_created'])}")
            logger.info(f"  Eventos creados: {self.stats['events_created']}")
            logger.info(f"  Confidence promedio: {avg_conf:.3f}")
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
        
        logger.info("="*60)
        logger.info("✅ DATASET INICIAL PROCESADO EXITOSAMENTE")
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
        '--confirm',
        action='store_true',
        help='Confirmar reseteo sin preguntar (usar con cuidado)'
    )
    
    args = parser.parse_args()
    
    # Banner
    logger.info("\n" + "="*70)
    logger.info("PROCESAMIENTO COMPLETO DEL DATASET INICIAL")
    logger.info("="*70)
    logger.info("\nEste script va a:")
    logger.info("  1. ⚠️  ELIMINAR todos los datos actuales de Neo4j")
    logger.info("  2. ✅ Recrear el schema con constraints")
    logger.info("  3. 🔄 Procesar las 5842 noticias con:")
    logger.info("     - sentiment_score (-1 a 1)")
    logger.info("     - confidence_score (1.0) al ser dataset profesional")
    logger.info("     - published_date (2023-01-01) genérica antigua")
    logger.info("     - is_reference (true)")
    logger.info("     - Extracción de eventos")
    logger.info("="*70 + "\n")
    
    if not args.confirm:
        response = input("¿Deseas continuar? (escribe 'SI' para confirmar): ")
        if response.upper() != "SI":
            logger.info("Operación cancelada")
            sys.exit(0)
    
    # Crear procesador
    processor = DatasetProcessor(batch_size=args.batch_size)
    
    # Resetear base de datos
    if args.confirm:
        logger.warning("Modo --confirm activado: reseteando sin confirmación adicional")
        processor.neo4j.clear_database()
        processor.neo4j.create_constraints()
    else:
        processor.reset_database()
    
    # Procesar
    try:
        processor.process_all(limit=args.limit)
        
        logger.info("\n✅ REPROCESAMIENTO COMPLETADO EXITOSAMENTE")
        logger.info("\n💡 Próximos pasos:")
        logger.info("  1. Verifica las estadísticas del grafo")
        logger.info("  2. Prueba la integración con Finnhub")
        logger.info("  3. Ejecuta: python main.py analyze --ticker AAPL")
        
    except KeyboardInterrupt:
        logger.warning("\n⚠️  Proceso interrumpido por el usuario")
        logger.info(f"Procesadas {processor.stats['total_processed']} noticias antes de interrumpir")
        logger.warning("⚠️  La base de datos puede estar en estado incompleto")
        sys.exit(0)
        
    except Exception as e:
        logger.error(f"❌ Error fatal: {e}", exc_info=True)
        sys.exit(1)
    
    finally:
        # Cerrar conexiones
        processor.neo4j.close()


if __name__ == "__main__":
    main()