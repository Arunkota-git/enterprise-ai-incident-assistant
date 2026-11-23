from pydantic import BaseModel, Field


class IncidentAnalysis(BaseModel):
    summary: str = Field(
        min_length=1
    )

    severity: str = Field(
        min_length=1
    )

    category: str = Field(
        min_length=1
    )

    recommended_action: str = Field(
        min_length=1
    )

    system_action: str = Field(
        min_length=1
    )