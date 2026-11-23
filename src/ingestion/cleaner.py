
import re

from langchain_core.documents import Document


def clean_runbook(
    document: Document,
) -> Document:
    """
    Clean runbook text before chunking.

    The goal is to remove unnecessary formatting noise
    while preserving useful headings and content.
    """

    content = document.page_content

    # Normalise Windows/Mac line endings
    content = content.replace(
        "\r\n",
        "\n",
    )

    content = content.replace(
        "\r",
        "\n",
    )

    # Remove trailing spaces
    lines = [
        line.rstrip()
        for line in content.splitlines()
    ]

    content = "\n".join(lines)

    # Reduce excessive blank lines
    content = re.sub(
        r"\n{3,}",
        "\n\n",
        content,
    )

    # Remove leading/trailing whitespace
    content = content.strip()

    return Document(
        page_content=content,
        metadata=document.metadata.copy(),
    )