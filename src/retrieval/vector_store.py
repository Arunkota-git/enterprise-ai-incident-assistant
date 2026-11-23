from langchain_core.documents import Document
from langchain_core.vectorstores import InMemoryVectorStore

from src.retrieval.embeddings import embedding_model


def build_vector_store(
    documents: list[Document],
) -> InMemoryVectorStore:
    """
    Build a local vector store from already-processed RAG chunks.

    This implementation is for development and learning.
    Later we can replace it with pgvector without changing
    the higher-level retrieval logic.
    """

    vector_store = InMemoryVectorStore(
        embedding=embedding_model
    )

    vector_store.add_documents(
        documents
    )

    return vector_store