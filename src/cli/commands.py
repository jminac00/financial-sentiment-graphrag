"""
Comandos CLI para el sistema.
"""

from typing import List
import click
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich import box

from src.rag.query_engine import query_engine
from src.utils.logger import setup_logger

console = Console()
logger = setup_logger(__name__)


def analyze_command(ticker: str, days: int = 4):
    """
    Comando: Analiza una empresa.
    
    Args:
        ticker: Símbolo de la empresa
        days: Días de histórico (no usado aún)
    """
    ticker = ticker.upper()
    
    console.print(Panel(
        f"[bold cyan]Analizando {ticker}...[/bold cyan]",
        title="🔍 Análisis de Sentimiento"
    ))
    
    try:
        # Ejecutar análisis
        with console.status(f"[bold green]Recuperando datos de {ticker}..."):
            result = query_engine.analyze_company(ticker, days_back=days)
        
        # Verificar errores
        if "error" in result:
            console.print(f"[red]❌ {result['error']}[/red]")
            return
        
        # Mostrar estadísticas
        stats = result.get("stats", {})
        global_sentiment = result.get("global_sentiment", {})

        stats_table = Table(title=f"{result.get('ticker', 'N/A')} - {result.get('company_name', 'N/A')}", box=box.ROUNDED)
        stats_table.add_column("Métrica", style="cyan")
        stats_table.add_column("Valor", style="green")

        stats_table.add_row("Total Noticias", str(stats.get("total_news_analyzed", 0)))

        # Sentimiento global
        sentiment_label = global_sentiment.get("sentiment", "neutral")
        sentiment_score = global_sentiment.get("sentiment_score", 0.0)
        confidence_score = global_sentiment.get("confidence_score", 0.0)

        sentiment_color = "green" if sentiment_score > 0.3 else "red" if sentiment_score < -0.3 else "yellow"
        stats_table.add_row(
            "Sentimiento",
            f"[{sentiment_color}]{sentiment_label.upper()}[/{sentiment_color}]"
        )
        stats_table.add_row(
            "Score Sentimiento",
            f"[{sentiment_color}]{sentiment_score:+.3f}[/{sentiment_color}]"
        )
        stats_table.add_row(
            "Confianza",
            f"{confidence_score:.1%}"
        )

        dist = stats.get("distribution", {})
        stats_table.add_row(
            "Distribución",
            f"✅ {dist.get('positive', 0)} | ⚠️ {dist.get('neutral', 0)} | ❌ {dist.get('negative', 0)}"
        )

        console.print(stats_table)

        # Mostrar noticias más relevantes
        top_news = result.get("top_relevant_news", [])
        if top_news:
            console.print("\n[bold]📰 Noticias Más Relevantes:[/bold]")
            for i, news in enumerate(top_news, 1):
                news_sentiment = news.get("sentiment", "neutral")
                news_color = "green" if news_sentiment == "positive" else "red" if news_sentiment == "negative" else "yellow"
                console.print(f"  {i}. [{news_color}]{news.get('headline', 'N/A')[:100]}...[/{news_color}]")
                console.print(f"     Score: {news.get('sentiment_score', 0.0):+.3f} | Confianza: {news.get('confidence_score', 0.0):.1%}")

        # Mostrar explicación LLM
        console.print(Panel(
            result.get("explanation", "No disponible"),
            title="📊 Análisis",
            border_style="blue"
        ))
        
        # Mostrar empresas relacionadas
        if result.get("related_companies"):
            console.print("\n[bold]🔗 Empresas Relacionadas:[/bold]")
            for comp in result["related_companies"]:
                console.print(f"  • {comp.get('ticker', 'N/A')} - {comp.get('co_mentions', 0)} co-menciones")
        
        # Mostrar eventos
        if result.get("recent_events"):
            console.print("\n[bold]📅 Eventos Recientes:[/bold]")
            for event in result["recent_events"]:
                console.print(f"  • {event.get('type', 'N/A')}: {event.get('description', '')[:100]}...")
        
    except Exception as e:
        logger.error(f"Error en comando analyze: {e}", exc_info=True)
        console.print(f"[red]❌ Error: {str(e)}[/red]")


