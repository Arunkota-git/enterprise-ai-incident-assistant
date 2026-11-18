from src.ingestion.pipeline import ingest_runbooks


def test_ingest_runbooks():

    chunks = ingest_runbooks(
        "data/raw/runbooks"
    )

    assert len(chunks) > 0

    first_chunk = chunks[0]

    assert first_chunk.metadata["document_id"] == "RUNBOOK-PAYMENT-001"
    assert first_chunk.metadata["service"] == "payment-service"
    assert first_chunk.metadata["environment"] == "production"
    assert first_chunk.metadata["owner"] == "Payments Platform Team"
    assert first_chunk.metadata["classification"] == "Internal"
    assert first_chunk.metadata["version"] == "2.1"

    assert "chunk_index" in first_chunk.metadata