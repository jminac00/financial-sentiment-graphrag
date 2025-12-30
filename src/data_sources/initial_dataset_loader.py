"""
Cargador del dataset inicial de noticias clasificadas.
"""

import pandas as pd
from pathlib import Path
from typing import List, Tuple, Dict
from src.config.settings import settings
from src.utils.logger import setup_logger

logger = setup_logger(__name__)


class InitialDatasetLoader:
    """Carga y procesa el dataset inicial de noticias"""
    
    def __init__(self, dataset_path: Path = None):
        """
        Args:
            dataset_path: Ruta al archivo CSV (usa settings si no se especifica)
        """
        self.dataset_path = dataset_path or settings.INITIAL_DATASET_PATH
        self.df = None
        
    def load(self) -> pd.DataFrame:
        """
        Carga el dataset desde CSV.
        
        Returns:
            DataFrame con las noticias
        """
        logger.info(f"Cargando dataset desde {self.dataset_path}")
        
        if not self.dataset_path.exists():
            raise FileNotFoundError(f"Dataset no encontrado: {self.dataset_path}")
        
        # Cargar CSV
        self.df = pd.read_csv(self.dataset_path)
        
        # Validar columnas
        required_columns = ['Sentence', 'Sentiment']
        missing_columns = [col for col in required_columns if col not in self.df.columns]
        
        if missing_columns:
            raise ValueError(f"Columnas faltantes en el dataset: {missing_columns}")
        
        logger.info(f"Dataset cargado: {len(self.df)} noticias")
        logger.info(f"Distribución de sentimientos:")
        logger.info(f"\n{self.df['Sentiment'].value_counts()}")
        
        return self.df
    
    def get_batch(self, start: int, batch_size: int) -> pd.DataFrame:
        """
        Obtiene un batch de noticias.
        
        Args:
            start: Índice de inicio
            batch_size: Tamaño del batch
            
        Returns:
            DataFrame con el batch
        """
        if self.df is None:
            self.load()
        
        end = min(start + batch_size, len(self.df))
        batch = self.df.iloc[start:end]
        
        logger.info(f"Batch obtenido: {len(batch)} noticias (índices {start}-{end})")
        return batch
    
    def get_all_batches(self, batch_size: int = 100) -> List[pd.DataFrame]:
        """
        Divide el dataset en batches.
        
        Args:
            batch_size: Tamaño de cada batch
            
        Returns:
            Lista de DataFrames (batches)
        """
        if self.df is None:
            self.load()
        
        batches = []
        total_rows = len(self.df)
        
        for start in range(0, total_rows, batch_size):
            batch = self.get_batch(start, batch_size)
            batches.append(batch)
        
        logger.info(f"Dataset dividido en {len(batches)} batches de ~{batch_size} noticias")
        return batches
    
    def get_sentences_and_sentiments(self) -> Tuple[List[str], List[str]]:
        """
        Obtiene listas separadas de oraciones y sentimientos.
        
        Returns:
            Tupla (sentencias, sentimientos)
        """
        if self.df is None:
            self.load()
        
        sentences = self.df['Sentence'].tolist()
        sentiments = self.df['Sentiment'].tolist()
        
        return sentences, sentiments
    
    def normalize_sentiment(self, sentiment: str) -> str:
        """
        Normaliza el sentimiento a formato estándar.
        
        Args:
            sentiment: Sentimiento original
            
        Returns:
            Sentimiento normalizado: 'positive', 'negative', 'neutral'
        """
        sentiment = sentiment.lower().strip()
        
        # Mapeo de posibles variaciones
        positive_keywords = ['positive', 'bullish', 'pos', 'bull']
        negative_keywords = ['negative', 'bearish', 'neg', 'bear']
        neutral_keywords = ['neutral', 'neut']
        
        if any(keyword in sentiment for keyword in positive_keywords):
            return 'positive'
        elif any(keyword in sentiment for keyword in negative_keywords):
            return 'negative'
        elif any(keyword in sentiment for keyword in neutral_keywords):
            return 'neutral'
        else:
            logger.warning(f"Sentimiento no reconocido: {sentiment}, usando 'neutral'")
            return 'neutral'
    
    def sentiment_to_score(self, sentiment: str) -> float:
        """
        Convierte sentimiento a score numérico.
        
        Args:
            sentiment: 'positive', 'negative', 'neutral'
            
        Returns:
            Score de -1 a 1
        """
        normalized = self.normalize_sentiment(sentiment)
        
        score_map = {
            'positive': 0.8,
            'negative': -0.8,
            'neutral': 0.0
        }
        
        return score_map.get(normalized, 0.0)
    
    def get_statistics(self) -> Dict:
        """
        Obtiene estadísticas del dataset.
        
        Returns:
            Diccionario con estadísticas
        """
        if self.df is None:
            self.load()
        
        sentiment_counts = self.df['Sentiment'].value_counts().to_dict()
        
        # Normalizar sentimientos para las estadísticas
        normalized_counts = {}
        for sentiment, count in sentiment_counts.items():
            normalized = self.normalize_sentiment(sentiment)
            normalized_counts[normalized] = normalized_counts.get(normalized, 0) + count
        
        total = len(self.df)
        
        stats = {
            'total_news': total,
            'sentiment_distribution': normalized_counts,
            'positive_percentage': (normalized_counts.get('positive', 0) / total) * 100,
            'negative_percentage': (normalized_counts.get('negative', 0) / total) * 100,
            'neutral_percentage': (normalized_counts.get('neutral', 0) / total) * 100,
            'avg_sentence_length': self.df['Sentence'].str.len().mean(),
        }
        
        return stats
    
    def preview(self, n: int = 5):
        """
        Muestra una preview del dataset.
        
        Args:
            n: Número de filas a mostrar
        """
        if self.df is None:
            self.load()
        
        logger.info(f"\n📊 Preview del dataset (primeras {n} filas):")
        logger.info(f"\n{self.df.head(n)}")
        
        stats = self.get_statistics()
        logger.info(f"\n📈 Estadísticas:")
        logger.info(f"  Total de noticias: {stats['total_news']}")
        logger.info(f"  Distribución de sentimientos:")
        for sentiment, count in stats['sentiment_distribution'].items():
            percentage = (count / stats['total_news']) * 100
            logger.info(f"    - {sentiment}: {count} ({percentage:.1f}%)")
        logger.info(f"  Longitud promedio: {stats['avg_sentence_length']:.0f} caracteres")


# Función helper para uso rápido
def load_initial_dataset() -> InitialDatasetLoader:
    """
    Carga el dataset inicial.
    
    Returns:
        InitialDatasetLoader con el dataset cargado
    """
    loader = InitialDatasetLoader()
    loader.load()
    return loader