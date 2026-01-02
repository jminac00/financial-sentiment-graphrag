"""
Query Engine para GraphRAG.
Motor de consultas que combina LLM con contexto del grafo.
"""

from typing import Dict, Optional, List
from src.rag.context_builder import context_builder
from src.llm.ollama_client import ollama_client
from src.utils.logger import setup_logger

logger = setup_logger(__name__)


class QueryEngine:
    """Motor de consultas GraphRAG"""
    
    def __init__(self):
        """Inicializa el query engine"""
        self.context_builder = context_builder
        self.ollama = ollama_client
    
    def analyze_company(
        self,
        ticker: str,
        question: Optional[str] = None
    ) -> Dict:
        """
        Analiza una empresa con contexto histórico.
        
        Args:
            ticker: Ticker de la empresa
            question: Pregunta específica (opcional)
            
        Returns:
            Análisis completo
        """
        logger.info(f"Analizando {ticker}")
        
        # 1. Construir contexto desde el grafo
        context = self.context_builder.build_company_context(
            ticker=ticker,
            max_news=20,
            include_summary=True,
            include_related=True
        )
        
        # 2. Si no hay contexto, retornar vacío
        if not context.get("summary"):
            return {
                "ticker": ticker.upper(),
                "error": f"Empresa {ticker} no encontrada en el grafo",
                "analysis": None
            }
        
        # 3. Formatear contexto para LLM
        context_text = self.context_builder.format_context_for_llm(context)
        
        # 4. Llamar al LLM
        try:
            from src.llm.prompts import GRAPHRAG_HISTORICAL_ANALYSIS_PROMPT
            
            full_prompt = GRAPHRAG_HISTORICAL_ANALYSIS_PROMPT.format(
                ticker=ticker.upper(),
                context=context_text,
                question=question or "Proporciona un análisis general del sentimiento"
            )
            
            response = self.ollama._make_request(
                model=self.ollama.host.replace("http://localhost:11434", "llama3.2:3b"),  # Usar modelo configurado
                prompt=full_prompt,
                temperature=0.7,
                max_tokens=1000
            )
            
            # 5. Estructurar respuesta
            result = {
                "ticker": ticker.upper(),
                "company_name": context["summary"].get("name", "N/A"),
                "context_stats": {
                    "total_news": context["summary"]["total_news"],
                    "avg_sentiment": context["summary"]["avg_sentiment"],
                    "distribution": context["summary"]["sentiment_distribution"]
                },
                "analysis": response.strip(),
                "related_companies": context.get("related_companies", [])[:3],
                "recent_events": context.get("events", [])[:3]
            }
            
            return result
            
        except Exception as e:
            logger.error(f"Error en análisis LLM: {e}")
            return {
                "ticker": ticker.upper(),
                "error": f"Error generando análisis: {str(e)}",
                "context_stats": context.get("summary", {})
            }
    
    def compare_companies(
        self,
        tickers: List[str]
    ) -> Dict:
        """
        Compara múltiples empresas.
        
        Args:
            tickers: Lista de tickers
            
        Returns:
            Comparación
        """
        logger.info(f"Comparando empresas: {tickers}")
        
        # 1. Construir contexto comparativo
        context = self.context_builder.build_comparison_context(
            tickers=tickers,
            max_news_per_company=10
        )
        
        # 2. Generar comparación simple (sin LLM por ahora)
        comparison = context.get("sentiment_comparison", {})
        
        result = {
            "companies": comparison.get("companies", []),
            "analysis": self._format_comparison(comparison)
        }
        
        return result
    
    def get_top_companies(
        self,
        sentiment_type: str = "positive",
        limit: int = 10,
        min_mentions: int = 3
    ) -> Dict:
        """
        Obtiene top empresas por sentimiento.
        
        Args:
            sentiment_type: 'positive' o 'negative'
            limit: Número de empresas
            min_mentions: Mínimo de menciones
            
        Returns:
            Top empresas
        """
        from src.rag.retriever import retriever
        
        companies = retriever.get_top_companies(
            sentiment=sentiment_type,
            limit=limit,
            min_mentions=min_mentions
        )
        
        return {
            "sentiment_type": sentiment_type,
            "companies": companies,
            "total": len(companies)
        }
    
    
    def _format_comparison(self, comparison: Dict) -> str:
        """Formatea comparación en texto"""
        companies = comparison.get("companies", [])
        
        if not companies:
            return "No hay datos suficientes para comparar"
        
        lines = ["=== COMPARACIÓN DE SENTIMIENTOS ===\n"]
        
        for i, comp in enumerate(companies, 1):
            sentiment_emoji = "🟢" if comp["avg_sentiment"] > 0.3 else "🔴" if comp["avg_sentiment"] < -0.3 else "🟡"
            lines.append(
                f"{i}. {sentiment_emoji} {comp['ticker']} ({comp['name']}): "
                f"{comp['avg_sentiment']:+.3f} ({comp['total_news']} noticias)"
            )
        
        if "most_positive" in comparison:
            lines.append(f"\n✅ Más positiva: {comparison['most_positive']['ticker']}")
        if "most_negative" in comparison:
            lines.append(f"❌ Más negativa: {comparison['most_negative']['ticker']}")
        
        return "\n".join(lines)


# Instancia global
query_engine = QueryEngine()