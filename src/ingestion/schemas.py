from datetime import date

from pydantic import BaseModel


class RunbookMetadata(BaseModel):
    document_id: str
    service: str
    owner: str
    environment: str
    version: str
    classification: str
    last_updated: date