
"""Gestión de eventos del acta de un partido."""

from copy import deepcopy

from pitch_replay.domain.match_lifecycle import ensure_match_editable
from pitch_replay.domain.match_score import recalculate_match_score
from pitch_replay.domain.models import Lineup, LineupPosition, Match, MatchEvent


ACTIVE_REVIEW_STATUSES = ("confirmed", "corrected")


def _get_team(match: Match, team_id: str):
    """Obtiene el equipo participante indicado."""

    if team_id == match.home_team.id:
        return match.home_team

    if team_id == match.away_team.id:
        return match.away_team

    raise ValueError("El equipo no participa en este partido.")


def _get_current_lineup(match: Match, team_id: str) -> Lineup | None:
    """Devuelve la alineación actual de un equipo."""

    if team_id == match.home_team.id:
        return match.home_lineup

    if team_id == match.away_team.id:
        return match.away_lineup

    raise ValueError("El equipo no participa en este partido.")


def _get_initial_lineup(match: Match, team_id: str) -> Lineup | None:
    """Devuelve la alineación inicial de un equipo."""

    if team_id == match.home_team.id:
        return match.home_initial_lineup

    if team_id == match.away_team.id:
        return match.away_initial_lineup

    raise ValueError("El equipo no participa en este partido.")


def _set_current_lineup(
    match: Match,
    team_id: str,
    lineup: Lineup | None,
) -> None:
    """Actualiza la alineación actual de un equipo."""

    if team_id == match.home_team.id:
        match.home_lineup = lineup
        return

    if team_id == match.away_team.id:
        match.away_lineup = lineup
        return

    raise ValueError("El equipo no participa en este partido.")


def _set_initial_lineup(
    match: Match,
    team_id: str,
    lineup: Lineup | None,
) -> None:
    """Actualiza la copia de la alineación inicial."""

    if team_id == match.home_team.id:
        match.home_initial_lineup = lineup
        return

    if team_id == match.away_team.id:
        match.away_initial_lineup = lineup
        return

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


def _is_active_substitution(event: MatchEvent) -> bool:
    """Indica si una sustitución ya debe aplicarse a la alineación."""

    return (
        event.event_type == "substitution"
        and event.review_status in ACTIVE_REVIEW_STATUSES
    )


def _substitution_sort_key(event: MatchEvent) -> tuple:
    """Orden cronológico estable de las sustituciones."""

    return (
        event.video_time_s,
        event.official_minute,
        event.id,
    )


def _apply_substitution(
    lineup: Lineup,
    event: MatchEvent,
) -> Lineup:
    """Aplica una sustitución a una copia de la alineación."""

    outgoing_id = event.player_id
    incoming_id = event.related_player_id

    if outgoing_id is None or incoming_id is None:
        raise ValueError(
            "La sustitución necesita identificar a los dos jugadores."
        )

    starter_positions = [
        position
        for position in lineup.starters
        if position.player_id == outgoing_id
    ]

    if len(starter_positions) != 1:
        raise ValueError(
            "No se puede aplicar la sustitución: el jugador que sale "
            "no está entre los titulares en ese momento."
        )

    if incoming_id not in lineup.substitutes:
        raise ValueError(
            "No se puede aplicar la sustitución: el jugador que entra "
            "no está entre los suplentes en ese momento."
        )

    outgoing_position = starter_positions[0]

    new_starters = [
        LineupPosition(
            player_id=incoming_id,
            x=position.x,
            y=position.y,
        )
        if position.player_id == outgoing_id
        else deepcopy(position)
        for position in lineup.starters
    ]

    new_substitutes = [
        player_id
        for player_id in lineup.substitutes
        if player_id != incoming_id
    ]
    new_substitutes.append(outgoing_id)

    return Lineup(
        team_id=lineup.team_id,
        formation=lineup.formation,
        starters=new_starters,
        substitutes=new_substitutes,
    )


def _rebuild_team_lineup(
    match: Match,
    team_id: str,
    *,
    allow_initial_capture: bool = False,
    baseline_event_id: str | None = None,
    require_initial: bool = False,
) -> None:
    """Reconstruye la alineación desde la inicial y sus sustituciones."""

    current_lineup = _get_current_lineup(match, team_id)
    initial_lineup = _get_initial_lineup(match, team_id)

    active_events = sorted(
        [
            event
            for event in match.events
            if event.team_id == team_id
            and _is_active_substitution(event)
        ],
        key=_substitution_sort_key,
    )

    if initial_lineup is None:
        if current_lineup is None:
            # Compatibilidad con partidos antiguos sin alineación.
            return

        if not active_events:
            if require_initial:
                raise ValueError(
                    "No se puede reconstruir la alineación con seguridad: "
                    "el partido no conserva la alineación inicial."
                )
            return

        previous_active_events = [
            event
            for event in active_events
            if event.id != baseline_event_id
        ]

        if not allow_initial_capture or previous_active_events:
            raise ValueError(
                "No se puede reconstruir la alineación con seguridad: "
                "el partido no conserva la alineación inicial."
            )

        # Solo es seguro capturarla cuando esta es la primera
        # sustitución activa que se registra para el equipo.
        initial_lineup = deepcopy(current_lineup)
        _set_initial_lineup(match, team_id, initial_lineup)

    rebuilt_lineup = deepcopy(initial_lineup)

    for event in active_events:
        rebuilt_lineup = _apply_substitution(rebuilt_lineup, event)

    _set_current_lineup(match, team_id, rebuilt_lineup)


