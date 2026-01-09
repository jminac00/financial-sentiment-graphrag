### Tareas pendientes:
- TODOs pendientes en:
        - main.py
        - query_engine.py (hay 3)
    - Revisar el fichero commands.py y dejar claro qué funcionalidades quiero que tenga.
    - Revisar el .env y eliminar todo lo innecesario, y refactorizar el código para usar lo mencionado pero ignorado
    - Hacer vídeo, memoria (README.md), demostración de funcionamiento, entregar también análisis críticos.
    - Añadir comprobaciones de seguridad, rate limits para la API, y otras medidas de seguridad recomendadas.
    - Actualizar el .dump con el grafo de conocimiento creado con las noticias de referencia.
    - Actualizar el grafo para añadir a las noticias el hash.
    - Arreglar el script de hacer/restaurar backup de Neo4j


### Futuras mejoras:
- Modificar a partir de ahora el grafo de conocimiento para que el sentimiento, el sentiment_score y el confidence_score sean características de la relacion [new]->[mentions]->[company] MENTIONS. Esto se debe a que una misma noticia puede hahblar de varias empresas, y hablar de una de ellas bien, pero de otra mal. Futura mejora de cara al TFG.
- Implementar un sistema autónomo de reportes automáticos diarios enviados al correo electrónico.
- Implementar un sistema de alertas donde se ejecute un análisis autónomo cada cierto tiempo y nos avise si se detecta alguna noticia con un sentiment_score extremo.