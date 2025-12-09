# 📦 Guía de Instalación - Financial Sentiment GraphRAG

Esta guía te ayudará a configurar el proyecto paso a paso en tu máquina Windows.

## 📋 Requisitos del Sistema

### Hardware Mínimo
- **CPU**: Ryzen 5 5500U o equivalente
- **RAM**: 8GB (recomendado 16GB)
- **Disco**: 20GB libres (para modelos LLM)
- **GPU**: Opcional (acelera inferencia)

### Software Necesario

1. **Python 3.11+** (✅ Tienes 3.11.9)
   - Descarga: https://www.python.org/downloads/
   - ⚠️ Durante instalación: marcar "Add Python to PATH"

2. **Docker Desktop**
   - Descarga: https://www.docker.com/products/docker-desktop/
   - Versión Windows 10/11 (64-bit)
   - Requiere WSL 2 (se instala automáticamente)

3. **Git** (para control de versiones)
   - Descarga: https://git-scm.com/download/win
   - O usar GitHub Desktop

4. **Visual Studio Code** (recomendado)
   - Descarga: https://code.visualstudio.com/
   - Extensiones recomendadas:
     - Python
     - Docker
     - GitLens

## 🚀 Instalación Paso a Paso

### Opción A: Instalación Automática (Recomendada)

```bash
# 1. Clonar el repositorio
git clone https://github.com/jminac00/financial-sentiment-graphrag.git
cd financial-sentiment-graphrag

# 2. Ejecutar script de setup
setup.bat
```

El script automático:
- ✅ Verifica Python
- ✅ Crea entorno virtual
- ✅ Instala dependencias
- ✅ Configura estructura del proyecto
- ✅ Crea archivo .env

### Opción B: Instalación Manual

#### 1. Clonar el Repositorio

```bash
git clone https://github.com/jminac00/financial-sentiment-graphrag.git
cd financial-sentiment-graphrag
```

#### 2. Crear Entorno Virtual

```bash
python -m venv venv
```

#### 3. Activar Entorno Virtual

```bash
# Windows (PowerShell)
venv\Scripts\Activate.ps1

# Windows (CMD)
venv\Scripts\activate.bat
```

#### 4. Actualizar pip

```bash
python -m pip install --upgrade pip
```

#### 5. Instalar Dependencias

```bash
pip install -r requirements.txt
```

#### 6. Ejecutar Setup Inicial

```bash
python scripts/setup_initial.py
```

## 🔑 Configuración de API Keys

### 1. Obtener Finnhub API Key (GRATIS)

1. Visita: https://finnhub.io/register
2. Crea una cuenta
3. Ve a tu Dashboard
4. Copia tu API Key
5. Límite gratuito: **60 llamadas/minuto**

### 2. Obtener Alpha Vantage API Key (GRATIS)

1. Visita: https://www.alphavantage.co/support/#api-key
2. Ingresa tu email
3. Recibirás la API Key por email
4. Límite gratuito: **25 llamadas/día**

### 3. Configurar .env

Edita el archivo `.env`:

```env
# APIs (REQUERIDO)
FINNHUB_API_KEY=tu_key_real_aqui
ALPHA_VANTAGE_API_KEY=tu_key_real_aqui

# Neo4j (ya configurado por defecto)
NEO4J_URI=bolt://localhost:7687
NEO4J_USER=neo4j
NEO4J_PASSWORD=financial_sentiment_2024

# Ollama (ya configurado por defecto)
OLLAMA_HOST=http://localhost:11434

# Email (OPCIONAL - para informes automáticos)
ENABLE_EMAIL_REPORTS=false
SMTP_USER=tu_email@gmail.com
SMTP_PASSWORD=tu_app_password
EMAIL_RECIPIENTS=tu_email@gmail.com
```

## 🐳 Iniciar Servicios Docker

### 1. Iniciar Docker Desktop

- Abre Docker Desktop
- Espera a que inicie (ícono en la bandeja del sistema)

### 2. Verificar Docker

```bash
docker --version
docker-compose --version
```

### 3. Iniciar Servicios

```bash
# Iniciar Neo4j y Ollama
docker-compose up -d

# Verificar que estén corriendo
docker-compose ps
```

### 4. Verificar Acceso

**Neo4j Browser**:
- URL: http://localhost:7474
- Usuario: `neo4j`
- Contraseña: `random_secret_key_minimum_24_characters` (comprobar en el .env)

**Ollama API**:
```bash
curl http://localhost:11434/api/tags
```

## 🤖 Descargar Modelos LLM

```bash
python scripts/download_models.py
```

Este proceso descargará:
- **llama3.2:3b** (~2GB) - Desarrollo
- **mistral:7b** (~4.1GB) - Producción
- **llama3.1:8b** (~4.7GB) - Producción

