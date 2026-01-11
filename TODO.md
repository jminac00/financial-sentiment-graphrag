### Tareas pendientes:
- TODOs pendientes en:
        - main.py
        - query_engine.py (hay 3)
    - Revisar el fichero commands.py y dejar claro qué funcionalidades quiero que tenga.
    - Revisar el .env y eliminar todo lo innecesario, y refactorizar el código para usar lo mencionado pero ignorado
    - Hacer vídeo, memoria (README.md), demostración de funcionamiento, entregar también análisis críticos.
    - Añadir comprobaciones de seguridad, rate limits para la API, y otras medidas de seguridad recomendadas.
    - Crear un script de hacer/restaurar backup de Neo4j
    - Eliminar prompts que no se usan
    - Actualizar settings.py para eliminar lo que no se utilice
    - Añadir al schema de Neo4j el index creado por el embedding. Añadirlo también a la hora de procesar el grafo para no tener que ejecutar después otro script.
    - Revisar TODO del main.py graph-query.
    

### Futuras mejoras:
    - Modificar a partir de ahora el grafo de conocimiento para que el sentimiento, el sentiment_score y el confidence_score sean características de la relacion [new]->[mentions]->[company] MENTIONS. Esto se debe a que una misma noticia puede hahblar de varias empresas, y hablar de una de ellas bien, pero de otra mal. Futura mejora de cara al TFG.
    - Implementar un sistema autónomo de reportes automáticos diarios enviados al correo electrónico.
    - Implementar un sistema de alertas donde se ejecute un análisis autónomo cada cierto tiempo y nos avise si se detecta alguna noticia con un sentiment_score extremo.
    - Al hacer el retrieval del contexto para analizar noticias nuevas, recuperar también eventos similares. Modificar la estructura del grafo tal y como se explica en el primer guión de este apartado, para crear tripletas con mayor información y sentido.
    - Adaptar los prompts a un modelo LLM de razonamiento profundo en caso de que se disponga de un hardware potente.
    - Que graph_rag_pipeline no ignore otro tipo de entidades como Company y Events (REESTRUCTURAR EL GRAFO DE CONOCIMIENTO).
    - Mejorar la resolución de tickers y nombres de compañías en el grafo, para asegurar su veracidad.