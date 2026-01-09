"""
Pipeline GraphRAG con LlamaIndex + Neo4j.
Recupera subgrafos relevantes y genera respuestas con LLM.

Este es el componente CORE del sistema GraphRAG.
Usa prompts centralizados de src/llm/prompts.py y LLMs de src/llm/llamaindex_llm.py.
"""

from typing import Any, Dict, List, Sequence

from llama_index.core import StorageContext
from llama_index.core.indices.knowledge_graph import KnowledgeGraphIndex
from llama_index.core.schema import NodeWithScore
from llama_index.graph_stores.neo4j import Neo4jGraphStore

from src.config.settings import settings
from src.llm.llamaindex_llm import get_llamaindex_models
from src.llm.prompts import build_graphrag_prompt, GRAPHRAG_QUERY_PROMPT
from src.utils.logger import setup_logger

logger = setup_logger(__name__)

DEFAULT_TOP_K = settings.LLAMAINDEX_RETRIEVER_TOP_K


class GraphRAGPipeline:
    """Pipeline para ejecutar consultas GraphRAG sobre Neo4j usando LlamaIndex."""

    def __init__(self) -> None:
        """
        Inicializa el pipeline GraphRAG.
        
        Configura:
        - Neo4jGraphStore (conexión al grafo)
        - LLM de Ollama (para generación de respuestas)
        - Modelo de embeddings (para búsqueda semántica)
        - KnowledgeGraphIndex (índice sobre el grafo)
        """
        logger.info("="*60)
        logger.info("Inicializando GraphRAG Pipeline")
        logger.info("="*60)
        
        # 1. Configurar Neo4j graph store
        logger.info("Paso 1/4: Configurando Neo4j GraphStore")
        try:
            self.graph_store = Neo4jGraphStore(
                username=settings.NEO4J_USER,
                password=settings.NEO4J_PASSWORD,
                url=settings.NEO4J_URI,
                database=settings.NEO4J_DATABASE,
            )
            logger.info("✓ Neo4j GraphStore configurado: uri=%s, database=%s", 
                       settings.NEO4J_URI, settings.NEO4J_DATABASE)
        except Exception as e:
            logger.error("✗ Error configurando Neo4j GraphStore: %s", e)
            raise
        
        # 2. Configurar LLM y Embeddings usando módulo centralizado
        logger.info("Paso 2/4: Inicializando LLM y Embeddings (Ollama)")
        try:
            self.llm, self.embed_model = get_llamaindex_models(
                llm_model_type="sentiment",  # Usa modelo de sentiment para GraphRAG
                host=settings.OLLAMA_HOST,
            )
            logger.info("✓ LLM y Embeddings inicializados correctamente")
        except Exception as e:
            logger.error("✗ Error inicializando LLM/Embeddings: %s", e)
            raise
        
        # 3. Crear storage context con graph store
        logger.info("Paso 3/4: Creando StorageContext")
        try:
            storage_context = StorageContext.from_defaults(graph_store=self.graph_store)
            logger.info("✓ StorageContext creado")
        except Exception as e:
            logger.error("✗ Error creando StorageContext: %s", e)
            raise
        
        # 4. Crear KnowledgeGraphIndex con LLM y embed_model explícitos
        logger.info("Paso 4/4: Creando KnowledgeGraphIndex")
        try:
            self.index = KnowledgeGraphIndex(
                storage_context=storage_context,
                llm=self.llm,
                embed_model=self.embed_model,
            )
            logger.info("✓ KnowledgeGraphIndex creado")
            logger.info("  - Estrategia de retrieval: %s", settings.LLAMAINDEX_RETRIEVER_STRATEGY)
            logger.info("  - Top K por defecto: %d", DEFAULT_TOP_K)
        except Exception as e:
            logger.error("✗ Error creando KnowledgeGraphIndex: %s", e)
            raise
        
        logger.info("="*60)
        logger.info("✓ GraphRAG Pipeline inicializado correctamente")
        logger.info("="*60)

    def retrieve_subgraph(self, question: str, top_k: int = DEFAULT_TOP_K) -> List[NodeWithScore]:
        """
        Recupera subgrafos relevantes usando el índice de LlamaIndex.

        Args:
            question: Pregunta del usuario
            top_k: Número de nodos a recuperar

        Returns:
            Lista de nodos con score de relevancia
        """
        logger.info("Recuperando subgrafos relevantes del grafo...")
        logger.debug("  Query: %s", question)
        logger.debug("  Top K: %d", top_k)
        logger.debug("  Estrategia: %s", settings.LLAMAINDEX_RETRIEVER_STRATEGY)

        try:
            # Configurar retriever con parámetros
            retriever_kwargs: Dict[str, Any] = {"similarity_top_k": top_k}

            # Solo agregar retriever_mode si no es 'similarity' (que es el default)
            if settings.LLAMAINDEX_RETRIEVER_STRATEGY != "similarity":
                retriever_kwargs["retriever_mode"] = settings.LLAMAINDEX_RETRIEVER_STRATEGY

            retriever = self.index.as_retriever(**retriever_kwargs)
            nodes = retriever.retrieve(question)

            logger.info("✓ Recuperados %d nodos del grafo", len(nodes))

            # Log detalles de nodos recuperados (solo en DEBUG)
            if logger.level <= 10:  # DEBUG level
                for idx, node_with_score in enumerate(nodes, 1):
                    score = node_with_score.score or 0.0
                    logger.debug("  Nodo %d: score=%.3f", idx, score)

            return nodes

        except Exception as e:
            logger.error("✗ Error recuperando subgrafos: %s", e)
            raise

    def retrieve_similar_reference_news(
        self,
        news_text: str,
        top_k: int = 5
    ) -> List[Dict[str, Any]]:
        """
        Busca noticias de referencia semánticamente similares usando LlamaIndex.

        IMPORTANTE:
        - Busca en TODAS las empresas, no solo la mencionada
        - Filtra SOLO noticias con is_reference=true
        - Excluye otros tipos de nodos (Company, Event)

        Esto permite que una noticia sobre layoffs en Microsoft ayude a analizar
        una noticia similar sobre layoffs en Google.

        Args:
            news_text: Texto de la noticia a analizar
            top_k: Número de noticias similares a recuperar

        Returns:
            Lista de noticias de referencia con sentiment, score, similitud
        """
        logger.info("Buscando noticias de referencia similares...")
        logger.debug("  Texto (preview): %s...", news_text[:100])
        logger.debug("  Top K solicitado: %d", top_k)

        try:
            # Recuperar más nodos para poder filtrar después (3x para compensar filtrado)
            retriever = self.index.as_retriever(
                similarity_top_k=top_k * 3,
                retriever_mode="similarity"
            )

            nodes = retriever.retrieve(news_text)
            logger.debug("  Nodos recuperados del grafo: %d", len(nodes))

            # FILTRAR: Solo noticias de referencia (is_reference=true)
            reference_news: List[Dict[str, Any]] = []

            for node_with_score in nodes:
                node = node_with_score.node
                metadata = getattr(node, "metadata", {}) or {}

                # Obtener el contenido del nodo
                content = ""
                if hasattr(node, "get_content"):
                    content = node.get_content()
                elif hasattr(node, "text"):
                    content = str(getattr(node, "text", ""))

                # Verificar que es noticia de referencia
                is_reference = metadata.get("is_reference", False)

                # También verificar en el contenido si tiene formato de noticia
                # (el nodo debe tener texto sustancial, no solo relaciones)
                if not content or len(content) < 20:
                    continue

                # Si el nodo tiene is_reference=true explícitamente, usarlo
                # De lo contrario, verificar si parece ser una noticia de referencia
                if is_reference or metadata.get("source", "").startswith("initial_dataset"):
                    reference_news.append({
                        "text": content[:500],  # Limitar texto
                        "sentiment": metadata.get("sentiment"),
                        "similarity_score": node_with_score.score or 0.0,
                        "companies": metadata.get("companies", []),
                        "source": metadata.get("source", "unknown")
                    })

                    if len(reference_news) >= top_k:
                        break

            logger.info("✓ Encontradas %d noticias de referencia similares", len(reference_news))

            # Log detalles de noticias encontradas
            for idx, news in enumerate(reference_news, 1):
                logger.debug(
                    "  [%d] sentiment=%s, similarity=%.3f, companies=%s",
                    idx,
                    news.get("sentiment", "N/A"),
                    news.get("similarity_score", 0),
                    news.get("companies", [])
                )

            return reference_news

        except Exception as e:
            logger.error("✗ Error buscando noticias de referencia: %s", e)
            return []

    def build_context(self, nodes: Sequence[NodeWithScore]) -> str:
        """
        Convierte los nodos recuperados en contexto legible para el LLM.
        
        Args:
            nodes: Nodos recuperados del grafo
            
        Returns:
            Contexto formateado como texto
        """
        logger.info("Construyendo contexto desde nodos recuperados...")
        
        if not nodes:
            logger.warning("No se recuperaron nodos del grafo")
            return "No se recuperaron nodos del grafo para esta consulta."

        sections: List[str] = []
        
        for idx, node_with_score in enumerate(nodes, start=1):
            node = node_with_score.node
            score = node_with_score.score or 0.0
            metadata = getattr(node, "metadata", {}) or {}
            
            # Extraer triplets (relaciones del grafo)
            triplets = metadata.get("triplets") or metadata.get("relationships") or []

            section_lines = [f"### Subgrafo {idx} (relevancia={score:.3f})"]

            # Formatear triplets si existen
            if triplets:
                section_lines.append("Relaciones relevantes:")
                section_lines.extend(self._format_triplets(triplets))

            # Extraer contenido del nodo
            content = self._extract_node_content(node)
            if content:
                section_lines.append("Contenido:")
                section_lines.append(content)

            # Formatear metadata adicional (excluyendo triplets)
            metadata_lines = self._format_metadata(metadata)
            if metadata_lines:
                section_lines.append("Metadatos:")
                section_lines.extend(metadata_lines)

            sections.append("\n".join(section_lines))

        context_text = "\n\n".join(sections)
        
        logger.info("✓ Contexto construido: %d caracteres desde %d nodos", 
                   len(context_text), len(nodes))
        logger.debug("Contexto preview: %s...", context_text[:200])
        
        return context_text

    def _query(self, question: str, top_k: int = DEFAULT_TOP_K, prompt_type: str = "general") -> Dict[str, Any]:
        """
        Ejecuta consulta GraphRAG completa: recuperación → contexto → respuesta LLM.
        
        Args:
            question: Pregunta del usuario
            top_k: Número de nodos a recuperar
            prompt_type: Tipo de prompt a usar ('general' o 'historical')
            
        Returns:
            Diccionario con pregunta, contexto, respuesta y metadatos
        """
        logger.info("")
        logger.info("="*60)
        logger.info("EJECUTANDO QUERY GRAPHRAG")
        logger.info("="*60)
        logger.info("Pregunta: %s", question)
        logger.info("Top K: %d", top_k)
        logger.info("Tipo de prompt: %s", prompt_type)
        logger.info("")
        
        try:
            # Paso 1: Recuperar subgrafos relevantes
            logger.info("[1/3] Recuperando subgrafos...")
            nodes = self.retrieve_subgraph(question, top_k=top_k)
            
            # Paso 2: Construir contexto desde nodos
            logger.info("[2/3] Construyendo contexto...")
            context_text = self.build_context(nodes)
            
            # Paso 3: Generar respuesta con LLM usando prompt centralizado
            logger.info("[3/3] Generando respuesta con LLM...")
            prompt = build_graphrag_prompt(question, context_text, prompt_type=prompt_type)
            
            logger.debug("Prompt completo:\n%s", prompt)
            
            response = self.llm.complete(prompt)
            answer_text = getattr(response, "text", str(response)).strip()
            
            logger.info("✓ Respuesta generada: %d caracteres", len(answer_text))
            logger.debug("Respuesta preview: %s...", answer_text[:150])
            
            # Resultado completo
            result = {
                "question": question,
                "context": context_text,
                "answer": answer_text,
                "nodes_retrieved": len(nodes),
                "prompt_type": prompt_type,
            }
            
            logger.info("="*60)
            logger.info("✓ QUERY GRAPHRAG COMPLETADA")
            logger.info("="*60)
            logger.info("")
            
            return result
            
        except Exception as e:
            logger.error("✗ Error ejecutando query GraphRAG: %s", e, exc_info=True)
            raise

    def _extract_node_content(self, node: Any) -> str:
        """
        Obtiene el contenido principal de un nodo.
        
        Args:
            node: Nodo de LlamaIndex
            
        Returns:
            Contenido del nodo como texto
        """
        if hasattr(node, "get_content"):
            return node.get_content(metadata_mode="all")
        if hasattr(node, "text"):
            return str(node.text)
        return str(node)

    def _format_triplets(self, triplets: Sequence[Any]) -> List[str]:
        """
        Formatea tripletas del grafo en texto legible.
        
        Args:
            triplets: Lista de tripletas (subject, predicate, object)
            
        Returns:
            Lista de strings formateados
        """
        formatted: List[str] = []
        for triplet in triplets:
            if isinstance(triplet, (list, tuple)) and len(triplet) == 3:
                subject, predicate, obj = triplet
                formatted.append(f"- ({subject}) -[{predicate}]-> ({obj})")
            else:
                formatted.append(f"- {triplet}")
        return formatted

    def _format_metadata(self, metadata: Dict[str, Any]) -> List[str]:
        """
        Formatea metadata excluyendo campos voluminosos.
        
        Args:
            metadata: Diccionario de metadata
            
        Returns:
            Lista de strings formateados
        """
        # Excluir campos que ya fueron procesados
        cleaned = {
            key: value
            for key, value in metadata.items()
            if key not in {"triplets", "relationships"}
        }
        
        if not cleaned:
            return []
        
        return [f"- {key}: {value}" for key, value in cleaned.items()]


# Instancia singleton del pipeline
_pipeline_instance = None


def get_pipeline() -> GraphRAGPipeline:
    """
    Obtiene la instancia singleton del pipeline GraphRAG.
    
    Returns:
        Instancia de GraphRAGPipeline
    """
    global _pipeline_instance
    if _pipeline_instance is None:
        logger.info("Creando nueva instancia de GraphRAGPipeline")
        _pipeline_instance = GraphRAGPipeline()
    return _pipeline_instance


def query_graph_rag(question: str, top_k: int = DEFAULT_TOP_K, prompt_type: str = "general") -> Dict[str, Any]:
    """
    Función pública para ejecutar GraphRAG con Neo4j.
    Usa singleton para evitar reinicializar el pipeline en cada query.
    
    Args:
        question: Pregunta del usuario
        top_k: Número de nodos a recuperar
        prompt_type: Tipo de prompt ('general' o 'historical')
        
    Returns:
        Diccionario con resultado de la query
    """
    pipeline = get_pipeline()
    return pipeline._query(question, top_k=top_k, prompt_type=prompt_type)