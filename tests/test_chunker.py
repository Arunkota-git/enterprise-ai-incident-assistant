from langchain_core.documents import Document

from src.ingestion.chunker import chunk_runbook


def test_chunk_runbook_preserves_metadata():

    document = Document(
        page_content="""
# Payment Service

## Database Timeout

Database connection pool utilisation is above 90%.

## Deployment Investigation

Review recent deployments and configuration changes.
""",
        metadata={
            "document_id": "RUNBOOK-PAYMENT-001",
            "service": "payment-service",
        },
    )

    chunks = chunk_runbook(
        document
    )

    assert len(chunks) >= 2

    for chunk in chunks:

        assert (
            chunk.metadata["document_id"]
            == "RUNBOOK-PAYMENT-001"
        )

        assert (
            chunk.metadata["service"]
            == "payment-service"
        )

        assert "chunk_index" in chunk.metadata