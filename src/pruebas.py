"""
Fichero para hacer pruebas independientes al proyecto durante el desarrollo.
"""

import finnhub
from config.settings import settings

# Setup client
finnhub_client = finnhub.Client(api_key=settings.FINNHUB_API_KEY)

news = finnhub_client.company_news('AAPL', _from="2026-01-01", to="2026-01-07")
print(f"Obtenidas {len(news)} noticias.")
print("Primera noticia:", news[0] if news else "No hay noticias.")
print("Última noticia:", news[-1] if news else "No hay noticias.")