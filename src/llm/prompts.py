"""
Templates de prompts para los modelos LLM.
Basados en el paper de GraphRAG para análisis financiero.
"""

# Prompt para extracción de entidades
ENTITY_EXTRACTION_PROMPT = """You are a financial text analyst. Extract entities from the following financial news text.

Text: "{text}"

Extract and return the following entities in JSON format:
- companies: List of company names and tickers (if mentioned). Extract ONLY companies EXPLICITLY mentioned in the text. Remove $ symbol from tickers (e.g., $AAPL -> AAPL). Tickers must be UPPERCASE letters only
- events: List of financial events (detailed list below). Extract ONLY events that are CLEARLY stated in the text. DO NOT infer or assume events that aren't mentioned.

- Event types: earnings, merger, acquisition, product_launch, layoff, expansion, partnership, lawsuit, bankruptcy, dividend, stock_split, general
- General events should only be used if no specific type fits.

Return ONLY a JSON object with this structure:
{{
    "companies": [
        {{"name": "Apple Inc.", "ticker": "AAPL"}},
        {{"name": "Microsoft", "ticker": "MSFT"}}
    ],
    "events": [
        {{"type": "earnings", "description": "Q4 earnings beat expectations with $2.1B revenue"}},
        {{"type": "product_launch", "description": "New iPhone release"}}
    ]
}}

(This is an example; actual content will vary)

Important:
- Extract only explicitly mentioned information
- If NO companies found, return empty array
- If NO events clearly mentioned, return empty array
- DO NOT add events like "Q4 earnings report" unless specifically mentioned
- DO NOT add events like "No specific X mentioned"
- Return ONLY valid JSON, no additional text, no introduction, no explanation, just the JSON object"""


# Prompt para análisis de sentimiento
SENTIMENT_ANALYSIS_PROMPT = """You are a financial sentiment analyst. Analyze the sentiment of the following text regarding financial markets and companies.

Text: "{text}"

Analyze the sentiment and return a JSON object with:
- sentiment: "positive", "negative", or "neutral"
- score: A number from -1.0 (very negative) to 1.0 (very positive), 0.0 is neutral
- confidence: Your confidence level from 0.0 to 1.0
- reasoning: Brief explanation (1-2 sentences) of why you assigned this sentiment

Consider:
- Positive indicators: growth, increase, profit, success, expansion, strong earnings, beat expectations
- Negative indicators: decline, decrease, loss, failure, layoffs, missed expectations, weak earnings
- Neutral: factual statements without clear positive/negative implications

Return ONLY a JSON object:
{{
    "sentiment": "positive",
    "score": 0.75,
    "confidence": 0.85,
    "reasoning": "Company reported strong earnings that beat analyst expectations, indicating robust financial health."
}}

Return ONLY valid JSON, no additional text"""


# Prompt para detección de eventos
EVENT_DETECTION_PROMPT = """You are a financial event detector. Identify important financial events in the following text.

Text: "{text}"

Detect financial events and return a JSON object with an array of events.

Event types to detect:
- earnings: Earnings reports, quarterly results
- merger: Mergers between companies
- acquisition: One company acquiring another
- product_launch: New product or service launches
- layoff: Employee layoffs or restructuring
- expansion: Business expansion, new markets
- partnership: Strategic partnerships
- lawsuit: Legal issues, lawsuits
- bankruptcy: Bankruptcy filings
- dividend: Dividend announcements
- stock_split: Stock splits
- leadership_change: CEO or executive changes

Guidelines:
- Ground each event in the text; do not invent events.
- The description should paraphrase the specific event mentioned in the text.
- If the text implies an event without a direct quote, write a brief inferred description but keep it faithful.
- If no events are detected, return an empty array.

Return ONLY a JSON object:
{{
    "events": [
        {{
            "type": "one of the event types listed above",
            "description": "Brief, text-grounded description",
            "impact": "positive|negative|neutral",
            "companies_affected": ["ticker of the affected company"],
            "confidence": float between 0.0 and 1.0
        }}
    ]
}}

Return ONLY valid JSON, no additional text. If no events detected, return {{"events": []}}"""


