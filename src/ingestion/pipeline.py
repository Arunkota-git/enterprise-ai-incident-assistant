from langchain_core.documents import Document

from src.ingestion.cleaner import clean_runbook
from src.ingestion.chunker import chunk_runbook
from src.ingestion.loaders import load_markdown_runbooks
from src.ingestion.metadata import extract_runbook_metadata
from src.ingestion.validators import validate_runbook


def ingest_runbooks(
    directory: str,
) -> list[Document]:
    """
    Load, enrich, validate, clean and chunk enterprise runbooks.
    """

    documents = load_markdown_runbooks(
        directory
    )

    all_chunks = []

    for document in documents:

        enriched_document = extract_runbook_metadata(
            document
        )

        validate_runbook(
            enriched_document
        )

        cleaned_document = clean_runbook(
            enriched_document
        )

        chunks = chunk_runbook(
            cleaned_document
        )

        all_chunks.extend(
            chunks
        )

    return all_chunks