# 📘 Manual de Usuario - Financial Sentiment GraphRAG

## Índice

1. [Introducción](#introducción)
2. [Requisitos del Sistema](#requisitos-del-sistema)
3. [Instalación](#instalación)
4. [Configuración](#configuración)
5. [Uso del Sistema](#uso-del-sistema)
6. [Comandos CLI](#comandos-cli)
7. [Interpretación de Resultados](#interpretación-de-resultados)
8. [Solución de Problemas](#solución-de-problemas)
9. [FAQ](#faq)

---

## Introducción

Financial Sentiment GraphRAG es un sistema de análisis de sentimiento financiero que utiliza inteligencia artificial local para analizar noticias de empresas cotizadas. El sistema combina un grafo de conocimiento con modelos de lenguaje para proporcionar análisis contextualizados.

### ¿Qué puede hacer este sistema?

1. **Analizar el sentimiento** de noticias financieras de cualquier empresa
2. **Comparar** el sentimiento entre múltiples empresas
3. **Consultar** el grafo de conocimiento en lenguaje natural
4. **Generar reportes** de las empresas con mejor/peor sentimiento

---

## Requisitos del Sistema

### Hardware Mínimo

| Componente | Mínimo | Recomendado |
|------------|--------|-------------|
| **CPU** | 4 cores | 8+ cores |
| **RAM** | 8 GB | 16 GB |
| **Disco** | 20 GB libres | 50 GB SSD |
| **GPU** | No requerida | NVIDIA con 6GB+ VRAM |

### Software Requerido

| Software | Versión | Enlace |
|----------|---------|--------|
| Python | 3.11+ | [python.org](https://www.python.org/downloads/) |
| Docker Desktop | Latest | [docker.com](https://www.docker.com/products/docker-desktop/) |
| Git | Latest | [git-scm.com](https://git-scm.com/download/win) |

### API Keys Necesarias

| API | Coste | Límites | Enlace |
|-----|-------|---------|--------|
| **Finnhub** | Gratis | 60 llamadas/min | [finnhub.io/register](https://finnhub.io/register) |

---

## Instalación

### Paso 1: Clonar el Repositorio

```bash
git clone https://github.com/jminac00/financial-sentiment-graphrag.git
cd financial-sentiment-graphrag
```

### Paso 2: Configurar Variables de Entorno

```bash
# Copiar archivo de ejemplo
cp .env.example .env

# Editar con tu editor preferido
notepad .env  # Windows
nano .env     # Linux/Mac
```

**Variables críticas a configurar:**
```env
FINNHUB_API_KEY=tu_api_key_de_finnhub
NEO4J_PASSWORD=contraseña_segura_minimo_24_caracteres    # Se genera automáticamente
```

### Paso 3: Iniciar Servicios Docker

```bash
# Asegúrate de que Docker Desktop esté ejecutándose
docker-compose up -d

# Verificar que los servicios están corriendo
docker-compose ps
```

**Servicios que deben aparecer:**
- `financial-graphrag-neo4j` - Base de datos de grafos
- `financial-graphrag-ollama` - Servidor de LLM local

### Paso 4: Crear Entorno Python

```bash
# Crear entorno virtual
python -m venv venv

# Activar entorno
# Windows:
venv\Scripts\activate
# Linux/Mac:
source venv/bin/activate

# Instalar dependencias
pip install -r requirements.txt
```

### Paso 5: Descargar Modelos de IA

```bash
python scripts/download_models.py
```

Este proceso descarga aproximadamente 10GB de modelos:
- `llama3.2:3b` - Desarrollo (~2GB)
- `llama3.1:8b` - Producción (~4.7GB)
- `mistral:7b` - Entidades (~4.1GB)
- `nomic-embed-text` - Embeddings (~300MB)

**⏱️ Tiempo estimado: 30-60 minutos** (depende de la conexión)

### Paso 6: Descargar Dataset Inicial

1. Descargar desde: [Kaggle Financial Sentiment](https://www.kaggle.com/datasets/sbhatti/financial-sentiment-analysis/data)
2. Guardar como: `data/initial_data.csv`

### Paso 7: Procesar Dataset Inicial

```bash
python scripts/process_initial_dataset.py --confirm
```

**⚠️ IMPORTANTE**: Este proceso puede tardar hasta **32 horas** dependiendo del hardware. Se dispone del fichero backups/neo4j.dump el cual se puede importar, contiene el grafo de conocimiento con el dataset inicial ya procesado.

El script:
- Limpia la base de datos Neo4j
- Procesa 5,842 noticias
- Extrae entidades con LLM
- Crea el grafo de conocimiento

### Paso 8: Construir Índice de Referencia

```bash
python scripts/build_reference_index.py
```

**⏱️ Tiempo estimado: 10-30 minutos**

### Paso 9: Verificar Instalación

```bash
# Test completo de conexiones
python scripts/test_connections.py

# Test rápido
python main.py analyze --ticker AAPL
```

---

## Configuración

### Archivo .env

```env
# === OBLIGATORIOS ===
FINNHUB_API_KEY=tu_api_key
NEO4J_PASSWORD=tu_contraseña_segura

# === OPCIONALES ===

# Entorno (development usa modelos más pequeños y rápidos)
ENVIRONMENT=development  # o production

# Días de histórico a analizar
NEWS_LOOKBACK_DAYS=7

# Número máximo de noticias a procesar
MAX_NEWS_TO_PROCESS=20

# Workers para procesamiento paralelo
NEWS_PROCESSING_WORKERS=2

# Modelo de embeddings
OLLAMA_MODEL_EMBEDDING=nomic-embed-text

# Nivel de log
LOG_LEVEL=INFO  # DEBUG, INFO, WARNING, ERROR
```

### Cambiar entre Desarrollo y Producción

```bash
# Desarrollo (más rápido, menos preciso)
ENVIRONMENT=development

# Producción (más lento, más preciso)
ENVIRONMENT=production
```

| Modo | Modelo Entidades | Modelo Sentimiento | Velocidad |
|------|------------------|-------------------|-----------|
| Development | llama3.2:3b | llama3.2:3b | Rápido |
| Production | mistral:7b | llama3.1:8b | Lento |

---

## Uso del Sistema

### Flujo de Trabajo Típico

```
┌─────────────────┐     ┌─────────────────┐     ┌─────────────────┐
│  1. INICIAR     │────▶│  2. ANALIZAR    │────▶│  3. INTERPRETAR │
│  SERVICIOS      │     │  EMPRESA        │     │  RESULTADOS     │
└─────────────────┘     └─────────────────┘     └─────────────────┘
        │                       │                       │
        ▼                       ▼                       ▼
docker-compose up -d    main.py analyze      Leer explicación
                        --ticker AAPL        del LLM
```

### Antes de Cada Sesión

1. **Verificar Docker**: Asegúrate de que Docker Desktop esté corriendo
2. **Verificar Ollama**: Asegúrate de que Ollama esté corriendo.
3. **Verificar Neo4j**: Asegúrate de que Neo4j esté corriendo.
4. **Iniciar servicios**: `docker-compose up -d`
5. **Activar entorno Python**: `venv\Scripts\activate`

---

## Comandos CLI

### 1. Analizar Empresa (`analyze`)

Analiza el sentimiento actual de una empresa específica.

```bash
python main.py analyze --ticker AAPL
python main.py analyze --ticker AAPL --days 14
python main.py analyze -t MSFT -d 7
```

**Parámetros:**
| Parámetro | Alias | Descripción | Default |
|-----------|-------|-------------|---------|
| `--ticker` | `-t` | Símbolo de la empresa | Requerido |
| `--days` | `-d` | Días de histórico | 7 |

**Ejemplo de salida:**
```
┌───────────────────────────────────────────────┐
│           AAPL - Apple Inc.                   │
├───────────────┬───────────────────────────────┤
│ Total Noticias│ 15                            │
│ Sentimiento   │ POSITIVE                      │
│ Score         │ +0.423                        │
│ Confianza     │ 78.5%                         │
│ Distribución  │ ✅ 8 | ⚠️ 5 | ❌ 2            │
└───────────────┴───────────────────────────────┘

📰 Noticias Más Relevantes:
  1. [POSITIVE] Apple reports record Q4 earnings...
  2. [POSITIVE] iPhone 16 sales exceed expectations...
  3. [NEUTRAL] Apple announces new product event...

📊 Análisis:
El sentimiento de Apple es positivo debido principalmente
a los sólidos resultados del Q4 y las ventas del iPhone 16.
Los analistas destacan el crecimiento en servicios...
```

### 2. Comparar Empresas (`compare`)

Compara el sentimiento entre múltiples empresas.

```bash
python main.py compare AAPL MSFT GOOGL
python main.py compare TSLA RIVN LCID
```

**Ejemplo de salida:**
```
┌───────────────────────────────────────────────────────────────┐
│                 Comparación de Sentimientos                    │
├───┬────────┬─────────────┬────────────┬───────┬──────┬────────┤
│ # │ Ticker │ Empresa     │ Sentimiento│ Score │ Conf │ News   │
├───┼────────┼─────────────┼────────────┼───────┼──────┼────────┤
│ 1 │ AAPL   │ Apple Inc.  │ POSITIVE   │ +0.42 │ 78%  │ 15     │
│ 2 │ MSFT   │ Microsoft   │ POSITIVE   │ +0.35 │ 82%  │ 18     │
│ 3 │ GOOGL  │ Alphabet    │ NEUTRAL    │ +0.08 │ 71%  │ 12     │
└───┴────────┴─────────────┴────────────┴───────┴──────┴────────┘

📊 Análisis Comparativo:
Apple lidera en sentimiento positivo, impulsado por los
resultados del Q4. Microsoft mantiene un sentimiento sólido
gracias al crecimiento en Azure. Alphabet muestra señales
mixtas debido a preocupaciones regulatorias...
```

### 3. Consulta GraphRAG (`graph-query`)

Realiza consultas en lenguaje natural sobre el grafo de conocimiento.

```bash
python main.py graph-query "¿Cuál es el sentimiento sobre Apple?"
python main.py graph-query "¿Qué empresas han tenido layoffs recientes?"
python main.py graph-query "Resumen del sector tecnológico" --top-k 10
```

**Parámetros:**
| Parámetro | Alias | Descripción | Default |
|-----------|-------|-------------|---------|
| `--top-k` | `-k` | Nodos del grafo a recuperar | 6 |

**Ejemplo de salida:**
```
┌─────────────────────────────────────────────────────────────┐
│ Pregunta: ¿Cuál es el sentimiento sobre Apple?              │
└─────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────┐
│ Respuesta:                                                  │
│                                                             │
│ Basándome en las noticias del grafo, el sentimiento hacia   │
│ Apple es mayoritariamente positivo. Las noticias recientes  │
│ destacan:                                                   │
│ - Resultados financieros sólidos en Q4 2024                 │
│ - Ventas del iPhone 17 superando expectativas               │
│ - Crecimiento del 15% en servicios                          │
│                                                             │
│ Sin embargo, hay algunas preocupaciones sobre la            │
│ competencia en el mercado chino.                            │
└─────────────────────────────────────────────────────────────┘

Nodos: 6 | Tiempo: 12.34s
```

### 4. Reporte de Top Empresas (`report`)

Genera un reporte de las empresas con mejor y peor sentimiento.

```bash
python main.py report
python main.py report --top 20
```

**Ejemplo de salida:**
```
✅ TOP EMPRESAS POSITIVAS
┌───┬────────┬────────────┬─────────┐
│ # │ Ticker │ Sentimiento│ Noticias│
├───┼────────┼────────────┼─────────┤
│ 1 │ NVDA   │ +0.687     │ 25      │
│ 2 │ META   │ +0.542     │ 18      │
│ 3 │ AAPL   │ +0.423     │ 15      │
└───┴────────┴────────────┴─────────┘

❌ TOP EMPRESAS NEGATIVAS
┌───┬────────┬────────────┬─────────┐
│ # │ Ticker │ Sentimiento│ Noticias│
├───┼────────┼────────────┼─────────┤
│ 1 │ BA     │ -0.623     │ 22      │
│ 2 │ INTC   │ -0.451     │ 14      │
│ 3 │ DIS    │ -0.312     │ 11      │
└───┴────────┴────────────┴─────────┘
```

### 5. Otros Comandos

```bash
# Ver ayuda
python main.py --help

# Ver versión
python main.py --version

# Ejecutar setup inicial
python main.py setup
```

---

## Interpretación de Resultados

### Escala de Sentimiento

| Score | Categoría | Interpretación |
|-------|-----------|----------------|
| +0.7 a +1.0 | Muy Positivo | Noticias muy favorables |
| +0.3 a +0.7 | Positivo | Noticias mayoritariamente favorables |
| -0.3 a +0.3 | Neutral | Noticias mixtas o informativas |
| -0.7 a -0.3 | Negativo | Noticias mayoritariamente desfavorables |
| -1.0 a -0.7 | Muy Negativo | Noticias muy desfavorables |

### Score de Confianza

| Confianza | Significado |
|-----------|-------------|
| > 80% | Alta fiabilidad, noticias coherentes |
| 60-80% | Fiabilidad media, algunas inconsistencias |
| < 60% | Baja fiabilidad, considerar con precaución |

### Distribución de Sentimientos

```
✅ 8 | ⚠️ 5 | ❌ 2

8 noticias positivas
5 noticias neutrales
2 noticias negativas
```

### Empresas Relacionadas

Las empresas que aparecen frecuentemente co-mencionadas en las mismas noticias. Útil para identificar competidores o empresas del mismo sector.

### Eventos Recientes

Eventos detectados automáticamente:
- `earnings` - Resultados financieros
- `merger` - Fusiones
- `acquisition` - Adquisiciones
- `layoff` - Despidos
- `product_launch` - Lanzamientos de productos

---

## Solución de Problemas

### Error: "Cannot connect to Neo4j"

```bash
# Verificar que Docker está corriendo
docker ps

# Reiniciar Neo4j
docker-compose restart neo4j

# Ver logs
docker-compose logs neo4j
```

### Error: "Ollama model not found"

```bash
# Listar modelos instalados
ollama list

# Descargar modelo faltante
ollama pull llama3.2:3b

# Verificar conexión
curl http://localhost:11434/api/tags
```

### Error: "Dataset no encontrado"

```bash
# Verificar que el archivo existe
ls data/initial_data.csv

# El archivo debe tener las columnas:
# Sentence, Sentiment
```

### Procesamiento muy lento

1. **Reducir modelo**: Cambiar a `ENVIRONMENT=development`
2. **Reducir noticias**: `MAX_NEWS_TO_PROCESS=10`
3. **Usar GPU**: Si tienes NVIDIA, Ollama la detecta automáticamente

### El análisis no encuentra noticias

```bash
# Verificar que hay noticias en el grafo
python -c "from src.graph.neo4j_manager import neo4j_manager; neo4j_manager.print_stats()"

# Verificar API key de Finnhub
curl "https://finnhub.io/api/v1/company-news?symbol=AAPL&from=2024-01-01&to=2024-01-10&token=TU_API_KEY"
```

---

## FAQ

### ¿Cuánto tiempo tarda el primer análisis?

El primer análisis de una empresa tarda más porque:
1. Obtiene noticias de Finnhub
2. Las procesa con LLM
3. Las guarda en Neo4j

**Tiempo típico**: 30-120 segundos

Los análisis posteriores son más rápidos si las noticias ya están en caché.

### ¿Funciona offline?

**Parcialmente**. Necesitas conexión para:
- Obtener noticias nuevas de Finnhub
- Primera descarga de modelos

Una vez descargados los modelos y procesadas las noticias, puedes consultar el grafo offline.

### ¿Puedo analizar empresas no estadounidenses?

Sí, si Finnhub las cubre. Usa el ticker correcto:
- `7203.T` - Toyota (Japón)
- `VOW3.DE` - Volkswagen (Alemania)

### ¿Los resultados son fiables para invertir?

**⚠️ NO**. Este es un proyecto académico. Los resultados:
- No constituyen asesoramiento financiero
- Pueden contener errores
- No deben usarse como única fuente para decisiones de inversión

### ¿Cómo puedo mejorar la precisión?

1. Usar modo producción: `ENVIRONMENT=production`
2. Aumentar `REFERENCE_CONTEXT_TOP_K` a 5
3. Procesar más noticias: `MAX_NEWS_TO_PROCESS=50`
4. Usar modelos más grandes si tienes GPU

---

## Atajos de Teclado

| Comando | Descripción |
|---------|-------------|
| `Ctrl+C` | Cancelar operación actual |
| `q` | Salir del modo interactivo |

---

## Siguiente Paso

Después de familiarizarte con los comandos básicos, puedes:

1. **Explorar Neo4j Browser**: http://localhost:7474
2. **Ver el grafo visualmente**: Ejecutar queries Cypher
3. **Personalizar prompts**: Editar `src/llm/prompts.py`

---

*Para soporte técnico, crear un issue en GitHub.*