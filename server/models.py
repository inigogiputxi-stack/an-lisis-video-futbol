"""Modelos de datos de PitchReplay."""

from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class ProjectModel(BaseModel):
    """Estructura común de un proyecto PitchReplay."""

    model_config = ConfigDict(extra="allow")

    id: str
    schemaVersion: int = 1

    name: str
    team: str = ""
    opponent: str = ""
    date: str = ""
    competition: str = ""
    notes: str = ""

    createdAt: str = ""
    updatedAt: str = ""

    match: dict[str, Any] = Field(default_factory=dict)

    players: list[dict[str, Any]] = Field(
        default_factory=list
    )

    video: dict[str, Any] = Field(
        default_factory=dict
    )

    analysis: dict[str, Any] = Field(
        default_factory=dict
    )

    sync: dict[str, Any] = Field(
        default_factory=dict
    )
