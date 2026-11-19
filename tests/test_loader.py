from src.ingestion.pipeline import ingest_runbooks


def test_ingest_runbooks():

    chunks = ingest_runbooks(
        "data/raw/runbooks"
    )

    assert len(chunks) > 0

    document_ids = {
        chunk.metadata["document_id"]
        for chunk in chunks
    }

    assert "RUNBOOK-PAYMENT-001" in document_ids
    assert "RUNBOOK-ORDER-001" in document_ids
    assert "RUNBOOK-CUSTOMER-001" in document_ids

    for chunk in chunks:
        assert "service" in chunk.metadata
        assert "environment" in chunk.metadata
        assert "chunk_index" in chunk.metadata