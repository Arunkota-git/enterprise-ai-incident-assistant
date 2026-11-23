from functools import lru_cache

from langchain_core.documents import Document

from src.ingestion.pipeline import ingest_runbooks
from src.retrieval.vector_store import build_vector_store


@lru_cache(maxsize=4)
def create_runbook_retriever(
    runbook_directory: str,
):
    """
    Build and cache the development vector store.

    Repeated calls with the same directory reuse the
    already embedded vector store instead of embedding
    all documents again.
    """

    chunks = ingest_runbooks(
        runbook_directory
    )

    vector_store = build_vector_store(
        chunks
    )

    return vector_store


def build_metadata_filter(
    service: str | None = None,
    environment: str | None = None,
):

    def metadata_filter(
        document: Document,
    ) -> bool:

        if (
            service is not None
            and document.metadata.get("service")
            != service
        ):
            return False

        if (
            environment is not None
            and document.metadata.get("environment")
            != environment
        ):
            return False

        return True

    return metadata_filter


def retrieve_runbook_context(
    query: str,
    vector_store,
    k: int = 3,
    service: str | None = None,
    environment: str | None = None,
) -> list[Document]:

    metadata_filter = build_metadata_filter(
        service=service,
        environment=environment,
    )

    return vector_store.similarity_search(
        query,
        k=k,
        filter=metadata_filter,
    )


def retrieve_runbook_context_with_scores(
    query: str,
    vector_store,
    k: int = 5,
    service: str | None = None,
    environment: str | None = None,
):

    metadata_filter = build_metadata_filter(
        service=service,
        environment=environment,
    )

    return vector_store.similarity_search_with_score(
        query,
        k=k,
        filter=metadata_filter,
    )