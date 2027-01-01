

"""Gestión de eventos del acta de un partido."""

from pitch_replay.domain.match_lifecycle import ensure_match_editable
from pitch_replay.domain.match_score import recalculate_match_score
from pitch_replay.domain.models import Match, MatchEvent


def _get_team(match: Match, team_id: str):
    """Obtiene el equipo participante indicado."""

    if team_id == match.home_team.id:
        return match.home_team

    if team_id == match.away_team.id:
        return match.away_team

    raise ValueError("El equipo no participa en este partido.")


def _validate_event(match: Match, event: MatchEvent) -> None:
    """Comprueba que los participantes del evento son válidos."""

    team = _get_team(match, event.team_id)
    player_ids = {player.id for player in team.players}

    if event.player_id is not None:
        if event.player_id not in player_ids:
            raise ValueError(
                "El jugador indicado no pertenece al equipo del evento."
            )

    if event.related_player_id is not None:
        if event.related_player_id not in player_ids:
            raise ValueError(
                "El segundo jugador no pertenece al equipo del evento."
            )

    if event.event_type in (
        "goal",
        "yellow_card",
        "second_yellow",
        "red_card",
    ):
        if event.player_id is None:
            raise ValueError(
                "Este evento necesita identificar al jugador."
            )

    if event.event_type == "substitution":
        if event.player_id is None or event.related_player_id is None:
            raise ValueError(
                "Una sustitución necesita identificar al jugador "
                "que sale y al que entra."
            )

        if event.player_id == event.related_player_id:
            raise ValueError(
                "El jugador que entra no puede ser el mismo que sale."
            )


def add_match_event(match: Match, event: MatchEvent) -> MatchEvent:
    """Añade un evento y actualiza el marcador si corresponde."""

    ensure_match_editable(match)
    _validate_event(match, event)

    if any(existing.id == event.id for existing in match.events):
        raise ValueError("Ya existe un evento con ese identificador.")

    match.events.append(event)
    recalculate_match_score(match)

    return event


def update_match_event(
    match: Match,
    event_id: str,
    updated_event: MatchEvent,
) -> MatchEvent:
    """Corrige un evento y vuelve a calcular el marcador."""

    ensure_match_editable(match)

    if updated_event.id != event_id:
        raise ValueError(
            "El identificador del evento no puede modificarse."
        )

    _validate_event(match, updated_event)

    for index, event in enumerate(match.events):
        if event.id == event_id:
            match.events[index] = updated_event
            recalculate_match_score(match)
            return updated_event

    raise ValueError("No se ha encontrado el evento indicado.")


def remove_match_event(match: Match, event_id: str) -> MatchEvent:
    """Elimina un evento y actualiza el marcador."""

    ensure_match_editable(match)

    for index, event in enumerate(match.events):
        if event.id == event_id:
            removed_event = match.events.pop(index)
            recalculate_match_score(match)
            return removed_event

    raise ValueError("No se ha encontrado el evento indicado.")


def get_match_events(match: Match) -> list[MatchEvent]:
    """Devuelve los eventos ordenados por tiempo de vídeo."""

    return sorted(
        match.events,
        key=lambda event: (
            event.video_time_s,
            event.official_minute,
            event.id,
        ),
    )
