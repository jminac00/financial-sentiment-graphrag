"""
Templates de prompts para los modelos LLM.
Basados en el paper de GraphRAG para análisis financiero.
"""

# Prompt para extracción de entidades
ENTITY_EXTRACTION_PROMPT = """You are a financial information extraction system.

Task:
Extract entities from the following financial news text.

Text:"{text}"

Rules (STRICT):
- Extract ONLY information explicitly stated in the text.
- DO NOT infer, assume, or guess.
- If something is not clearly mentioned, ignore it.
- Output ONLY valid JSON. No text before or after.

Entities to extract:

1. companies:
- name: Company name as written.
- ticker: Stock ticker if explicitly mentioned.
  - Remove "$" if present.
  - Must contain ONLY uppercase letters A-Z.
  - If not mentioned, use null.
- sector:
  - Use ONLY one of the following values:
    energy, materials, industrials, consumer discretionary,
    consumer staples, health care, financials, technology,
    communication services, utilities, real estate, not specified
  - If not explicitly mentioned or clearly inferable, use "not specified".

2. events:
- Extract ONLY events clearly stated in the text.
- Each event must have:
  - type: One of the following values ONLY:
    earnings, merger, acquisition, product_launch, layoff,
    expansion, partnership, lawsuit, bankruptcy, dividend,
    stock_split, leadership_change, general
  - description: Short factual description based strictly on the text.
- Use "general" ONLY if no other type applies.

Output format (MANDATORY):
{{
  "companies": [
    {{
      "name": string,
      "ticker": string | null,
      "sector": string
    }}
  ],
  "events": [
    {{
      "type": string,
      "description": string
    }}
  ]
}}

Additional constraints:
- If NO companies are found, return: "companies": []
- If NO events are found, return: "events": []
- DO NOT add placeholder text.
- DO NOT explain your reasoning."""


# Prompt para análisis de sentimiento
SENTIMENT_ANALYSIS_PROMPT = """You are a financial sentiment analyst. Analyze the sentiment of the following text FROM THE PERSPECTIVE OF {target_company}.

Text: "{text}"

IMPORTANT: The same news can have different sentiment implications for different companies.
- Analyze how this news affects {target_company} specifically
- A news that is positive for one company may be negative for another

Analyze the sentiment and return a JSON object with:
- sentiment: "positive", "negative", or "neutral" (for {target_company})
- score: A number from -1.0 (very negative) to 1.0 (very positive), 0.0 is neutral
- confidence: Your confidence level from 0.0 to 1.0
- reasoning: Brief explanation (1-2 sentences) of why you assigned this sentiment FOR {target_company}

Consider:
- Positive indicators: growth, increase, profit, success, expansion, strong earnings, beat expectations
- Negative indicators: decline, decrease, loss, failure, layoffs, missed expectations, weak earnings
- Neutral: factual statements without clear positive/negative implications for {target_company}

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


# Prompt para análisis de sentimiento con contexto de noticias de REFERENCIA
# Este prompt usa ejemplos de noticias similares (de cualquier empresa) analizadas por expertos
SENTIMENT_WITH_REFERENCE_CONTEXT_PROMPT = """You are a financial sentiment classification system.

Task:
Determine the sentiment of the NEWS TO ANALYZE FROM THE PERSPECTIVE OF {target_company},
using the REFERENCE EXAMPLES as guidance. The reference examples may involve DIFFERENT
companies but similar financial situations or events.

IMPORTANT: The same news can have different sentiment implications for different companies.
Analyze how this news specifically affects {target_company}.

REFERENCE EXAMPLES (expert-labeled):
{context}

NEWS TO ANALYZE:
"{text}"

STRICT RULES:
- Analyze sentiment FROM THE PERSPECTIVE OF {target_company}
- Use the reference examples to identify sentiment patterns
- Do NOT copy company names from the references
- Do NOT infer information not explicitly present
- Be concise and factual
- Output ONLY valid JSON. No extra text.

Sentiment labels:
- "positive" (for {target_company})
- "negative" (for {target_company})
- "neutral"

Scoring rules:
- score range: -1.0 to 1.0
- strong positive impact on {target_company} → closer to 1.0
- strong negative impact on {target_company} → closer to -1.0
- mixed or factual news → around 0.0

Confidence rules:
- range: 0.0 to 1.0
- high similarity to references → higher confidence
- weak or unclear similarity → lower confidence

OUTPUT FORMAT (MANDATORY):
{{
  "sentiment": string,
  "score": number,
  "confidence": number,
  "reasoning": string
}}

Reasoning rules:
- Maximum 2-3 short sentences
- Explain how this affects {target_company} specifically
- Reference patterns or event types (e.g., earnings miss, layoffs, expansion)
- Do NOT mention specific reference companies"""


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


# Prompt para generar explicación del sentimiento global calculado
SENTIMENT_EXPLANATION_PROMPT = """You are a financial sentiment analyst. Generate a brief explanation for the calculated sentiment of {ticker}.

CALCULATED SENTIMENT:
- Overall: {sentiment}
- Score: {score}
- Confidence: {confidence}

TOP RELEVANT NEWS (most impactful):
{news_list}

DISTRIBUTION:
- Positive: {positive_count}
- Negative: {negative_count}
- Neutral: {neutral_count}

INSTRUCTIONS:
- Explain WHY the sentiment is {sentiment} in 2-3 sentences
- Reference the most impactful news items by their key points
- Note any important nuances (e.g., mixed signals, high/low confidence)
- Write in Spanish
- Be concise and direct

Return ONLY the explanation text, no JSON or formatting."""


# Prompt para análisis comparativo de múltiples empresas
COMPARISON_ANALYSIS_PROMPT = """You are a financial analyst. Generate a brief comparative analysis of the following companies based on their sentiment data.

COMPANIES DATA:
{companies_data}

INSTRUCTIONS:
- Compare the sentiment scores and trends between companies
- Highlight the company with the best and worst sentiment
- Note any significant differences in confidence or news volume
- If companies are from similar sectors, mention any competitive implications
- Write in Spanish
- Keep it to 3-4 sentences maximum
- Be concise and insightful

Return ONLY the analysis text, no JSON or formatting."""