def compare_command(tickers: List[str]):
    """
    Comando: Compara múltiples empresas.
    
    Args:
        tickers: Lista de símbolos
    """
    tickers = [t.upper() for t in tickers]
    
    console.print(Panel(
        f"[bold magenta]Comparando {', '.join(tickers)}...[/bold magenta]",
        title="⚖️ Comparación"
    ))
    
    try:
        with console.status("[bold green]Analizando empresas..."):
            result = query_engine.compare_companies(tickers)
        
        # Crear tabla comparativa
        table = Table(title="Comparación de Sentimientos", box=box.DOUBLE)
        table.add_column("#", style="cyan", width=3)
        table.add_column("Ticker", style="bold")
        table.add_column("Empresa", style="white")
        table.add_column("Sentimiento", style="yellow", justify="right")
        table.add_column("Noticias", style="blue", justify="right")
        
        for i, comp in enumerate(result.get("companies", []), 1):
            sentiment = comp.get("avg_sentiment", 0.0)
            sentiment_str = f"{sentiment:+.3f}"
            
            if sentiment > 0.3:
                sentiment_style = "[green]" + sentiment_str + "[/green]"
            elif sentiment < -0.3:
                sentiment_style = "[red]" + sentiment_str + "[/red]"
            else:
                sentiment_style = sentiment_str
            
            table.add_row(
                str(i),
                comp.get("ticker", "N/A"),
                comp.get("name", "N/A")[:30],
                sentiment_style,
                str(comp.get("total_news", 0))
            )
        
        console.print(table)
        console.print(f"\n{result.get('analysis', '')}")
        
    except Exception as e:
        logger.error(f"Error en comando compare: {e}", exc_info=True)
        console.print(f"[red]❌ Error: {str(e)}[/red]")


def report_command(top_n: int = 10):
    """
    Comando: Genera reporte de top empresas.
    
    Args:
        top_n: Número de empresas a mostrar
    """
    console.print(Panel(
        "[bold green]Generando Reporte Top Empresas...[/bold green]",
        title="📊 Reporte"
    ))
    
    try:
        # Top positivas
        console.print("\n[bold green]✅ TOP EMPRESAS POSITIVAS[/bold green]")
        with console.status("Consultando..."):
            positive = query_engine.get_top_companies(
                sentiment_type="positive",
                limit=top_n,
                min_mentions=3
            )
        
        pos_table = Table(box=box.SIMPLE)
        pos_table.add_column("#", style="cyan", width=3)
        pos_table.add_column("Ticker", style="bold")
        pos_table.add_column("Sentimiento", style="green", justify="right")
        pos_table.add_column("Noticias", style="blue", justify="right")
        
        for i, comp in enumerate(positive.get("companies", []), 1):
            pos_table.add_row(
                str(i),
                comp.get("ticker", "N/A"),
                f"{comp.get('avg_score', 0.0):.3f}",
                str(comp.get("mentions", 0))
            )
        
        console.print(pos_table)
        
        # Top negativas
        console.print("\n[bold red]❌ TOP EMPRESAS NEGATIVAS[/bold red]")
        with console.status("Consultando..."):
            negative = query_engine.get_top_companies(
                sentiment_type="negative",
                limit=top_n,
                min_mentions=3
            )
        
        neg_table = Table(box=box.SIMPLE)
        neg_table.add_column("#", style="cyan", width=3)
        neg_table.add_column("Ticker", style="bold")
        neg_table.add_column("Sentimiento", style="red", justify="right")
        neg_table.add_column("Noticias", style="blue", justify="right")
        
        for i, comp in enumerate(negative.get("companies", []), 1):
            neg_table.add_row(
                str(i),
                comp.get("ticker", "N/A"),
                f"{comp.get('avg_score', 0.0):.3f}",
                str(comp.get("mentions", 0))
            )
        
        console.print(neg_table)
        
    except Exception as e:
        logger.error(f"Error en comando report: {e}", exc_info=True)
        console.print(f"[red]❌ Error: {str(e)}[/red]")