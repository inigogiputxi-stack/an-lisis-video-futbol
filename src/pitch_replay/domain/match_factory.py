
"""Creación de partidos a partir de las plantillas permanentes."""

from copy import deepcopy

from pitch_replay.domain.models import Match
from pitch_replay.domain.template_library import TemplateLibrary


def create_match(
    template_library: TemplateLibrary,
    match_id: str,
    home_team_id: str,
    away_team_id: str,
    competition: str | None = None,
    matchday: str | None = None,
    date: str | None = None,
    kickoff_time: str | None = None,
    venue: str | None = None,
    referee: str | None = None,
    assistant_referees: list[str] | None = None,
) -> Match:
    """
    Crea un partido utilizando copias independientes de las plantillas.

    Los cambios posteriores en las plantillas permanentes no modificarán
    los equipos, jugadores, entrenadores ni cuerpos técnicos del partido.
    """

    if not match_id or not match_id.strip():
        raise ValueError("El partido necesita un identificador.")

    if home_team_id == away_team_id:
        raise ValueError("Los dos equipos deben ser diferentes.")

    # Recuperar los equipos de la biblioteca permanente.
    home_template = template_library.get_team(home_team_id)
    away_template = template_library.get_team(away_team_id)

    # Crear copias independientes de ambas plantillas.
    home_snapshot = deepcopy(home_template)
    away_snapshot = deepcopy(away_template)

    # Crear el partido con sus datos iniciales.
    return Match(
        id=match_id,
        home_team=home_snapshot,
        away_team=away_snapshot,
        competition=competition,
        matchday=matchday,
        date=date,
        kickoff_time=kickoff_time,
        venue=venue,
        referee=referee,
        assistant_referees=list(assistant_referees or []),
    )
