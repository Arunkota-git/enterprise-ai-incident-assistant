
import boto3
import logging
import psycopg

from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import RLock
from time import perf_counter

from cachetools import TTLCache

from pgvector.utils import Vector
from pgvector.psycopg import register_vector

from src.config import DATABASE_URL, EMBEDDING_MODEL
from src.ingestion.pipeline import ingest_runbooks

from src.retrieval.embeddings import (
    embed_documents,
    embed_text,
)


# =========================================================
# 1. Configuration and Logging
# =========================================================

logger = logging.getLogger(__name__)

EMBEDDING_DIMENSION = 3072


# =========================================================
# 2. Query Embedding Cache - NEW
# =========================================================

embedding_cache = TTLCache(
    maxsize=256,
    ttl=300,
)

cache_lock = RLock()


def get_cached_embedding(
    query: str,
) -> list[float]:
    """
    Retrieve an existing query embedding from cache
    or generate a new embedding using Gemini.
    """

    start = perf_counter()

    query_hash = sha256(
        query.encode("utf-8")
    ).hexdigest()

    cache_key = (
        EMBEDDING_MODEL,
        query_hash,
    )

    # Thread-safe cache lookup.
    with cache_lock:

        cached_vector = embedding_cache.get(
            cache_key
        )

    if cached_vector is not None:

        logger.info(
            "Embedding cache HIT duration_ms=%.2f",
            (perf_counter() - start) * 1000,
        )

        return list(cached_vector)

    # Generate embedding outside the cache lock.
    embedding = tuple(
        embed_text(query)
    )

    if len(embedding) != EMBEDDING_DIMENSION:

        raise ValueError(
            "Unexpected query embedding dimension: "
            f"{len(embedding)}"
        )

    # Thread-safe cache update.
    with cache_lock:

        embedding_cache[cache_key] = embedding

    logger.info(
        "Embedding cache MISS duration_ms=%.2f",
        (perf_counter() - start) * 1000,
    )

    return list(embedding)


# =========================================================
# 3. PostgreSQL Connection Configuration
# =========================================================

def get_psycopg_url() -> str:

    return DATABASE_URL.replace(
        "postgresql+psycopg://",
        "postgresql://",
    )


# =========================================================
# 4. Create Vector Table and Metadata Index
# =========================================================

