from langchain_core.documents import Document


ALLOWED_ENVIRONMENTS = {
    "production",
    "uat",
    "test",
    "development",
}

ALLOWED_CLASSIFICATIONS = {
    "Public",
    "Internal",
    "Confidential",
}


def validate_runbook(
    document: Document,
) -> None:
    """
    Validate a runbook before it enters the
    downstream RAG ingestion pipeline.
    """

    if not document.page_content.strip():
        raise ValueError(
            "Runbook content cannot be empty"
        )

    service = document.metadata.get(
        "service"
    )

    if not service:
        raise ValueError(
            "Runbook must contain a service"
        )

    environment = document.metadata.get(
        "environment"
    )

    if environment not in ALLOWED_ENVIRONMENTS:
        raise ValueError(
            f"Invalid environment: {environment}"
        )

    classification = document.metadata.get(
        "classification"
    )

    if classification not in ALLOWED_CLASSIFICATIONS:
        raise ValueError(
            f"Invalid classification: {classification}"
        )