from langchain_core.documents import Document

from src.ingestion.loaders import load_markdown_runbooks
from src.ingestion.metadata import extract_runbook_metadata
from src.ingestion.validators import validate_runbook


def ingest_runbooks(
    directory: str,
) -> list[Document]:
    """
    Load, enrich and validate enterprise runbooks.
    """

    documents = load_markdown_runbooks(
        directory
    )

    processed_documents = []

    for document in documents:

        enriched_document = extract_runbook_metadata(
            document
        )

        validate_runbook(
            enriched_document
        )

        processed_documents.append(
            enriched_document
        )

    return processed_documents