⚠️ **Nota**: La primera descarga puede tardar 30-60 minutos dependiendo de tu conexión.

### Verificar Modelos Instalados

```bash
ollama list
```

### Probar un Modelo

```bash
ollama run llama3.2:3b
```

## ✅ Verificación de Instalación

### 1. Verificar Instalación Completa

```bash
python main.py --help
```

Deberías ver:

```
Usage: main.py [OPTIONS] COMMAND [ARGS]...

  Financial Sentiment GraphRAG
  
  Sistema de análisis de sentimiento financiero basado en GraphRAG.

Commands:
  analyze          Analiza el sentimiento de una empresa específica
  daily-report     Genera el informe diario del S&P500
  evaluate         Evalúa el modelo con datasets de prueba
  health           Verifica el estado de los servicios
  interactive      Inicia el modo interactivo (chat)
  scheduler        Gestiona el scheduler de tareas automáticas
  setup            Ejecuta la configuración inicial del sistema
```

### 2. Health Check

```bash
python main.py health --service all
```

### 3. Test Rápido

```bash
# Probar conexión Neo4j
python -c "from neo4j import GraphDatabase; print('Neo4j OK')"

# Probar Ollama
python -c "import ollama; print('Ollama OK')"
```

## 🐛 Solución de Problemas

### Error: "Python no encontrado"

**Solución**:
```bash
# Verificar instalación
python --version

# Si no funciona, añadir a PATH manualmente:
# Panel de Control > Sistema > Configuración avanzada > Variables de entorno
# Añadir a PATH: C:\Users\TuUsuario\AppData\Local\Programs\Python\Python311
```

### Error: Docker no inicia

**Soluciones**:
1. Verificar virtualización habilitada en BIOS
2. Actualizar Docker Desktop a última versión
3. Verificar WSL 2:
   ```bash
   wsl --update
   ```

### Error: "Cannot connect to Neo4j"

**Soluciones**:
```bash
# Verificar que el contenedor esté corriendo
docker ps

# Reiniciar Neo4j
docker-compose restart neo4j

# Ver logs
docker-compose logs neo4j
```

### Error: "Ollama model not found"

**Solución**:
```bash
# Descargar manualmente
ollama pull llama3.2:3b

# Verificar modelos instalados
ollama list
```

### Error: "Module not found"

**Solución**:
```bash
# Verificar que el entorno virtual esté activado
# Deberías ver (venv) en el prompt

# Si no está activado:
venv\Scripts\activate.bat

# Reinstalar dependencias
pip install -r requirements.txt --force-reinstall
```

### Problema: Modelos LLM muy lentos

**Optimizaciones**:
1. Usar modelos cuantizados:
   ```bash
   # En lugar de llama3.1:8b, usar:
   ollama pull llama3.1:8b-q4_K_M
   ```

2. Ajustar configuración en `.env`:
   ```env
   # Usar modelos más pequeños
   OLLAMA_MODEL_SENTIMENT_DEV=llama3.2:3b
   ```

3. Reducir batch size:
   ```env
   NEWS_BATCH_SIZE=5  # En lugar de 10
   ```

### Problema: RAM insuficiente

**Solución**:
```env
# Reducir memoria de Neo4j en docker-compose.yml
NEO4J_dbms_memory_heap_max__size=1G  # En lugar de 2G
NEO4J_dbms_memory_pagecache_size=256m  # En lugar de 512m
```

## 📊 Próximos Pasos

Una vez completada la instalación:

1. **Familiarízate con la CLI**:
   ```bash
   python main.py --help
   ```

2. **Explora Neo4j Browser**:
   - http://localhost:7474
   - Ejecuta queries Cypher de prueba

3. **Prueba Ollama**:
   ```bash
   ollama run llama3.2:3b
   ```

4. **Lee la documentación**:
   - [Arquitectura del Sistema](architecture.md)
   - [Guía de Usuario](user_guide.md)

5. **Ejecuta los tests**:
   ```bash
   pytest tests/unit -v
   ```

## 📞 Soporte

Si encuentras problemas:

1. Revisa esta guía completa
2. Consulta los logs: `logs/app.log`
3. Revisa los logs de Docker: `docker-compose logs`
4. Crea un issue en GitHub con:
   - Descripción del problema
   - Logs relevantes
   - Sistema operativo y versión
   - Versiones de Python, Docker, etc.

## 🎓 Recursos Adicionales

- [Documentación LlamaIndex](https://docs.llamaindex.ai/)
- [Documentación Neo4j](https://neo4j.com/docs/)
- [Documentación Ollama](https://github.com/ollama/ollama/blob/main/docs/)
- [Finnhub API Docs](https://finnhub.io/docs/api)

---

**¡Listo para empezar! 🚀**
