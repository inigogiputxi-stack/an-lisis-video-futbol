# Modelo de acciones individuales

from dataclasses import dataclass
from typing import Literal


ActionCategory = Literal[
    "defensive",
    "pass",
    "duel",
    "offensive",
]

ActionType = Literal[
    "interception",
    "recovery",
    "steal",
    "clearance",
    "defensive_action",
    "pass",
    "cross",
    "aerial_pass",
    "defensive_duel",
    "offensive_duel",
    "aerial_duel",
    "carry",
    "dribble",
    "shot",
    "chance_created",
    "ball_loss",
]

ActionOutcome = Literal[
    "successful",
    "unsuccessful",
    "won",
    "lost",
    "neutral",
]

ActionSource = Literal["ai", "manual"]

ActionReviewStatus = Literal[
    "pending",
    "confirmed",
    "corrected",
    "rejected",
]


ACTION_CATEGORIES = {
    "interception": "defensive",
    "recovery": "defensive",
    "steal": "defensive",
    "clearance": "defensive",
    "defensive_action": "defensive",
    "pass": "pass",
    "cross": "pass",
    "aerial_pass": "pass",
    "defensive_duel": "duel",
    "offensive_duel": "duel",
    "aerial_duel": "duel",
    "carry": "offensive",
    "dribble": "offensive",
    "shot": "offensive",
    "chance_created": "offensive",
    "ball_loss": "offensive",
}


VALID_OUTCOMES = {
    "successful",
    "unsuccessful",
    "won",
    "lost",
    "neutral",
}

VALID_SOURCES = {
    "ai",
    "manual",
}

VALID_REVIEW_STATUSES = {
    "pending",
    "confirmed",
    "corrected",
    "rejected",
}


@dataclass
class PlayerAction:
    id: str
    match_id: str
    team_id: str
    player_id: str

    action_type: ActionType
    video_time_s: float
    official_minute: int

    outcome: ActionOutcome = "neutral"
    source: ActionSource = "manual"
    confidence: float | None = None

    review_status: ActionReviewStatus = "confirmed"

    related_player_id: str | None = None
    notes: str | None = None

    def __post_init__(self):
        if not self.id:
            raise ValueError(
                "La accion necesita un identificador."
            )

        if not self.match_id:
            raise ValueError(
                "La accion necesita un partido."
            )

        if not self.team_id or not self.player_id:
            raise ValueError(
                "La accion necesita equipo y jugador."
            )

        if self.action_type not in ACTION_CATEGORIES:
            raise ValueError(
                "Tipo de accion no valido."
            )

        if self.outcome not in VALID_OUTCOMES:
            raise ValueError(
                "Resultado de la accion no valido."
            )

        if self.source not in VALID_SOURCES:
            raise ValueError(
                "Origen de la accion no valido."
            )

        if self.review_status not in VALID_REVIEW_STATUSES:
            raise ValueError(
                "Estado de revision de la accion no valido."
            )

        if self.video_time_s < 0:
            raise ValueError(
                "El tiempo del video no puede ser negativo."
            )

        if self.official_minute < 0:
            raise ValueError(
                "El minuto oficial no puede ser negativo."
            )

        if self.confidence is not None:
            if not 0 <= self.confidence <= 1:
                raise ValueError(
                    "La confianza debe estar entre 0 y 1."
                )

        if (
            self.source == "ai"
            and self.review_status == "confirmed"
        ):
            raise ValueError(
                "Una accion de IA debe revisarse antes de confirmarse."
            )

    @property
    def category(self) -> str:
        return ACTION_CATEGORIES[self.action_type]
