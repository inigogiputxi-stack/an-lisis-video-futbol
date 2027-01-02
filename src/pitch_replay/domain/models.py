
"""Modelos principales del dominio de PitchReplay IA."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Literal

if TYPE_CHECKING:
    from pitch_replay.domain.identity import TrackIdentityAssignment


EventType = Literal[
    "goal",
    "yellow_card",
    "second_yellow",
    "red_card",
    "substitution",
    "other",
]

GoalType = Literal[
    "open_play",
    "penalty",
    "direct_free_kick",
    "set_piece",
    "own_goal",
]

EventSource = Literal["ai", "manual"]

ReviewStatus = Literal[
    "pending",
    "confirmed",
    "corrected",
    "rejected",
]

MatchStatus = Literal[
    "created",
    "in_progress",
    "completed",
    "archived",
]


@dataclass
class Player:
    id: str
    name: str
    shirt_number: int
    position: str | None = None
    is_available: bool = True
    is_injured: bool = False
    is_suspended: bool = False

    def __post_init__(self):
        if not self.id:
            raise ValueError("El jugador necesita un identificador.")

        if not self.name.strip():
            raise ValueError("El jugador necesita un nombre.")

        if not 1 <= self.shirt_number <= 99:
            raise ValueError("El dorsal debe estar entre 1 y 99.")


@dataclass
class StaffMember:
    id: str
    name: str
    role: str

    def __post_init__(self):
        if not self.id:
            raise ValueError("El miembro del cuerpo tecnico necesita ID.")

        if not self.name.strip():
            raise ValueError("El miembro del cuerpo tecnico necesita nombre.")

        if not self.role.strip():
            raise ValueError("El miembro del cuerpo tecnico necesita cargo.")


@dataclass
class Team:
    id: str
    name: str
    players: list[Player] = field(default_factory=list)
    coach: str | None = None
    colour: str | None = None
    staff: list[StaffMember] = field(default_factory=list)

    def __post_init__(self):
        if not self.id:
            raise ValueError("El equipo necesita un identificador.")

        if not self.name.strip():
            raise ValueError("El equipo necesita un nombre.")

        player_ids = [player.id for player in self.players]

        if len(player_ids) != len(set(player_ids)):
            raise ValueError("Hay jugadores con identificadores repetidos.")

        shirt_numbers = [
            player.shirt_number for player in self.players
        ]

        if len(shirt_numbers) != len(set(shirt_numbers)):
            raise ValueError("Hay jugadores con dorsales repetidos.")

        staff_ids = [member.id for member in self.staff]

        if len(staff_ids) != len(set(staff_ids)):
            raise ValueError(
                "Hay miembros del cuerpo tecnico con ID repetido."
            )


@dataclass
class LineupPosition:
    player_id: str
    x: float
    y: float

    def __post_init__(self):
        if not self.player_id:
            raise ValueError("La posicion necesita un jugador.")

        if not 0 <= self.x <= 1 or not 0 <= self.y <= 1:
            raise ValueError(
                "Las coordenadas tacticas deben estar entre 0 y 1."
            )


@dataclass
class Lineup:
    team_id: str
    formation: str
    starters: list[LineupPosition] = field(default_factory=list)
    substitutes: list[str] = field(default_factory=list)

    def __post_init__(self):
        if not self.team_id:
            raise ValueError("La alineacion necesita un equipo.")

        if not self.formation.strip():
            raise ValueError("La alineacion necesita un sistema tactico.")

        if len(self.starters) > 11:
            raise ValueError(
                "Una alineacion no puede tener mas de 11 titulares."
            )


@dataclass
class MatchEvent:
    id: str
    event_type: EventType
    team_id: str
    video_time_s: float
    official_minute: int

    player_id: str | None = None
    related_player_id: str | None = None
    goal_type: GoalType | None = None

    source: EventSource = "manual"
    confidence: float | None = None
    review_status: ReviewStatus = "confirmed"

    notes: str | None = None

    def __post_init__(self):
        if not self.id:
            raise ValueError("El evento necesita un identificador.")

        if not self.team_id:
            raise ValueError("El evento necesita un equipo.")

        if self.video_time_s < 0:
            raise ValueError("El tiempo del video no puede ser negativo.")

        if self.official_minute < 0:
            raise ValueError("El minuto oficial no puede ser negativo.")

        if self.confidence is not None:
            if not 0 <= self.confidence <= 1:
                raise ValueError(
                    "La confianza debe estar entre 0 y 1."
                )

        if self.event_type == "goal" and self.goal_type is None:
            raise ValueError("Un gol necesita indicar su tipo.")


@dataclass
class Match:
    id: str
    home_team: Team
    away_team: Team

    home_squad: list[str] = field(default_factory=list)
    away_squad: list[str] = field(default_factory=list)

    competition: str | None = None
    matchday: str | None = None
    date: str | None = None
    kickoff_time: str | None = None
    venue: str | None = None

    referee: str | None = None
    assistant_referees: list[str] = field(default_factory=list)

    home_lineup: Lineup | None = None
    away_lineup: Lineup | None = None

    home_score: int = 0
    away_score: int = 0

    events: list[MatchEvent] = field(default_factory=list)
    status: MatchStatus = "created"

    # Alineaciones originales al inicio del partido.
    # No deben modificarse cuando se realizan sustituciones.
    home_initial_lineup: Lineup | None = None
    away_initial_lineup: Lineup | None = None

    # Asociaciones entre trayectorias del vídeo y jugadores reales.
    identity_assignments: list[TrackIdentityAssignment] = field(
        default_factory=list
    )

    def __post_init__(self):
        if self.status not in (
            "created",
            "in_progress",
            "completed",
            "archived",
        ):
            raise ValueError("El estado del partido no es válido.")

        if not self.id:
            raise ValueError("El partido necesita un identificador.")

        if self.home_team.id == self.away_team.id:
            raise ValueError("Los dos equipos deben ser diferentes.")

        if self.home_score < 0 or self.away_score < 0:
            raise ValueError("El resultado no puede ser negativo.")

        if self.home_lineup is not None:
            if self.home_lineup.team_id != self.home_team.id:
                raise ValueError(
                    "La alineacion local debe pertenecer al equipo local."
                )

        if self.away_lineup is not None:
            if self.away_lineup.team_id != self.away_team.id:
                raise ValueError(
                    "La alineacion visitante debe pertenecer "
                    "al equipo visitante."
                )

        if self.home_initial_lineup is not None:
            if self.home_initial_lineup.team_id != self.home_team.id:
                raise ValueError(
                    "La alineacion inicial local debe pertenecer "
                    "al equipo local."
                )

        if self.away_initial_lineup is not None:
            if self.away_initial_lineup.team_id != self.away_team.id:
                raise ValueError(
                    "La alineacion inicial visitante debe pertenecer "
                    "al equipo visitante."
                )

        participating_team_ids = {
            self.home_team.id,
            self.away_team.id,
        }

        for event in self.events:
            if event.team_id not in participating_team_ids:
                raise ValueError(
                    "Un evento pertenece a un equipo que no participa "
                    "en este partido."
                )