# Prompt para análisis de sentimiento con contexto (GraphRAG)
SENTIMENT_WITH_CONTEXT_PROMPT = """You are a financial sentiment analyst with access to historical context.

Current News: "{text}"

Historical Context:
{context}

Analyze the sentiment of the CURRENT NEWS, considering the historical context.

Compare the current sentiment with historical patterns:
- Is this consistent with past news about this company?
- Is there a trend change?
- Are there similar past events and their outcomes?

Return a JSON object:
{{
    "sentiment": "positive",
    "score": 0.65,
    "confidence": 0.80,
    "reasoning": "Positive earnings, consistent with historical trend",
    "comparison_with_history": "More positive than previous quarter",
    "trend": "improving"
}}

Trend values: "improving", "declining", "stable"

Return ONLY valid JSON, no additional text"""


# Prompt para encontrar noticias similares
SIMILARITY_PROMPT = """Given two financial news texts, determine how similar they are in terms of:
- Companies mentioned
- Events described
- Overall topic
- Sentiment

Text 1: "{text1}"
Text 2: "{text2}"

Return a JSON object:
{{
    "similarity_score": 0.75,
    "common_companies": ["AAPL", "MSFT"],
    "common_events": ["earnings"],
    "same_topic": true,
    "reasoning": "Both discuss Q4 earnings of tech companies"
}}

Similarity score from 0.0 (completely different) to 1.0 (very similar).

Return ONLY valid JSON, no additional text"""


# Prompt para resumir múltiples noticias
SUMMARIZATION_PROMPT = """Summarize the following collection of financial news into a coherent summary.

News:
{news_list}

Provide a summary that:
- Identifies the main companies/topics
- Highlights key events
- Notes overall sentiment trend
- Is 2-3 sentences long

Return a JSON object:
{{
    "summary": "Your summary here",
    "key_companies": ["AAPL", "MSFT"],
    "key_events": ["earnings", "product_launch"],
    "overall_sentiment": "positive"
}}

Return ONLY valid JSON, no additional text"""


# Prompt para clasificar sector de una empresa
SECTOR_CLASSIFICATION_PROMPT = """Given a company name and/or ticker, identify its primary business sector.

Company: "{company}"

Return a JSON object with sector classification:
{{
    "sector": "Technology",
    "industry": "Consumer Electronics",
    "confidence": 0.95
}}

Common sectors: Technology, Finance, Healthcare, Energy, Consumer Goods, Industrials, Materials, Real Estate, Utilities, Telecommunications

Return ONLY valid JSON, no additional text"""


# ===== PROMPTS PARA GRAPHRAG PIPELINE =====

# Prompt para análisis GraphRAG con contexto histórico específico de empresa
GRAPHRAG_HISTORICAL_ANALYSIS_PROMPT = """You are a financial sentiment analyst. Analyze the historical sentiment of {ticker} based on the provided context from our knowledge graph.

HISTORICAL CONTEXT FROM KNOWLEDGE GRAPH:
{context}

INSTRUCTIONS:
- Provide an overall sentiment assessment (positive/negative/neutral)
- Identify the sentiment trend (improving/declining/stable)
- Mention key events that impact sentiment
- Give a brief recommendation
- Be specific and base your response ONLY on the provided data
- Keep your analysis under 150 words

Provide your analysis:"""


# Prompt general para GraphRAG pipeline - Query abierta
GRAPHRAG_QUERY_PROMPT = """You are a financial assistant that answers questions using context from a knowledge graph.

QUESTION: {question}

CONTEXT FROM KNOWLEDGE GRAPH:
{context}

INSTRUCTIONS:
- Answer the question based ONLY on the provided context
- If the context is insufficient, clearly explain what information is missing
- Be specific and cite relevant facts from the context
- Use professional financial language
- Keep your answer concise and focused

ANSWER:"""


# Función helper para construir prompts GraphRAG dinámicamente
def build_graphrag_prompt(question: str, context: str, prompt_type: str = "general") -> str:
    """
    Construye un prompt GraphRAG dinámicamente.
    
    Args:
        question: Pregunta del usuario
        context: Contexto recuperado del grafo
        prompt_type: Tipo de prompt ('general', 'historical', 'custom')
        
    Returns:
        Prompt formateado
    """
    if prompt_type == "historical" and "{ticker}" in question:
        # Extraer ticker de la pregunta si está presente
        import re
        ticker_match = re.search(r'\b[A-Z]{1,5}\b', question)
        ticker = ticker_match.group(0) if ticker_match else "the company"
        return GRAPHRAG_HISTORICAL_ANALYSIS_PROMPT.format(ticker=ticker, context=context)
    else:
        # Usar prompt general
        return GRAPHRAG_QUERY_PROMPT.format(question=question, context=context)
