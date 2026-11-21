import psycopg
import pytest

from src.config import DATABASE_URL


@pytest.mark.integration
def test_database_connection():

    connection_url = DATABASE_URL.replace(
        "postgresql+psycopg://",
        "postgresql://",
    )

    with psycopg.connect(connection_url) as connection:

        with connection.cursor() as cursor:

            cursor.execute(
                "SELECT 1"
            )

            result = cursor.fetchone()

    assert result[0] == 1