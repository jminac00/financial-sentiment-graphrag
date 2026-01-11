"""
Financial Sentiment GraphRAG - Punto de entrada principal
"""

import sys
import time
from pathlib import Path

# Añadir src al path
sys.path.insert(0, str(Path(__file__).parent / "src"))

import click
from rich.console import Console
from rich.panel import Panel

from src.cli.commands import analyze_command, compare_command, report_command
from src.rag.graph_rag_pipeline import query_graph_rag

console = Console()

@click.group()
@click.version_option(version="0.1.0")
def cli():
    """
    Financial Sentiment GraphRAG
    
    Sistema de análisis de sentimiento financiero basado en GraphRAG.
    Comandos principales: analyze, report, compare, graph-query
    """
    pass

@cli.command()
@click.option('--ticker', '-t', required=True, help='Símbolo de la empresa (ej: AAPL)')
@click.option('--days', '-d', default=4, help='Días de histórico a analizar')
def analyze(ticker: str, days: int):
    """Analiza el sentimiento de una empresa específica."""
    console.print(Panel(
        f"[bold cyan]Análisis de Sentimiento[/bold cyan]\n\n"
        f"Empresa: {ticker}\n"
        f"Período: {days} días",
        title="🔍 Análisis"
    ))
    analyze_command(ticker, days)

@cli.command()
def daily_report():
    """Genera el informe diario del S&P500."""
    console.print(Panel(
        "[bold green]Generando informe diario del S&P500...[/bold green]",
        title="📊 Informe Diario"
    ))
    console.print("[yellow]⚠ Funcionalidad en desarrollo...[/yellow]")

#TODO: Revisar el flujo de trabajo de estos comandos report y compare
@cli.command()
@click.option('--top', '-n', default=10, help='Número de empresas en el top')
def report(top: int):
    """Genera reporte de top empresas por sentimiento."""
    report_command(top)

@cli.command()
@click.argument('tickers', nargs=-1, required=True)
def compare(tickers):
    """Compara el sentimiento de múltiples empresas.
    
    Ejemplo: python main.py compare AAPL MSFT GOOGL
    """
    if len(tickers) < 2:
        console.print("[red]Debes proporcionar al menos 2 empresas para comparar[/red]")
        return
    compare_command(list(tickers))

# TODO: Revisar y optimizar el workflow de este comando graph-query
@cli.command(name="graph-query")
@click.argument("prompt")
@click.option('--top-k', '-k', default=6, show_default=True,
              help='Número de nodos del grafo a recuperar')
def graph_query(prompt: str, top_k: int):
    """Consulta el GraphRAG con un prompt en lenguaje natural.

    Ejemplo: python main.py graph-query "¿Cuál es el sentimiento sobre Apple en la última semana?"
    """
    start_time = time.time()

    console.print(Panel(
        f"[bold cyan]Consulta GraphRAG[/bold cyan]\n\n"
        f"Pregunta: {prompt}",
        title="❓ Graph Query"
    ))
    result = query_graph_rag(prompt, top_k=top_k)
    answer = result.get("answer", "No se obtuvo respuesta.").strip()
    nodes_retrieved = result.get("nodes_retrieved", 0)
    console.print(Panel(
        f"[bold green]Respuesta[/bold green]\n\n{answer}",
        title="💡 Respuesta"
    ))
    console.print(f"[dim]Nodos recuperados: {nodes_retrieved}[/dim]")

    elapsed_time = time.time() - start_time
    console.print(f"[dim]⏱ Tiempo de ejecucion: {elapsed_time:.2f} segundos[/dim]")

@cli.command()
def interactive():
    """Inicia el modo interactivo (chat)."""
    console.print(Panel(
        "[bold magenta]Modo Interactivo[/bold magenta]\n\n"
        "Realiza consultas en lenguaje natural sobre sentimiento financiero.",
        title="💬 Chat Interactivo"
    ))
    console.print("[yellow]⚠ Funcionalidad en desarrollo...[/yellow]")

@cli.command()
@click.option('--action', type=click.Choice(['start', 'stop', 'status']), 
              default='start', help='Acción del scheduler')
def scheduler(action: str):
    """Gestiona el scheduler de tareas automáticas."""
    console.print(Panel(
        f"[bold blue]Scheduler: {action}[/bold blue]",
        title="⏰ Scheduler"
    ))
    console.print("[yellow]⚠ Funcionalidad en desarrollo...[/yellow]")

@cli.command()
def setup():
    """Ejecuta la configuración inicial del sistema."""
    console.print(Panel(
        "[bold yellow]Configuración Inicial[/bold yellow]",
        title="⚙️ Setup"
    ))
    
    import subprocess
    try:
        subprocess.run([sys.executable, "scripts/setup_initial.py"], check=True)
    except subprocess.CalledProcessError:
        console.print("[red]Error en la configuración inicial[/red]")
        sys.exit(1)

@cli.command()
@click.option('--service', type=click.Choice(['neo4j', 'ollama', 'all']), 
              default='all', help='Servicio a verificar')
def health(service: str):
    """Verifica el estado de los servicios."""
    console.print(Panel(
        f"[bold cyan]Verificando servicios: {service}[/bold cyan]",
        title="🏥 Health Check"
    ))
    console.print("[yellow]⚠ Funcionalidad en desarrollo...[/yellow]")

@cli.command()
def evaluate():
    """Evalúa el modelo con datasets de prueba."""
    console.print(Panel(
        "[bold purple]Evaluación del Modelo[/bold purple]",
        title="📈 Evaluación"
    ))
    console.print("[yellow]⚠ Funcionalidad en desarrollo...[/yellow]")

def main():
    """Función principal."""
    try:
        cli()
    except KeyboardInterrupt:
        console.print("\n[yellow]Operación cancelada por el usuario[/yellow]")
        sys.exit(0)
    except Exception as e:
        console.print(f"[red]Error: {e}[/red]")
        sys.exit(1)

if __name__ == "__main__":
    main()
