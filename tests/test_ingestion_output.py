from src.ingestion.pipeline import ingest_runbooks


def test_print_ingested_chunks():

    chunks = ingest_runbooks(
        "data/raw/runbooks"
    )

    print(
        f"\nTOTAL CHUNKS: {len(chunks)}"
    )

    for chunk in chunks:

        print(
            "\n================================"
        )

        print(
            "CHUNK INDEX:",
            chunk.metadata.get("chunk_index"),
        )

        print(
            "HEADING 1:",
            chunk.metadata.get("heading_1"),
        )

        print(
            "HEADING 2:",
            chunk.metadata.get("heading_2"),
        )

        print(
            "HEADING 3:",
            chunk.metadata.get("heading_3"),
        )

        print(
            "\nCONTENT:\n"
        )

        print(
            chunk.page_content
        )

    assert len(chunks) > 0