"""
Context Builder para GraphRAG.
Construye contexto histórico desde el grafo de conocimiento.
"""

from typing import Any, List, Dict, Optional
from datetime import datetime, timedelta
from src.graph.neo4j_manager import neo4j_manager
from src.rag.retriever import retriever
from src.utils.logger import setup_logger

logger = setup_logger(__name__)


class ContextBuilder:
    """Construye contexto desde el grafo para análisis GraphRAG"""
    
    def __init__(self):
        """Inicializa el context builder"""
        self.neo4j = neo4j_manager
        self.retriever = retriever
    
    def build_company_context(
        self,
        ticker: str,
        max_news: int = 20,
        include_summary: bool = True,
        include_related: bool = False
    ) -> Dict:
        """
        Construye contexto completo de una empresa.
        
        Args:
            ticker: Ticker de la empresa
            max_news: Número máximo de noticias históricas
            include_summary: Incluir resumen de la empresa
            include_related: Incluir empresas relacionadas
            
        Returns:
            Diccionario con contexto estructurado
        """
        logger.info(f"Construyendo contexto para {ticker}")
        
        context: Dict[str, Any] = {
            "ticker": ticker.upper(),
            "timestamp": datetime.now().isoformat()
        }
        
        # 1. Resumen de la empresa
        if include_summary:
            summary = self.retriever.get_company_summary(ticker)
            if summary:
                context["summary"] = summary
                logger.info(f"Resumen: {summary['total_news']} noticias, "
                           f"sentimiento promedio: {summary['avg_sentiment']}")
            else:
                logger.warning(f"Empresa {ticker} no encontrada en el grafo")
                context["summary"] = None
        
        # 2. Noticias históricas
        historical_news = self.retriever.get_company_news(
            ticker=ticker,
            limit=max_news
        )
        context["historical_news"] = historical_news
        logger.info(f"Recuperadas {len(historical_news)} noticias históricas")
        
        # 3. Distribución de sentimientos
        context["sentiment_breakdown"] = self._calculate_sentiment_breakdown(
            historical_news
        )
        
        # 4. Empresas relacionadas (opcional)
        if include_related:
            related = self.retriever.get_related_companies(ticker, limit=5)
            context["related_companies"] = related
            logger.info(f"Encontradas {len(related)} empresas relacionadas")
        
        # 5. Eventos importantes (si existen)
        events = self.retriever.get_company_events(ticker, limit=10)
        context["events"] = events
        logger.info(f"Encontrados {len(events)} eventos")
        
        return context
    
    def build_comparison_context(
        self,
        tickers: List[str],
        max_news_per_company: int = 10
    ) -> Dict:
        """
        Construye contexto para comparar múltiples empresas.
        
        Args:
            tickers: Lista de tickers a comparar
            max_news_per_company: Noticias por empresa
            
        Returns:
            Contexto comparativo
        """
        logger.info(f"Construyendo contexto comparativo para {tickers}")
        
        context = {
            "comparison_type": "multi_company",
            "companies": [],
            "timestamp": datetime.now().isoformat()
        }
        
        for ticker in tickers:
            company_ctx = self.build_company_context(
                ticker=ticker,
                max_news=max_news_per_company,
                include_summary=True,
                include_related=False
            )
            context["companies"].append(company_ctx)
        
        # Añadir comparación de sentimientos
        context["sentiment_comparison"] = self._compare_sentiments(
            context["companies"]
        )
        
        return context
    
    def build_sector_context(
        self,
        sector: str,
        max_companies: int = 10
    ) -> Dict:
        """
        Construye contexto de un sector completo.
        
        Args:
            sector: Nombre del sector
            max_companies: Número máximo de empresas
            
        Returns:
            Contexto del sector
        """
        logger.info(f"Construyendo contexto del sector {sector}")
        
        # Query para empresas del sector
        query = """
        MATCH (c:Company)
        WHERE toLower(c.sector) CONTAINS toLower($sector)
        OPTIONAL MATCH (n:News)-[:MENTIONS]->(c)
        WITH c, count(n) as news_count, avg(n.sentiment_score) as avg_sentiment
        WHERE news_count > 0
        RETURN c.ticker as ticker,
               c.name as name,
               news_count,
               avg_sentiment
        ORDER BY news_count DESC
        LIMIT $limit
        """
        
        companies = self.neo4j.execute_query(
            query,
            {"sector": sector, "limit": max_companies}
        )
        
        context = {
            "sector": sector,
            "companies": companies,
            "total_companies": len(companies),
            "timestamp": datetime.now().isoformat()
        }
        
        if companies:
            context["sector_avg_sentiment"] = sum(
                c['avg_sentiment'] for c in companies
            ) / len(companies)
        
        return context
    
    def format_context_for_llm(self, context: Dict) -> str:
        """
        Formatea el contexto en texto para el LLM.
        
        Args:
            context: Contexto estructurado
            
        Returns:
            Contexto en formato texto
        """
        lines = []
        
        # Empresa principal
        if "summary" in context and context["summary"]:
            summary = context["summary"]
            lines.append(f"=== {summary['ticker']} - {summary.get('name', 'N/A')} ===")
            lines.append(f"Total de noticias analizadas: {summary['total_news']}")
            lines.append(f"Sentimiento promedio histórico: {summary['avg_sentiment']:.3f}")
            
            dist = summary.get('sentiment_distribution', {})
            lines.append(f"Distribución: {dist.get('positive', 0)} positivas, "
                        f"{dist.get('negative', 0)} negativas, "
                        f"{dist.get('neutral', 0)} neutrales")
            lines.append("")
        
        # Noticias históricas recientes
        if "historical_news" in context and context["historical_news"]:
            lines.append("=== NOTICIAS HISTÓRICAS RECIENTES ===")
            for i, news in enumerate(context["historical_news"][:5], 1):
                sentiment = news.get('sentiment', 'neutral')
                score = news.get('score', 0.0)
                text = news.get('text', '')[:150]
                lines.append(f"{i}. [{sentiment.upper()} {score:+.2f}] {text}...")
            lines.append("")
        
        # Eventos importantes
        if "events" in context and context["events"]:
            lines.append("=== EVENTOS IMPORTANTES ===")
            for i, event in enumerate(context["events"][:3], 1):
                lines.append(f"{i}. {event.get('type', 'general')}: {event.get('description', '')}")
            lines.append("")
        
        # Empresas relacionadas
        if "related_companies" in context and context["related_companies"]:
            lines.append("=== EMPRESAS RELACIONADAS ===")
            for comp in context["related_companies"][:3]:
                lines.append(f"- {comp.get('ticker', 'N/A')} ({comp.get('name', 'N/A')}): "
                           f"{comp.get('co_mentions', 0)} co-menciones")
            lines.append("")
        
        return "\n".join(lines)
    
    def _calculate_sentiment_breakdown(self, news_list: List[Dict]) -> Dict:
        """Calcula distribución de sentimientos"""
        breakdown: Dict[str, Any] = {
            "positive": 0,
            "negative": 0,
            "neutral": 0,
            "total": len(news_list)
        }
        
        for news in news_list:
            sentiment = news.get('sentiment', 'neutral')
            breakdown[sentiment] = breakdown.get(sentiment, 0) + 1
        
        # Calcular porcentajes
        if breakdown["total"] > 0:
            breakdown["positive_pct"] = (breakdown["positive"] / breakdown["total"]) * 100
            breakdown["negative_pct"] = (breakdown["negative"] / breakdown["total"]) * 100
            breakdown["neutral_pct"] = (breakdown["neutral"] / breakdown["total"]) * 100
        
        return breakdown
    
    def _compare_sentiments(self, companies: List[Dict]) -> Dict:
        """Compara sentimientos entre empresas"""
        comparison = {
            "companies": []
        }
        
        for comp in companies:
            if comp.get("summary"):
                comparison["companies"].append({
                    "ticker": comp["ticker"],
                    "name": comp["summary"].get("name", "N/A"),
                    "avg_sentiment": comp["summary"].get("avg_sentiment", 0.0),
                    "total_news": comp["summary"].get("total_news", 0)
                })
        
        # Ordenar por sentimiento
        comparison["companies"].sort(
            key=lambda x: x["avg_sentiment"],
            reverse=True
        )
        
        if comparison["companies"]:
            comparison["most_positive"] = comparison["companies"][0]
            comparison["most_negative"] = comparison["companies"][-1]
        
        return comparison


# Instancia global
context_builder = ContextBuilder()