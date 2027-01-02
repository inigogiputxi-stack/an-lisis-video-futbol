
"""Asociación entre trayectorias detectadas y jugadores reales."""

from dataclasses import dataclass
import math
from typing import Literal, Sequence

from pitch_replay.domain.models import Match
from pitch_replay.domain.participation import calculate_participation


IdentitySource = Literal["ai", "manual"]
IdentityReviewStatus = Literal[
    "pending", "confirmed", "corrected", "rejected"
]


@dataclass
class TrackIdentityAssignment:
    """Relaciona una trayectoria del vídeo con un jugador."""

    id: str
    track_id: int
    team_id: str
    player_id: str
    start_s: float
    end_s: float | None = None
    source: IdentitySource = "manual"
    confidence: float | None = None
    review_status: IdentityReviewStatus = "pending"

    def __post_init__(self):
        if not isinstance(self.id, str) or not self.id.strip():
            raise ValueError("La asociación necesita un identificador.")

        if (
            not isinstance(self.track_id, int)
            or isinstance(self.track_id, bool)
            or self.track_id < 0
        ):
            raise ValueError("El track_id debe ser un entero no negativo.")

        if not isinstance(self.team_id, str) or not self.team_id.strip():
            raise ValueError("La asociación necesita un equipo.")

        if not isinstance(self.player_id, str) or not self.player_id.strip():
            raise ValueError("La asociación necesita un jugador.")

        if (
            not isinstance(self.start_s, (int, float))
            or isinstance(self.start_s, bool)
            or not math.isfinite(self.start_s)
            or self.start_s < 0
        ):
            raise ValueError("El inicio debe ser un tiempo válido no negativo.")

        if self.end_s is not None:
            if (
                not isinstance(self.end_s, (int, float))
                or isinstance(self.end_s, bool)
                or not math.isfinite(self.end_s)
                or self.end_s <= self.start_s
            ):
                raise ValueError("El final debe ser posterior al inicio.")

        if self.source not in ("ai", "manual"):
            raise ValueError("El origen debe ser ai o manual.")

        if self.review_status not in (
            "pending", "confirmed", "corrected", "rejected"
        ):
            raise ValueError("El estado de revisión no es válido.")

        if self.confidence is not None:
            if (
                not isinstance(self.confidence, (int, float))
                or isinstance(self.confidence, bool)
                or not math.isfinite(self.confidence)
                or not 0 <= self.confidence <= 1
            ):
                raise ValueError("La confianza debe estar entre 0 y 1.")

        if self.source == "ai" and self.review_status == "confirmed":
            raise ValueError(
                "Una asociación de IA debe revisarse antes de confirmarse."
            )


def validate_identity_assignment(
    match: Match,
    assignment: TrackIdentityAssignment,
    match_duration_s: float,
) -> None:
    """Comprueba equipo, jugador y participación durante todo el intervalo."""

    if (
        not isinstance(match_duration_s, (int, float))
        or isinstance(match_duration_s, bool)
        or not math.isfinite(match_duration_s)
        or match_duration_s <= 0
    ):
        raise ValueError("La duración del partido no es válida.")

    if assignment.start_s >= match_duration_s:
        raise ValueError("El inicio de la asociación queda fuera del partido.")

    if assignment.end_s is not None and assignment.end_s > match_duration_s:
        raise ValueError("El final de la asociación queda fuera del partido.")

    if assignment.team_id == match.home_team.id:
        team = match.home_team
    elif assignment.team_id == match.away_team.id:
        team = match.away_team
    else:
        raise ValueError("El equipo no participa en este partido.")

    player_ids = {player.id for player in team.players}
    if assignment.player_id not in player_ids:
        raise ValueError(
            "El jugador no pertenece al equipo indicado en la asociación."
        )

    participation = calculate_participation(
        match, assignment.team_id, float(match_duration_s)
    )
    player_intervals = participation.get(assignment.player_id, [])

    if not player_intervals:
        raise ValueError("El jugador no tiene participación en este partido.")

    assignment_end = (
        float(assignment.end_s)
        if assignment.end_s is not None
        else float(match_duration_s)
    )

    fits_participation = any(
        assignment.start_s >= interval.start_s
        and assignment_end <= interval.end_s
        for interval in player_intervals
    )

    if not fits_participation:
        raise ValueError(
            "La asociación queda fuera del intervalo de participación "
            "del jugador o atraviesa una sustitución."
        )


