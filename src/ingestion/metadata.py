from langchain_core.documents import Document

from src.ingestion.schemas import RunbookMetadata


METADATA_FIELDS = {
    "Document ID": "document_id",
    "Service": "service",
    "Owner": "owner",
    "Environment": "environment",
    "Version": "version",
    "Classification": "classification",
    "Last Updated": "last_updated",
}


def extract_runbook_metadata(
    document: Document,
) -> Document:
    """
    Extract structured metadata from the header
    section of a runbook document.
    """

    extracted_metadata = {}

    lines = document.page_content.splitlines()

    for line in lines:

        line = line.strip()

        for source_field, target_field in METADATA_FIELDS.items():

            prefix = f"{source_field}:"

            if line.startswith(prefix):

                value = line[len(prefix):].strip()

                extracted_metadata[target_field] = value

    validated_metadata = RunbookMetadata(
        **extracted_metadata
    )

    document.metadata.update(
        validated_metadata.model_dump(
            mode="json"
        )
    )

    return document