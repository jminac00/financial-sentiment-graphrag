"""
Pipeline GraphRAG con LlamaIndex + Neo4j.
Recupera subgrafos relevantes y genera respuestas con LLM.
"""

from typing import Any, Dict, List, Sequence

from llama_index.core import StorageContext
from llama_index.core.indices.knowledge_graph import KnowledgeGraphIndex
from llama_index.core.schema import NodeWithScore
from llama_index.graph_stores.neo4j import Neo4jGraphStore
from llama_index.llms.ollama import Ollama

from src.config.settings import settings
from src.utils.logger import setup_logger

logger = setup_logger(__name__)

DEFAULT_TOP_K = settings.LLAMAINDEX_RETRIEVER_TOP_K


class GraphRAGPipeline:
    """Pipeline para ejecutar consultas GraphRAG sobre Neo4j."""

    def __init__(self) -> None:
        self.graph_store = Neo4jGraphStore(
            username=settings.NEO4J_USER,
            password=settings.NEO4J_PASSWORD,
            url=settings.NEO4J_URI,
            database=settings.NEO4J_DATABASE,
        )
        self.llm = Ollama(
            model=settings.OLLAMA_MODEL_SENTIMENT,
            base_url=settings.OLLAMA_HOST,
            request_timeout=120,
        )
        storage_context = StorageContext.from_defaults(graph_store=self.graph_store)
        # KnowledgeGraphIndex uses a StorageContext; pass the graph store via
        # StorageContext.from_defaults so the index can access the Neo4j store.
        self.index = KnowledgeGraphIndex(storage_context=storage_context)

    def retrieve_subgraph(self, question: str, top_k: int = DEFAULT_TOP_K) -> List[NodeWithScore]:
        """Recupera subgrafos relevantes usando el índice de LlamaIndex."""
        retriever_kwargs: Dict[str, Any] = {"similarity_top_k": top_k}
        if settings.LLAMAINDEX_RETRIEVER_STRATEGY != "similarity":
            retriever_kwargs["retriever_mode"] = settings.LLAMAINDEX_RETRIEVER_STRATEGY
        retriever = self.index.as_retriever(**retriever_kwargs)
        nodes = retriever.retrieve(question)
        logger.info("Recuperados %s nodos del grafo", len(nodes))
        return nodes

    def build_context(self, nodes: Sequence[NodeWithScore]) -> str:
        """Convierte los nodos recuperados en contexto legible para el LLM."""
        if not nodes:
            return "No se recuperaron nodos del grafo para esta consulta."

        sections: List[str] = []
        for idx, node_with_score in enumerate(nodes, start=1):
            node = node_with_score.node
            score = node_with_score.score or 0.0
            metadata = getattr(node, "metadata", {}) or {}
            triplets = metadata.get("triplets") or metadata.get("relationships") or []

            section_lines = [f"### Subgrafo {idx} (score={score:.3f})"]

            if triplets:
                section_lines.append("Tripletas relevantes:")
                section_lines.extend(self._format_triplets(triplets))

            content = self._extract_node_content(node)
            if content:
                section_lines.append("Contenido:")
                section_lines.append(content)

            metadata_lines = self._format_metadata(metadata)
            if metadata_lines:
                section_lines.append("Metadatos:")
                section_lines.extend(metadata_lines)

            sections.append("\n".join(section_lines))

        return "\n\n".join(sections)

    def query(self, question: str, top_k: int = DEFAULT_TOP_K) -> Dict[str, Any]:
        """Ejecuta consulta → recuperación → contexto → respuesta."""
        nodes = self.retrieve_subgraph(question, top_k=top_k)
        context_text = self.build_context(nodes)
        prompt = self._build_prompt(question, context_text)
        response = self.llm.complete(prompt)
        answer_text = getattr(response, "text", str(response)).strip()

        return {
            "question": question,
            "context": context_text,
            "answer": answer_text,
            "nodes_retrieved": len(nodes),
        }

    def _build_prompt(self, question: str, context: str) -> str:
        """Construye el prompt final para el LLM."""
        return (
            "Eres un asistente financiero que responde usando contexto del grafo.\n"
            "Si el contexto no es suficiente, explica las limitaciones.\n\n"
            f"Pregunta: {question}\n\n"
            "Contexto del grafo:\n"
            f"{context}\n\n"
            "Respuesta:"
        )

    def _extract_node_content(self, node: Any) -> str:
        """Obtiene el contenido principal de un nodo."""
        if hasattr(node, "get_content"):
            return node.get_content(metadata_mode="all")
        if hasattr(node, "text"):
            return str(node.text)
        return str(node)

    def _format_triplets(self, triplets: Sequence[Any]) -> List[str]:
        """Formatea tripletas del grafo en texto."""
        formatted: List[str] = []
        for triplet in triplets:
            if isinstance(triplet, (list, tuple)) and len(triplet) == 3:
                subject, predicate, obj = triplet
                formatted.append(f"- ({subject}) -[{predicate}]-> ({obj})")
            else:
                formatted.append(f"- {triplet}")
        return formatted

    def _format_metadata(self, metadata: Dict[str, Any]) -> List[str]:
        """Formatea metadata excluyendo campos voluminosos."""
        cleaned = {
            key: value
            for key, value in metadata.items()
            if key not in {"triplets", "relationships"}
        }
        if not cleaned:
            return []
        return [f"- {key}: {value}" for key, value in cleaned.items()]


pipeline = GraphRAGPipeline()


def query_graph_rag(question: str, top_k: int = DEFAULT_TOP_K) -> Dict[str, Any]:
    """Función pública para ejecutar GraphRAG con Neo4j."""
    return pipeline.query(question, top_k=top_k)