def validate_identity_assignments(
    match: Match,
    assignments: Sequence[TrackIdentityAssignment],
    match_duration_s: float,
) -> None:
    """Valida las asociaciones y evita identidades simultáneas incompatibles."""

    ids = [assignment.id for assignment in assignments]
    if len(ids) != len(set(ids)):
        raise ValueError("Hay identificadores de asociación duplicados.")

    for assignment in assignments:
        validate_identity_assignment(match, assignment, match_duration_s)

    active = [
        assignment
        for assignment in assignments
        if assignment.review_status != "rejected"
    ]

    def interval_end(assignment):
        return (
            float(assignment.end_s)
            if assignment.end_s is not None
            else float(match_duration_s)
        )

    def overlaps(first, second):
        return (
            first.start_s < interval_end(second)
            and second.start_s < interval_end(first)
        )

    for index, first in enumerate(active):
        for second in active[index + 1:]:
            if not overlaps(first, second):
                continue

            if first.track_id == second.track_id:
                if (
                    first.team_id == second.team_id
                    and first.player_id == second.player_id
                ):
                    raise ValueError(
                        "Hay asociaciones solapadas para la misma trayectoria."
                    )

                raise ValueError(
                    "La misma trayectoria está asignada a dos jugadores."
                )

            if (
                first.team_id == second.team_id
                and first.player_id == second.player_id
            ):
                raise ValueError(
                    "Un jugador no puede tener dos trayectorias simultáneas."
                )
,
    Team,
)


def create_match():
    home = Team(
        id="home",
        name="Equipo local",
        players=[
            Player(id="p1", name="Jugador 1", shirt_number=1),
            Player(id="p2", name="Jugador 2", shirt_number=2),
            Player(id="p4", name="Jugador 4", shirt_number=4),
        ],
    )

    away = Team(
        id="away",
        name="Equipo visitante",
        players=[
            Player(id="p3", name="Jugador 3", shirt_number=3),
        ],
    )

    home_lineup = Lineup(
        team_id="home",
        formation="2-1",
        starters=[
            LineupPosition("p1", 0.2, 0.5),
            LineupPosition("p2", 0.5, 0.5),
        ],
        substitutes=["p4"],
    )

    away_lineup = Lineup(
        team_id="away",
        formation="1",
        starters=[
            LineupPosition("p3", 0.5, 0.5),
        ],
    )

    return Match(
        id="match-001",
        home_team=home,
        away_team=away,
        home_lineup=home_lineup,
        away_lineup=away_lineup,
        home_initial_lineup=home_lineup,
        away_initial_lineup=away_lineup,
    )


def assignment(
    identity_id,
    track_id,
    player_id,
    start_s,
    end_s,
    team_id="home",
    status="pending",
):
    return TrackIdentityAssignment(
        id=identity_id,
        track_id=track_id,
        team_id=team_id,
        player_id=player_id,
        start_s=start_s,
        end_s=end_s,
        review_status=status,
    )


def validate(assignments):
    validate_identity_assignments(
        create_match(),
        assignments,
        match_duration_s=5400.0,
    )


def test_rejects_same_track_assigned_to_two_players():
    first = assignment("id-1", 10, "p1", 100, 300)
    second = assignment("id-2", 10, "p2", 200, 400)

    with pytest.raises(ValueError, match="misma trayectoria"):
        validate([first, second])


def test_rejects_same_track_assigned_to_players_from_different_teams():
    first = assignment("id-1", 10, "p1", 100, 300)
    second = assignment(
        "id-2", 10, "p3", 200, 400, team_id="away"
    )

    with pytest.raises(ValueError, match="misma trayectoria"):
        validate([first, second])


def test_rejects_two_simultaneous_tracks_for_same_player():
    first = assignment("id-1", 10, "p1", 100, 300)
    second = assignment("id-2", 11, "p1", 200, 400)

    with pytest.raises(ValueError, match="dos trayectorias"):
        validate([first, second])


def test_rejects_overlapping_duplicate_assignment():
    first = assignment("id-1", 10, "p1", 100, 300)
    second = assignment("id-2", 10, "p1", 200, 400)

    with pytest.raises(ValueError, match="asociaciones solapadas"):
        validate([first, second])


def test_accepts_different_tracks_for_same_player_at_different_times():
    first = assignment("id-1", 10, "p1", 100, 200)
    second = assignment("id-2", 11, "p1", 200, 400)

    validate([first, second])


def test_accepts_same_track_reassigned_after_previous_interval():
    first = assignment("id-1", 10, "p1", 100, 200)
    second = assignment("id-2", 10, "p2", 200, 400)

    validate([first, second])


def test_accepts_same_player_with_new_track_after_previous_interval():
    first = assignment("id-1", 10, "p1", 100, 200)
    second = assignment("id-2", 11, "p1", 200, 400)

    validate([first, second])


def test_rejected_assignment_does_not_block_another_identity():
    rejected = assignment(
        "id-1", 10, "p1", 100, 300, status="rejected"
    )
    accepted = assignment(
        "id-2", 10, "p2", 200, 400
    )

    validate([rejected, accepted])


def test_rejects_duplicate_assignment_ids():
    first = assignment("same-id", 10, "p1", 100, 200)
    second = assignment("same-id", 11, "p2", 300, 400)

    with pytest.raises(ValueError, match="identificadores"):
        validate([first, second])
