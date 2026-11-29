import boto3
from pathlib import Path
from tempfile import TemporaryDirectory


import psycopg

from pgvector.utils import Vector
from pgvector.psycopg import register_vector

from src.config import DATABASE_URL
from src.ingestion.pipeline import ingest_runbooks
from src.retrieval.embeddings import embed_documents
from src.retrieval.embeddings import embed_text


EMBEDDING_DIMENSION = 3072


def get_psycopg_url() -> str:
    return DATABASE_URL.replace(
        "postgresql+psycopg://",
        "postgresql://",
    )


def create_runbook_vector_table() -> None:
    """
    Create the persistent table used to store
    runbook chunks and their embeddings.
    """

    sql = f"""
    CREATE TABLE IF NOT EXISTS runbook_chunks (
        id BIGSERIAL PRIMARY KEY,

        document_id TEXT NOT NULL,
        service TEXT NOT NULL,
        environment TEXT NOT NULL,

        section TEXT,
        subsection TEXT,

        chunk_index INTEGER NOT NULL,

        version TEXT,
        classification TEXT,
        owner TEXT,
        source TEXT,

        content TEXT NOT NULL,

        embedding VECTOR({EMBEDDING_DIMENSION}) NOT NULL,

        created_at TIMESTAMPTZ
            NOT NULL DEFAULT CURRENT_TIMESTAMP,

        UNIQUE (
            document_id,
            chunk_index
        )
    );
    """

    with psycopg.connect(
        get_psycopg_url()
    ) as connection:

        with connection.cursor() as cursor:

            cursor.execute(
                sql
            )

        connection.commit()

def ingest_runbooks_to_pgvector(
    directory: str,
) -> int:
    """
    Chunk, embed and persist runbooks into PostgreSQL.
    """

    chunks = ingest_runbooks(
        directory
    )

    texts = [
        chunk.page_content
        for chunk in chunks
    ]

    embeddings = embed_documents(
        texts
    )

    with psycopg.connect(
        get_psycopg_url()
    ) as connection:

        register_vector(
            connection
        )

        with connection.cursor() as cursor:

            for chunk, embedding in zip(
                chunks,
                embeddings,
            ):

                metadata = chunk.metadata

                cursor.execute(
                    """
                    INSERT INTO runbook_chunks (
                        document_id,
                        service,
                        environment,
                        section,
                        subsection,
                        chunk_index,
                        version,
                        classification,
                        owner,
                        source,
                        content,
                        embedding
                    )
                    VALUES (
                        %s, %s, %s, %s, %s, %s,
                        %s, %s, %s, %s, %s, %s
                    )
                    ON CONFLICT (
                        document_id,
                        chunk_index
                    )
                    DO UPDATE SET
                        service = EXCLUDED.service,
                        environment = EXCLUDED.environment,
                        section = EXCLUDED.section,
                        subsection = EXCLUDED.subsection,
                        version = EXCLUDED.version,
                        classification = EXCLUDED.classification,
                        owner = EXCLUDED.owner,
                        source = EXCLUDED.source,
                        content = EXCLUDED.content,
                        embedding = EXCLUDED.embedding;
                    """,
                    (
                        metadata["document_id"],
                        metadata["service"],
                        metadata["environment"],
                        metadata.get("heading_2"),
                        metadata.get("heading_3"),
                        metadata["chunk_index"],
                        metadata.get("version"),
                        metadata.get("classification"),
                        metadata.get("owner"),
                        metadata.get("source"),
                        chunk.page_content,
                        Vector(embedding),
                    ),
                )

        connection.commit()

    return len(chunks)

def search_runbook_chunks(
    query: str,
    service: str,
    environment: str = "production",
    k: int = 3,
):
    """
    Search persisted runbook chunks using pgvector
    cosine similarity.
    """

    query_embedding = embed_text(
        query
    )

    sql = """
        SELECT
            document_id,
            service,
            environment,
            section,
            subsection,
            chunk_index,
            version,
            source,
            content,
            1 - (embedding <=> %s) AS similarity
        FROM runbook_chunks
        WHERE service = %s
          AND environment = %s
        ORDER BY embedding <=> %s
        LIMIT %s;
    """

    with psycopg.connect(
        get_psycopg_url()
    ) as connection:

        register_vector(
            connection
        )

        with connection.cursor() as cursor:

            vector = Vector(
                query_embedding
            )

            cursor.execute(
                sql,
                (
                    vector,
                    service,
                    environment,
                    vector,
                    k,
                ),
            )

            rows = cursor.fetchall()

    return rows


def ingest_runbooks_from_s3(bucket_name: str):

    s3 = boto3.client(
        "s3",
        region_name="eu-north-1"
    )

    prefix = "runbooks/"

    paginator = s3.get_paginator("list_objects_v2")

    with TemporaryDirectory() as temp_dir:

        downloaded_count = 0

        for page in paginator.paginate(
            Bucket=bucket_name,
            Prefix=prefix
        ):

            for obj in page.get("Contents", []):

                object_key = obj["Key"]
                filename = object_key[len(prefix):]

                # Process Markdown files directly under runbooks/
                if (
                    not filename.endswith(".md")
                    or "/" in filename
                    or "\\" in filename
                    or ":" in filename
                ):
                    continue

                local_path = Path(temp_dir) / filename

                s3.download_file(
                    bucket_name,
                    object_key,
                    str(local_path)
                )

                downloaded_count += 1

                print(f"Downloaded: {object_key}")

        if downloaded_count == 0:
            raise RuntimeError("No runbooks found in S3.")

        print(f"Downloaded {downloaded_count} runbooks")

        return ingest_runbooks_to_pgvector(temp_dir)