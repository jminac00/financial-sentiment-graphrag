"""
Fichero para hacer pruebas independientes al proyecto durante el desarrollo.
"""

import finnhub
from config.settings import settings

# Setup client
finnhub_client = finnhub.Client(api_key=settings.FINNHUB_API_KEY)

result1 = finnhub_client.symbol_lookup("Amazon")
result2 = finnhub_client.company_profile2(symbol="AMZN")

print(result1)
print("="*60)
print(result2)
