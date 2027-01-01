
"""Cálculo y actualización del marcador de un partido."""

from pitch_replay.domain.match_lifecycle import ensure_match_editable
from pitch_replay.domain.models import Match


VALID_GOAL_STATUSES = ("confirmed", "corrected")


def calculate_match_score(match: Match) -> tuple[int, int]:
    """
    Calcula el resultado a partir de los goles validados del acta.

    Los goles pendientes o rechazados no se contabilizan.
    Los goles en propia puerta se asignan al equipo contrario.

    Devuelve (goles_local, goles_visitante).
    """

    home_score = 0
    away_score = 0

    for event in match.events:
        if event.event_type != "goal":
            continue

        if event.review_status not in VALID_GOAL_STATUSES:
            continue

        credited_team_id = event.team_id

        if event.goal_type == "own_goal":
            if event.team_id == match.home_team.id:
                credited_team_id = match.away_team.id
            else:
                credited_team_id = match.home_team.id

        if credited_team_id == match.home_team.id:
            home_score += 1
        elif credited_team_id == match.away_team.id:
            away_score += 1

    return home_score, away_score


def recalculate_match_score(match: Match) -> tuple[int, int]:
    """
    Recalcula y actualiza el marcador del partido.

    No permite modificar el resultado de un partido archivado.
    """

    ensure_match_editable(match)

    home_score, away_score = calculate_match_score(match)

    match.home_score = home_score
    match.away_score = away_score

    return home_score, away_score