def create_runbook_vector_table() -> None:
    """
    Create the persistent runbook vector table
    and metadata filtering index.
    """

    table_sql = f"""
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

    index_sql = """
    CREATE INDEX IF NOT EXISTS
        idx_runbook_service_environment
    ON runbook_chunks (
        service,
        environment
    );
    """

    with psycopg.connect(
        get_psycopg_url()
    ) as connection:

        with connection.cursor() as cursor:

            cursor.execute(table_sql)

            cursor.execute(index_sql)

        connection.commit()

    logger.info(
        "Runbook vector table and metadata index ready"
    )


# =========================================================
# 5. Document Ingestion
# =========================================================

def ingest_runbooks_to_pgvector(
    directory: str,
) -> int:
    """
    Chunk, embed and persist runbooks into PostgreSQL.
    """

    ingestion_start = perf_counter()

    chunks = ingest_runbooks(
        directory
    )

    if not chunks:

        raise RuntimeError(
            "No valid runbook chunks found."
        )

    texts = [
        chunk.page_content
        for chunk in chunks
    ]

    embedding_start = perf_counter()

    embeddings = embed_documents(
        texts
    )

    if len(chunks) != len(embeddings):

        raise RuntimeError(
            "Document and embedding counts do not match."
        )

    if any(
        len(embedding) != EMBEDDING_DIMENSION
        for embedding in embeddings
    ):

        raise ValueError(
            "Unexpected document embedding dimension."
        )

    logger.info(
        "Document embeddings generated "
        "chunk_count=%d duration_ms=%.2f",
        len(chunks),
        (perf_counter() - embedding_start) * 1000,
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

    logger.info(
        "Runbook ingestion completed "
        "chunk_count=%d duration_ms=%.2f",
        len(chunks),
        (perf_counter() - ingestion_start) * 1000,
    )

    return len(chunks)


# =========================================================
# 6. Optimised RAG Retrieval
# =========================================================

def search_runbook_chunks(
    query: str,
    service: str,
    environment: str = "production",
    k: int = 3,
):
    """
    Search persisted runbook chunks using cosine similarity.

    Optimisations:
    - Query embedding cache
    - Metadata filtering
    - Top-K retrieval
    - Separate embedding and database timings
    """

    retrieval_start = perf_counter()

    # -----------------------------------------------------
    # Input validation
    # -----------------------------------------------------

    if not query.strip():

        raise ValueError(
            "Search query cannot be empty."
        )

    if k < 1:

        raise ValueError(
            "Top-K must be greater than zero."
        )

    # -----------------------------------------------------
    # Cached query embedding
    # -----------------------------------------------------

    embedding_start = perf_counter()

    query_embedding = get_cached_embedding(
        query
    )

    embedding_duration_ms = (
        perf_counter() - embedding_start
    ) * 1000

    vector = Vector(
        query_embedding
    )

    # -----------------------------------------------------
    # Metadata-aware vector search
    # -----------------------------------------------------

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

    # -----------------------------------------------------
    # Database execution and performance measurement
    # -----------------------------------------------------

    database_start = perf_counter()

    with psycopg.connect(
        get_psycopg_url()
    ) as connection:

        register_vector(
            connection
        )

        with connection.cursor() as cursor:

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

    database_duration_ms = (
        perf_counter() - database_start
    ) * 1000

    total_duration_ms = (
        perf_counter() - retrieval_start
    ) * 1000

    logger.info(
        "RAG retrieval completed "
        "service=%s "
        "environment=%s "
        "top_k=%d "
        "result_count=%d "
        "embedding_ms=%.2f "
        "database_ms=%.2f "
        "total_ms=%.2f",
        service,
        environment,
        k,
        len(rows),
        embedding_duration_ms,
        database_duration_ms,
        total_duration_ms,
    )

    return rows


# =========================================================
# 7. Amazon S3 Document Ingestion
# =========================================================

def ingest_runbooks_from_s3(
    bucket_name: str,
) -> int:

    ingestion_start = perf_counter()

    s3 = boto3.client(
        "s3",
        region_name="eu-north-1",
    )

    prefix = "runbooks/"

    paginator = s3.get_paginator(
        "list_objects_v2"
    )

    with TemporaryDirectory() as temp_dir:

        downloaded_count = 0

        for page in paginator.paginate(
            Bucket=bucket_name,
            Prefix=prefix,
        ):

            for obj in page.get(
                "Contents", []
            ):

                object_key = obj["Key"]

                filename = object_key[len(prefix):]

                if (
                    not filename.endswith(".md")
                    or "/" in filename
                    or "\\" in filename
                    or ":" in filename
                ):
                    continue

                local_path = (
                    Path(temp_dir) / filename
                )

                s3.download_file(
                    bucket_name,
                    object_key,
                    str(local_path),
                )

                downloaded_count += 1

                print(
                    f"Downloaded: {object_key}"
                )

        if downloaded_count == 0:

            raise RuntimeError(
                "No runbooks found in S3."
            )

        print(
            f"Downloaded {downloaded_count} runbooks"
        )

        logger.info(
            "S3 document download completed "
            "document_count=%d duration_ms=%.2f",
            downloaded_count,
            (perf_counter() - ingestion_start) * 1000,
        )

        chunk_count = ingest_runbooks_to_pgvector(
            temp_dir
        )

        logger.info(
            "S3 ingestion completed "
            "chunk_count=%d duration_ms=%.2f",
            chunk_count,
            (perf_counter() - ingestion_start) * 1000,
        )

        return chunk_count