def _synchronize_substitution_lineups(
    match: Match,
    team_options: dict[str, dict],
) -> None:
    """Reconstruye varias alineaciones y revierte cambios si hay errores."""

    snapshots = {}

    for team_id in team_options:
        snapshots[team_id] = (
            deepcopy(_get_current_lineup(match, team_id)),
            deepcopy(_get_initial_lineup(match, team_id)),
        )

    try:
        for team_id, options in team_options.items():
            _rebuild_team_lineup(
                match,
                team_id,
                **options,
            )
    except Exception:
        for team_id, (current, initial) in snapshots.items():
            _set_current_lineup(match, team_id, current)
            _set_initial_lineup(match, team_id, initial)

        raise


def _get_substitution_sync_options(
    previous_event: MatchEvent,
    updated_event: MatchEvent,
) -> dict[str, dict]:
    """Determina qué equipos deben reconstruirse al corregir un evento."""

    options = {}

    previous_active = _is_active_substitution(previous_event)
    updated_active = _is_active_substitution(updated_event)

    if previous_active:
        options[previous_event.team_id] = {
            "require_initial": True,
        }

    if updated_active:
        if updated_event.team_id not in options:
            options[updated_event.team_id] = {
                "allow_initial_capture": not previous_active,
                "baseline_event_id": updated_event.id,
            }
        else:
            options[updated_event.team_id]["require_initial"] = True

    return options


def add_match_event(match: Match, event: MatchEvent) -> MatchEvent:
    """Añade un evento y sincroniza alineaciones y marcador."""

    ensure_match_editable(match)
    _validate_event(match, event)

    if any(existing.id == event.id for existing in match.events):
        raise ValueError("Ya existe un evento con ese identificador.")

    previous_home_score = match.home_score
    previous_away_score = match.away_score

    match.events.append(event)

    try:
        if _is_active_substitution(event):
            _synchronize_substitution_lineups(
                match,
                {
                    event.team_id: {
                        "allow_initial_capture": True,
                        "baseline_event_id": event.id,
                    }
                },
            )

        recalculate_match_score(match)

    except Exception:
        match.events.pop()
        match.home_score = previous_home_score
        match.away_score = previous_away_score
        raise

    return event


def update_match_event(
    match: Match,
    event_id: str,
    updated_event: MatchEvent,
) -> MatchEvent:
    """Corrige un evento y sincroniza alineaciones y marcador."""

    ensure_match_editable(match)

    if updated_event.id != event_id:
        raise ValueError(
            "El identificador del evento no puede modificarse."
        )

    _validate_event(match, updated_event)

    for index, event in enumerate(match.events):
        if event.id != event_id:
            continue

        previous_event = event
        previous_home_score = match.home_score
        previous_away_score = match.away_score

        match.events[index] = updated_event

        try:
            team_options = _get_substitution_sync_options(
                previous_event,
                updated_event,
            )

            if team_options:
                _synchronize_substitution_lineups(
                    match,
                    team_options,
                )

            recalculate_match_score(match)

        except Exception:
            match.events[index] = previous_event
            match.home_score = previous_home_score
            match.away_score = previous_away_score
            raise

        return updated_event

    raise ValueError("No se ha encontrado el evento indicado.")


def remove_match_event(match: Match, event_id: str) -> MatchEvent:
    """Elimina un evento y sincroniza alineaciones y marcador."""

    ensure_match_editable(match)

    for index, event in enumerate(match.events):
        if event.id != event_id:
            continue

        previous_home_score = match.home_score
        previous_away_score = match.away_score

        removed_event = match.events.pop(index)

        try:
            if _is_active_substitution(removed_event):
                _synchronize_substitution_lineups(
                    match,
                    {
                        removed_event.team_id: {
                            "require_initial": True,
                        }
                    },
                )

            recalculate_match_score(match)

        except Exception:
            match.events.insert(index, removed_event)
            match.home_score = previous_home_score
            match.away_score = previous_away_score
            raise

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
