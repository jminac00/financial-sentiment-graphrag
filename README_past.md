# 📊 Financial Sentiment GraphRAG

Sistema de análisis de sentimiento financiero basado en GraphRAG para empresas del S&P500.

## 🎯 Características

- ✅ Análisis diario automático del S&P500
- ✅ GraphRAG con Neo4j para contexto histórico
- ✅ LLMs locales con Ollama (privacidad total)
- ✅ Informes automatizados por email
- ✅ Detección de eventos importantes
- ✅ Sistema de alertas en tiempo real
- ✅ CLI interactiva para consultas personalizadas

## 🏗️ Arquitectura

```
Usuario → CLI/Reports → GraphRAG (LlamaIndex) → Neo4j Graph
                              ↓                ↘
                          Contexto        LLM (Ollama)
                              ↓
                        Respuesta final
```

**Rol de LlamaIndex**:
- Orquesta el pipeline GraphRAG (KnowledgeGraphIndex + retriever).
- Conecta con Neo4j mediante `Neo4jGraphStore`.
- Recupera subgrafos relevantes y construye el contexto para el LLM.

**Flujo GraphRAG**:
1. Las noticias procesadas se almacenan como nodos y relaciones en Neo4j.
2. El usuario consulta con lenguaje natural (CLI o scripts).
3. LlamaIndex recupera subgrafos relevantes desde Neo4j.
4. Se construye un contexto textual con tripletas y metadatos.
5. Ollama genera la respuesta usando ese contexto.

## 🛠️ Stack Tecnológico

- **Python**: 3.11.9
- **LLM**: Ollama (llama3.2, mistral)
- **Orquestador**: LlamaIndex
- **Base de Datos**: Neo4j
- **APIs**: Finnhub, Alpha Vantage
- **Containerización**: Docker

## 📋 Requisitos Previos

- Python 3.11+
- Docker & Docker Compose
- 8GB RAM mínimo
- API Keys (gratuitas):
  - [Finnhub](https://finnhub.io/)
  - [Alpha Vantage](https://www.alphavantage.co/)

## 🚀 Instalación Rápida

### 1. Clonar repositorio
```bash
git clone https://github.com/jminac00/financial-sentiment-graphrag.git
cd financial-sentiment-graphrag
```

### 2. Configurar variables de entorno
```bash
cp .env.example .env
# Editar .env con tus API keys
```

### 3. Iniciar servicios con Docker
```bash
docker-compose up -d
```

### 4. Instalar dependencias Python
```bash
python -m venv venv
source venv/bin/activate  # En Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 5. Configuración inicial
```bash
python scripts/setup_initial.py
```

### 6. Descargar modelos LLM
```bash
python scripts/download_models.py
```

### 7. Descargar dataset inicial
Descargar el dataset aquí: [Dataset Inicial](https://www.kaggle.com/datasets/sbhatti/financial-sentiment-analysis/data)

Se debe guardar en `.\data\initial_data.csv` (con ese nombre en concreto)

### 8. Procesar el dataset inicial
Este proceso puede tardar varias horas.
```bash
python scripts/process_initial_dataset.py
```

## 📖 Uso

### Análisis Manual
```bash
python main.py analyze --ticker AAPL
```

### Informe Diario Completo
```bash
python main.py daily-report
```

### Modo Interactivo (CLI)
```bash
python main.py interactive
```

### Iniciar Scheduler Automático
```bash
python main.py start-scheduler
```

## 🧪 Testing

```bash
# Tests unitarios
pytest tests/unit

# Tests de integración
pytest tests/integration

# Evaluación con datasets
python evaluation/evaluate.py
```

## 📊 Estructura del Proyecto

```
financial-sentiment-graphrag/
├── src/                    # Código fuente
│   ├── config/            # Configuración
│   ├── data_sources/      # APIs de noticias
│   ├── graph/             # Gestión Neo4j
│   ├── llm/               # Integración Ollama
│   ├── processors/        # Procesamiento noticias
│   ├── rag/               # Motor GraphRAG
│   ├── reports/           # Generación informes
│   ├── scheduler/         # Tareas programadas
│   └── cli/               # Interfaz CLI
├── tests/                 # Tests
├── evaluation/            # Evaluación modelos
├── docker/                # Configuración Docker
├── docs/                  # Documentación
└── scripts/               # Scripts utilidad
```

## 🔧 Configuración

Edita `src/config/settings.py` o usa variables de entorno:

```env
# APIs
FINNHUB_API_KEY=tu_key_aqui
ALPHA_VANTAGE_API_KEY=tu_key_aqui

# Neo4j
NEO4J_URI=bolt://localhost:7687
NEO4J_USER=neo4j
NEO4J_PASSWORD=tu_password

# Ollama
OLLAMA_HOST=http://localhost:11434
OLLAMA_MODEL_ENTITY=llama3.2:3b
OLLAMA_MODEL_SENTIMENT=llama3.1:8b

# Email (opcional)
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USER=tu_email
SMTP_PASSWORD=tu_password
```

## 📈 Métricas de Evaluación

- **Accuracy**: Precisión general
- **Macro-F1**: F1 promedio por clase
- **Precision/Recall**: Por categoría de sentimiento
- **Cohen's Kappa**: Concordancia con ground truth

## 🐛 Troubleshooting

### Error de conexión a Neo4j
```bash
docker-compose restart neo4j
```

### Ollama no responde
```bash
docker-compose restart ollama
# O verificar: curl http://localhost:11434/api/tags
```

### Límite de API alcanzado
El sistema usa caché automático. Verifica logs en `logs/app.log`

## 📚 Documentación

- [Guía de Arquitectura](docs/architecture.md)
- [Guía de Setup Detallada](docs/setup_guide.md)
- [Guía de Usuario](docs/user_guide.md)

## 🤝 Contribución

Este es un proyecto personal educativo. Sugerencias son bienvenidas mediante issues.

## 📄 Licencia

MIT License - Ver [LICENSE](LICENSE)

## 👤 Autor

Javier Miñambres Calvo - [GitHub](https://github.com/jminac00)

## 🙏 Agradecimientos

- [LlamaIndex](https://www.llamaindex.ai/)
- [Ollama](https://ollama.ai/)
- [Neo4j](https://neo4j.com/)
- [Finnhub](https://finnhub.io/)
- [Kaggle Financial Sentiment Analysis dataset by SBHATTI](https://www.kaggle.com/datasets/sbhatti/financial-sentiment-analysis/data)
