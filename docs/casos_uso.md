# 📋 Casos de Uso - Financial Sentiment GraphRAG

Este documento detalla escenarios de uso del sistema con diferentes niveles de éxito esperado.

---

## Índice

1. [Caso Optimista: Análisis de Empresa Grande](#caso-1-optimista-análisis-de-empresa-grande)
2. [Caso Pesimista: Empresa con Poca Cobertura](#caso-2-pesimista-empresa-con-poca-cobertura)
3. [Caso Inverosímil: Consulta Amplia del Sector](#caso-3-inverosímil-consulta-amplia-del-sector)
4. [Caso Adicional: Comparación Competitiva](#caso-4-adicional-comparación-competitiva)
5. [Caso Adicional: Detección de Eventos](#caso-5-adicional-detección-de-eventos)

---

## Caso 1: Optimista - Análisis de Empresa Grande

### Contexto

Un analista financiero quiere evaluar el sentimiento actual de **Apple (AAPL)** antes de presentar un informe a sus clientes. Apple es una de las empresas más cubiertas mediáticamente del mundo.

### Ejecución

```bash
python main.py analyze --ticker AAPL --days 7
```

### Proceso Interno del Sistema

```
1. Validación de ticker
   └── Finnhub confirma: AAPL = Apple Inc.

2. Recuperación de noticias actuales
   └── Finnhub devuelve: 23 noticias en últimos 7 días

3. Verificación de caché
   └── 8 noticias ya procesadas (< 4 horas)
   └── 15 noticias nuevas a procesar

4. Para cada noticia nueva:
   a) Generar hash único (deduplicación)
   b) Buscar noticias de referencia similares
      └── Encontradas: 3 noticias históricas de Apple/sector tech
      └── Ejemplo: "Apple beats earnings expectations" (2023, positive)
   c) Analizar sentimiento con contexto
      └── LLM: "Basándome en patrones similares donde earnings 
               superaron expectativas, clasifico como POSITIVO 
               con score 0.72 y confianza 0.85"
   d) Extraer entidades
      └── Empresas: [AAPL]
      └── Eventos: [earnings, product_launch]
   e) Guardar en Neo4j

5. Calcular sentimiento global ponderado
   └── Score = Σ(sentiment_score × weight) / Σ(weight)
   └── Weight = confidence × recency_factor

6. Generar explicación con LLM
```

### Resultado Esperado

```
┌─────────────────────────────────────────────────────────┐
│               AAPL - Apple Inc.                         │
├─────────────────────────────────────────────────────────┤
│ Métrica           │ Valor                               │
├───────────────────┼─────────────────────────────────────┤
│ Total Noticias    │ 23                                  │
│ Sentimiento       │ POSITIVE                            │
│ Score             │ +0.542                              │
│ Confianza         │ 82.3%                               │
│ Distribución      │ ✅ 14 | ⚠️ 6 | ❌ 3                 │
└───────────────────┴─────────────────────────────────────┘

📰 Noticias Más Relevantes:
  1. [POSITIVE] Apple reports strong Q4 earnings, beats analyst
     expectations with record services revenue...
     Score: +0.82 | Confianza: 91% | Peso: 0.89
     
  2. [POSITIVE] iPhone 16 sales surge in China, reversing
     previous quarter's decline...
     Score: +0.68 | Confianza: 85% | Peso: 0.82
     
  3. [NEGATIVE] Apple faces new EU antitrust investigation
     over App Store policies...
     Score: -0.45 | Confianza: 78% | Peso: 0.65

🔗 Empresas Relacionadas:
  • MSFT - 8 co-menciones (competencia en sector tech)
  • GOOGL - 6 co-menciones (competencia en móviles)
  • QCOM - 4 co-menciones (proveedor de chips)

📅 Eventos Recientes:
  • earnings: Q4 2024 results exceeded expectations
  • product_launch: iPhone 16 series launch
  • lawsuit: EU antitrust investigation announced

📊 Análisis:
El sentimiento hacia Apple es positivo, impulsado principalmente
por los sólidos resultados del cuarto trimestre donde los ingresos
por servicios alcanzaron máximos históricos. Las ventas del iPhone 16
han superado expectativas, especialmente en el mercado chino donde
se revirtió la tendencia negativa del trimestre anterior.

Sin embargo, existen preocupaciones menores relacionadas con la nueva
investigación antimonopolio de la UE sobre las políticas del App Store,
aunque esto representa solo el 13% de las noticias analizadas y tiene
menor peso debido a que es un patrón ya conocido históricamente.

La alta confianza (82.3%) indica que las noticias son coherentes en
su mensaje y el sistema tiene certeza en su clasificación.

⏱ Tiempo de ejecución: 45.23 segundos
```

### Por qué Funciona Bien

1. **Alta cobertura mediática**: Apple tiene muchas noticias en Finnhub
2. **Patrones históricos claros**: El dataset de referencia contiene muchas noticias de Apple y sector tech
3. **Eventos reconocibles**: Earnings reports, product launches son patrones bien establecidos
4. **Terminología estándar**: El lenguaje financiero sobre Apple es similar al histórico

### Valor Añadido para el Usuario

- **Ahorro de tiempo**: En lugar de leer 23 artículos, obtiene un resumen
- **Contexto histórico**: Sabe que el patrón actual es similar a casos pasados positivos
- **Cuantificación**: Números concretos para su informe (score, confianza, distribución)
- **Identificación de riesgos**: Aunque el sentimiento es positivo, se identifica el riesgo regulatorio

---

## Caso 2: Pesimista - Empresa con Poca Cobertura

### Contexto

Un inversor quiere analizar **Duckhorn Portfolio (NAPA)**, una empresa vinícola pequeña cotizada en NYSE, antes de considerar una inversión.

### Ejecución

```bash
python main.py analyze --ticker NAPA --days 7
```

### Proceso Interno del Sistema

```
1. Validación de ticker
   └── Finnhub busca: "NAPA"
   └── Resultado: NAPA = Duckhorn Portfolio Inc. ✓

2. Recuperación de noticias actuales
   └── Finnhub devuelve: 0 noticias en últimos 7 días

3. Ampliación de búsqueda (automática)
   └── Intentando con 14 días...
   └── Finnhub devuelve: 1 noticia

4. Procesamiento de la noticia única
   a) Buscar noticias de referencia similares
      └── Encontradas: 0 noticias sobre vino/NAPA en referencia
      └── Similitud más cercana: Noticias sobre consumer goods (score: 0.42)
   b) Analizar sentimiento SIN contexto relevante
      └── LLM: "Sin ejemplos directos, analizo basándome en 
               términos generales. Score: 0.15, confianza: 0.48"

5. Calcular sentimiento global
   └── Solo 1 noticia = baja representatividad

6. Generar explicación
```

### Resultado Esperado

```
⚠️ ADVERTENCIA: Análisis basado en datos limitados

┌─────────────────────────────────────────────────────────┐
│           NAPA - Duckhorn Portfolio Inc.                │
├─────────────────────────────────────────────────────────┤
│ Métrica           │ Valor                               │
├───────────────────┼─────────────────────────────────────┤
│ Total Noticias    │ 1                                   │
│ Sentimiento       │ NEUTRAL                             │
│ Score             │ +0.150                              │
│ Confianza         │ 48.2%                               │
│ Distribución      │ ✅ 0 | ⚠️ 1 | ❌ 0                  │
└───────────────────┴─────────────────────────────────────┘

📰 Noticias Analizadas:
  1. [NEUTRAL] Duckhorn Portfolio announces participation in
     upcoming investor conference...
     Score: +0.15 | Confianza: 48%

🔗 Empresas Relacionadas:
  (No se encontraron co-menciones significativas)

📅 Eventos Recientes:
  (No se detectaron eventos significativos)

📊 Análisis:
El análisis de Duckhorn Portfolio está limitado por la escasa
cobertura mediática. Solo se encontró una noticia en las últimas
dos semanas, que anuncia participación en una conferencia de
inversores - un evento rutinario sin implicaciones claras.

La baja confianza (48.2%) refleja:
- Ausencia de noticias similares en el dataset de referencia
- Insuficiente volumen de datos para establecer tendencias
- Sector (vinos) poco representado en datos históricos

⚠️ RECOMENDACIÓN: Buscar fuentes adicionales de información
para este análisis. Los resultados no son estadísticamente
significativos.

⏱ Tiempo de ejecución: 18.45 segundos
```

### Por qué No Funciona Bien

1. **Baja cobertura mediática**: Finnhub tiene pocas noticias de empresas pequeñas
2. **Sin patrones de referencia**: El dataset no incluye sector vinícola
3. **Volumen insuficiente**: 1 noticia no permite identificar tendencias
4. **Baja confianza**: El LLM no tiene contexto para clasificar con certeza

### Limitaciones Demostradas

| Limitación | Impacto | Posible Mitigación |
|------------|---------|-------------------|
| Cobertura de Finnhub | Alto | Añadir más fuentes de noticias |
| Dataset de referencia | Alto | Ampliar con más sectores |
| Volumen mínimo | Medio | Configurar umbral mínimo de noticias |

### Valor Añadido (Limitado)

- **Transparencia**: El sistema indica claramente que los datos son insuficientes
- **Advertencia explícita**: El usuario sabe que no debe confiar solo en este análisis
- **Ahorro de tiempo**: Aunque limitado, confirma que no hay noticias relevantes

---

## Caso 3: Inverosímil - Consulta Amplia del Sector

### Contexto

Un periodista financiero quiere escribir un artículo sobre el impacto de la nueva regulación de IA en el sector tecnológico. Pregunta al sistema de forma muy abierta.

### Ejecución

```bash
python main.py graph-query "¿Cómo está afectando la regulación de inteligencia artificial a las empresas tecnológicas y cuál es el sentimiento general del mercado sobre este tema?"
```

### Proceso Interno del Sistema

```
1. Análisis de la pregunta
   └── Pregunta amplia, múltiples conceptos:
       - "regulación"
       - "inteligencia artificial"
       - "empresas tecnológicas"
       - "sentimiento general"

2. Recuperación de subgrafos relevantes (LlamaIndex)
   └── VectorStoreIndex busca: "regulation AI artificial intelligence tech"
   └── Nodos recuperados: 6 (top_k default)
   └── Relevancia variable:
       - Nodo 1: "EU AI Act impact on tech" (score: 0.78)
       - Nodo 2: "Microsoft AI investments" (score: 0.65)
       - Nodo 3: "Google antitrust ruling" (score: 0.52) ← Relacionado pero no exacto
       - Nodo 4: "OpenAI partnership news" (score: 0.48)
       - Nodo 5: "Meta AI development" (score: 0.45)
       - Nodo 6: "Apple privacy concerns" (score: 0.41) ← Tangencialmente relacionado

3. Construcción de contexto
   └── Textos de noticias + metadatos
   └── Total: ~4000 caracteres de contexto

4. Generación de respuesta (LLM)
   └── Prompt incluye contexto + pregunta
   └── LLM intenta sintetizar información dispersa
```

### Resultado Esperado

```
┌─────────────────────────────────────────────────────────────┐
│ Pregunta: ¿Cómo está afectando la regulación de              │
│ inteligencia artificial a las empresas tecnológicas...       │
└─────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────┐
│ Respuesta:                                                   │
│                                                              │
│ Basándome en la información disponible en el grafo de       │
│ conocimiento, puedo ofrecer una perspectiva parcial sobre   │
│ la regulación de IA y su impacto en empresas tecnológicas:  │
│                                                              │
│ **Impacto Regulatorio (datos limitados):**                  │
│ - El EU AI Act ha generado discusión, con menciones en      │
│   noticias clasificadas como neutrales a ligeramente        │
│   negativas para empresas como Meta y Google.               │
│ - No hay datos específicos sobre regulaciones de EE.UU.     │
│   en el período analizado.                                  │
│                                                              │
│ **Sentimiento por empresa (donde hay datos):**              │
│ - Microsoft: Positivo (inversiones en AI, partnerships)     │
│ - Google: Mixto (antitrust más que regulación AI)           │
│ - Meta: Neutral (desarrollo de Llama, sin impacto claro)    │
│                                                              │
│ **Limitaciones de esta respuesta:**                         │
│ El grafo no contiene suficientes noticias específicas       │
│ sobre "regulación de IA" para dar una visión completa.      │
│ La mayoría de noticias recuperadas tratan sobre             │
│ desarrollos de IA, no sobre su regulación específica.       │
│                                                              │
│ Para un análisis más profundo, recomiendo consultar         │
│ fuentes especializadas en política tecnológica.             │
└─────────────────────────────────────────────────────────────┘

Nodos: 6 | Tiempo: 23.87s
```

### Por qué el Resultado es Parcial

1. **Pregunta muy amplia**: Múltiples dimensiones difíciles de cubrir
2. **Mismatch temático**: El dataset de referencia no está enfocado en regulación
3. **Recuperación imprecisa**: Los nodos más relevantes solo tienen ~0.5 de similitud
4. **Generalización forzada**: El LLM intenta responder con información incompleta

### Comportamiento Observado

| Aspecto | Comportamiento | Calidad |
|---------|----------------|---------|
| Recuperación | Encuentra noticias relacionadas pero no exactas | Media |
| Contexto | Mezcla temas de IA con otros (antitrust) | Baja |
| Generación | Admite limitaciones, evita inventar | Buena |
| Utilidad | Punto de partida, no respuesta definitiva | Media |

### Cuándo Usar Este Tipo de Consultas

✅ **Apropiado para:**
- Exploración inicial de un tema
- Identificar empresas relacionadas
- Descubrir qué información existe en el grafo

❌ **No apropiado para:**
- Análisis profundo de políticas específicas
- Predicciones de mercado
- Decisiones de inversión

---

## Caso 4: Adicional - Comparación Competitiva

### Contexto

Un gestor de fondos quiere comparar el sentimiento entre los principales fabricantes de vehículos eléctricos para rebalancear su portfolio.

### Ejecución

```bash
python main.py compare TSLA RIVN LCID
```

### Resultado Esperado

```
┌─────────────────────────────────────────────────────────────────────┐
│                   Comparación de Sentimientos                        │
├───┬────────┬─────────────────┬────────────┬────────┬───────┬────────┤
│ # │ Ticker │ Empresa         │ Sentimiento│ Score  │ Conf  │ News   │
├───┼────────┼─────────────────┼────────────┼────────┼───────┼────────┤
│ 1 │ TSLA   │ Tesla Inc.      │ POSITIVE   │ +0.312 │ 76.2% │ 28     │
│ 2 │ RIVN   │ Rivian Automotv │ NEUTRAL    │ +0.087 │ 68.5% │ 12     │
│ 3 │ LCID   │ Lucid Group     │ NEGATIVE   │ -0.245 │ 71.3% │ 8      │
└───┴────────┴─────────────────┴────────────┴────────┴───────┴────────┘

📊 Análisis Comparativo:

Tesla lidera el segmento con sentimiento positivo (+0.312), impulsado
por el crecimiento en ventas del Model Y y la expansión de la red de
Superchargers. A pesar de algunas noticias negativas sobre recalls,
el volumen de cobertura positiva es significativamente mayor.

Rivian mantiene un sentimiento neutral cercano a cero. Las noticias
reflejan el equilibrio entre el progreso en producción del R1S y las
preocupaciones sobre la quema de efectivo. La confianza ligeramente
menor (68.5%) indica volatilidad en la cobertura.

Lucid Group muestra el sentimiento más débil (-0.245), afectado por
noticias sobre reducción de precios y preocupaciones sobre la
demanda. El menor volumen de noticias (8) también indica menor
visibilidad en el mercado.

**Recomendación basada en sentimiento:** 
TSLA > RIVN > LCID

⏱ Tiempo de ejecución: 89.45 segundos
```

---

## Caso 5: Adicional - Detección de Eventos

### Contexto

Un trader quiere identificar eventos significativos recientes en el sector bancario.

### Ejecución

```bash
python main.py graph-query "¿Qué eventos importantes han ocurrido en el sector bancario recientemente?"
```

### Resultado Esperado

```
┌─────────────────────────────────────────────────────────────┐
│ Respuesta:                                                   │
│                                                              │
│ En el sector bancario, el grafo registra los siguientes     │
│ eventos recientes:                                           │
│                                                              │
│ 📊 EARNINGS (Resultados Financieros):                       │
│ - JPMorgan (JPM): Q4 earnings beat expectations             │
│   Sentimiento: Positivo (+0.65)                             │
│ - Bank of America (BAC): Mixed results, trading revenue up  │
│   Sentimiento: Neutral (+0.12)                              │
│                                                              │
│ 👔 LEADERSHIP CHANGE:                                        │
│ - Wells Fargo (WFC): New CFO appointment announced          │
│   Sentimiento: Neutral (+0.08)                              │
│                                                              │
│ ⚖️ LAWSUIT/REGULATORY:                                       │
│ - Goldman Sachs (GS): Settlement in mortgage case           │
│   Sentimiento: Negativo (-0.35)                             │
│                                                              │
│ 📈 EXPANSION:                                                │
│ - Citigroup (C): New digital banking initiative             │
│   Sentimiento: Positivo (+0.42)                             │
│                                                              │
│ Sentimiento general del sector: NEUTRAL a LIGERAMENTE       │
│ POSITIVO, con resultados mixtos compensados por             │
│ iniciativas de crecimiento.                                 │
└─────────────────────────────────────────────────────────────┘
```

---

## Resumen de Escenarios

| Caso | Tipo | Éxito | Valor al Usuario |
|------|------|-------|------------------|
| 1. Apple (AAPL) | Optimista | ✅ Alto | Análisis completo y fiable |
| 2. Duckhorn (NAPA) | Pesimista | ⚠️ Bajo | Identifica falta de datos |
| 3. Regulación IA | Inverosímil | ⚠️ Parcial | Punto de partida, no definitivo |
| 4. Comparación EV | Adicional | ✅ Alto | Ranking cuantificado |
| 5. Eventos Bancarios | Adicional | ✅ Medio-Alto | Resumen estructurado |

---

## Recomendaciones de Uso

### Cuándo Usar el Sistema

✅ **Ideal para:**
- Empresas del S&P500 y otras grandes capitalizaciones
- Análisis de noticias en inglés
- Comparaciones entre competidores directos
- Identificación de eventos específicos (earnings, M&A, layoffs)

### Cuándo Buscar Alternativas

❌ **Limitado para:**
- Empresas pequeñas o poco cubiertas
- Mercados emergentes
- Noticias en idiomas distintos al inglés
- Predicciones de precio

### Mejores Prácticas

1. **Verificar volumen de noticias**: Si < 5 noticias, considerar datos insuficientes
2. **Revisar confianza**: Si < 60%, tomar resultado con precaución
3. **Corroborar con otras fuentes**: No depender exclusivamente del sistema
4. **Usar consultas específicas**: Preguntas concretas dan mejores resultados que amplias

---

*Este documento se actualizará con nuevos casos de uso conforme se expanda el sistema.*