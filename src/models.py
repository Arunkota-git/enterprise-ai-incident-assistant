from typing import Literal

from pydantic import BaseModel, Field


class IncidentRequest(BaseModel):
    incident: str = Field(
        min_length=10,
        description="Incident description to analyse"
    )


class IncidentAnalysis(BaseModel):
    summary: str = Field(
        description="Short summary of the incident"
    )

    severity: Literal[
        "Low",
        "Medium",
        "High",
        "Critical",
    ]

    category: str = Field(
        description="Technical category of the incident"
    )

    recommended_action: str = Field(
        description="Recommended immediate action"
    )