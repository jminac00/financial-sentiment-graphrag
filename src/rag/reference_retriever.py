"""
Retriever de noticias de referencia para contexto de análisis de sentimiento.

Este módulo usa LlamaIndex para recuperar noticias de referencia (is_reference=true)
semánticamente similares a una noticia nueva. El contexto resultante se pasa al LLM
para mejorar la precisión del análisis de sentimiento.

IMPORTANTE: Busca noticias similares de CUALQUIER empresa, no solo la mencionada.
Esto permite que el LLM aprenda de cómo expertos valoraron situaciones similares
en otras empresas (ej: layoffs en Microsoft ayuda a analizar layoffs en Google).
"""

from typing import Dict, List, Optional, Tuple

from src.config.settings import settings
from src.utils.logger import setup_logger

logger = setup_logger(__name__)


class ReferenceRetriever:
    """
    Recupera noticias de referencia similares usando LlamaIndex.

    Busca en TODAS las empresas para encontrar patrones similares,
    permitiendo aprendizaje cross-company.
    """

    def __init__(
        self,
        top_k: int = 3,
        max_context_chars: int = 2000
    ):
        """
        Inicializa el retriever de referencias.

        Args:
            top_k: Número de noticias de referencia a recuperar
            max_context_chars: Límite de caracteres del contexto formateado
        """
        self.top_k = top_k
        self.max_context_chars = max_context_chars
        self._pipeline = None  # Lazy loading

        logger.info(
            "ReferenceRetriever inicializado: top_k=%d, max_chars=%d",
            top_k, max_context_chars
        )

    @property
    def pipeline(self):
        """Lazy loading del GraphRAGPipeline para evitar import circular."""
        if self._pipeline is None:
            from src.rag.graph_rag_pipeline import get_pipeline
            self._pipeline = get_pipeline()
            logger.debug("GraphRAGPipeline cargado para ReferenceRetriever")
        return self._pipeline

    def get_reference_context(
        self,
        news_text: str
    ) -> Tuple[str, List[Dict]]:
        """
        Obtiene contexto de noticias de referencia similares.

        Usa LlamaIndex para búsqueda semántica en todo el grafo,
        filtrando solo noticias de referencia (is_reference=true).

        Args:
            news_text: Texto de la noticia a analizar

        Returns:
            Tupla (contexto_formateado, lista_referencias)
            - contexto_formateado: String con ejemplos formateados para el LLM
            - lista_referencias: Lista de diccionarios con datos de cada referencia
        """
        logger.info("Obteniendo contexto de referencia para análisis de sentimiento")
        logger.debug("  Texto (preview): %s...", news_text[:80] if news_text else "N/A")

        if not news_text or len(news_text.strip()) < 10:
            logger.warning("Texto demasiado corto para buscar referencias")
            return "", []

        try:
            # Usar LlamaIndex para buscar noticias similares
            similar_news = self.pipeline.retrieve_similar_reference_news(
                news_text=news_text,
                top_k=self.top_k
            )

            if not similar_news:
                logger.info("No se encontraron noticias de referencia similares")
                return "", []

            # Formatear contexto para el LLM
            context = self._format_context(similar_news)
            logger.debug("Contexto obtenido (preview): %s...", context[:500] if context else "N/A")

            # Contar empresas únicas
            all_companies = set()
            for news in similar_news:
                companies = news.get("companies", [])
                if isinstance(companies, list):
                    all_companies.update(companies)
                elif companies:
                    all_companies.add(str(companies))

            logger.info(
                "✓ Contexto de referencia: %d noticias de %d empresas diferentes (%d chars)",
                len(similar_news),
                len(all_companies),
                len(context)
            )

            return context, similar_news

        except Exception as e:
            logger.error("Error obteniendo contexto de referencia: %s", e)
            return "", []

    def _format_context(self, references: List[Dict]) -> str:
        """
        Formatea las referencias como contexto estructurado para el LLM.

        El formato está diseñado para que el LLM aprenda de ejemplos reales
        etiquetados por expertos.

        Args:
            references: Lista de noticias de referencia

        Returns:
            Contexto formateado como string
        """
        if not references:
            return ""

        sections = []
        total_chars = 0

        header = (
            "Expert-labeled examples of similar news.\n"
            "May mention different companies; themes are similar.\n"
            "Use as guidance for your analysis.\n"
        )
        total_chars += len(header)

        for idx, ref in enumerate(references, 1):
            # Extraer datos
            text = ref.get("text", "")[:400]  # Limitar texto
            sentiment = ref.get("sentiment", "neutral")
            similarity = ref.get("similarity_score") or 0.0
            companies = ref.get("companies", [])

            # Formatear empresas
            if isinstance(companies, list) and companies:
                company_str = ", ".join(str(c) for c in companies[:3])  # Max 3
            elif companies:
                company_str = str(companies)
            else:
                company_str = "N/A"

            section = f"""
--- Reference Example {idx} ({company_str}) ---
Text: "{text}"
Expert Sentiment: {sentiment}
Similarity: {similarity:.2f}
"""
            section_len = len(section)

            # Verificar límite de caracteres
            if total_chars + section_len > self.max_context_chars:
                logger.debug(
                    "Límite de contexto alcanzado (%d chars), truncando a %d referencias",
                    self.max_context_chars, idx - 1
                )
                break

            sections.append(section)
            total_chars += section_len

        if not sections:
            return ""

        return header + "\n".join(sections)


# Instancia singleton del retriever
_retriever_instance: Optional[ReferenceRetriever] = None


def get_reference_retriever(
    top_k: Optional[int] = None,
    max_context_chars: Optional[int] = None
) -> ReferenceRetriever:
    """
    Obtiene la instancia singleton del ReferenceRetriever.

    Args:
        top_k: Número de referencias a recuperar (usa settings si None)
        max_context_chars: Límite de caracteres (usa settings si None)

    Returns:
        Instancia de ReferenceRetriever
    """
    global _retriever_instance

    # Usar valores de settings si no se especifican
    actual_top_k = top_k or getattr(settings, 'REFERENCE_CONTEXT_TOP_K', 3)
    actual_max_chars = max_context_chars or getattr(settings, 'REFERENCE_CONTEXT_MAX_CHARS', 2000)

    if _retriever_instance is None:
        logger.info("Creando nueva instancia de ReferenceRetriever")
        _retriever_instance = ReferenceRetriever(
            top_k=actual_top_k,
            max_context_chars=actual_max_chars
        )

    return _retriever_instance
