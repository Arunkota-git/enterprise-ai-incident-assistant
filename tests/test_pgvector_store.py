import psycopg
import pytest

from src.retrieval.pgvector_store import (
    create_runbook_vector_table,
    get_psycopg_url,
)


@pytest.mark.integration
def test_create_runbook_vector_table():

    create_runbook_vector_table()

    with psycopg.connect(
        get_psycopg_url()
    ) as connection:

        with connection.cursor() as cursor:

            cursor.execute(
                """
                SELECT EXISTS (
                    SELECT 1
                    FROM information_schema.tables
                    WHERE table_name = 'runbook_chunks'
                )
                """
            )

            result = cursor.fetchone()

    assert result[0] is True