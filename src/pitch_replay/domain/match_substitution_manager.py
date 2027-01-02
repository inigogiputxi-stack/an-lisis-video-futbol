
"""Gestión de las sustituciones durante un partido."""

from pitch_replay.domain.match_event_manager import add_match_event
from pitch_replay.domain.match_lineup_manager import get_match_lineup
from pitch_replay.domain.match_lifecycle import ensure_match_editable
from pitch_replay.domain.models import Match, MatchEvent


def perform_substitution(
    match: Match,
    team_id: str,
    outgoing_player_id: str,
    incoming_player_id: str,
    official_minute: int,
    video_time_s: float,
    event_id: str,
    reason: str | None = None,
) -> MatchEvent:
    """
    Registra una sustitución y sincroniza la alineación.

    player_id identifica al jugador que sale.
    related_player_id identifica al jugador que entra.
    reason guarda el motivo del cambio en las notas del evento.

    La alineación actual se reconstruye desde la alineación inicial
    aplicando las sustituciones activas en orden cronológico.
    """

    ensure_match_editable(match)

    if team_id == match.home_team.id:
        squad_ids = set(match.home_squad)
    elif team_id == match.away_team.id:
        squad_ids = set(match.away_squad)
    else:
        raise ValueError("El equipo no participa en este partido.")

    lineup = get_match_lineup(match, team_id)

    if lineup is None:
        raise ValueError(
            "El equipo necesita una alineación para realizar cambios."
        )

    if not outgoing_player_id or not incoming_player_id:
        raise ValueError(
            "Debes identificar al jugador que sale y al que entra."
        )

    if outgoing_player_id == incoming_player_id:
        raise ValueError(
            "El jugador que entra no puede ser el mismo que sale."
        )

    starter_ids = [
        position.player_id for position in lineup.starters
    ]

    if outgoing_player_id not in starter_ids:
        raise ValueError(
            "El jugador que sale debe estar actualmente en el campo."
        )

    if incoming_player_id not in lineup.substitutes:
        raise ValueError(
            "El jugador que entra debe estar entre los suplentes."
        )

    if outgoing_player_id not in squad_ids:
        raise ValueError(
            "El jugador que sale no pertenece a la convocatoria."
        )

    if incoming_player_id not in squad_ids:
        raise ValueError(
            "El jugador que entra no pertenece a la convocatoria."
        )

    team = (
        match.home_team
        if team_id == match.home_team.id
        else match.away_team
    )

    players = {player.id: player for player in team.players}
    incoming_player = players[incoming_player_id]

    if not incoming_player.is_available:
        raise ValueError(
            "No puede entrar un jugador no disponible."
        )

    if incoming_player.is_injured:
        raise ValueError(
            "No puede entrar un jugador lesionado."
        )

    if incoming_player.is_suspended:
        raise ValueError(
            "No puede entrar un jugador sancionado."
        )

    substitution_reason = (
        reason.strip()
        if reason and reason.strip()
        else "Sustitución"
    )

    event = MatchEvent(
        id=event_id,
        event_type="substitution",
        team_id=team_id,
        video_time_s=video_time_s,
        official_minute=official_minute,
        player_id=outgoing_player_id,
        related_player_id=incoming_player_id,
        notes=substitution_reason,
    )

    # El gestor de eventos se encarga de guardar el evento,
    # conservar la alineación inicial y reconstruir la actual.
    add_match_event(match, event)

    return event


def get_substitution_history(
    match: Match,
    team_id: str | None = None,
) -> list[dict[str, object]]:
    """
    Devuelve el historial de sustituciones en orden cronológico.

    Puede devolver los cambios de ambos equipos o filtrar por un equipo.
    Incluye nombres, dorsales, minuto, motivo y estado de revisión.
    """

    if team_id is not None:
        if team_id not in (
            match.home_team.id,
            match.away_team.id,
        ):
            raise ValueError("El equipo no participa en este partido.")

    substitutions = [
        event
        for event in match.events
        if event.event_type == "substitution"
        and (team_id is None or event.team_id == team_id)
    ]

    substitutions.sort(
        key=lambda event: (
            event.video_time_s,
            event.official_minute,
            event.id,
        )
    )

    history = []

    for event in substitutions:
        team = (
            match.home_team
            if event.team_id == match.home_team.id
            else match.away_team
        )

        players = {
            player.id: player
            for player in team.players
        }

        outgoing = players.get(event.player_id)
        incoming = players.get(event.related_player_id)

        history.append(
            {
                "event_id": event.id,
                "team_id": event.team_id,
                "team_name": team.name,
                "official_minute": event.official_minute,
                "video_time_s": event.video_time_s,
                "outgoing_player_id": event.player_id,
                "outgoing_player_name": (
                    outgoing.name if outgoing else event.player_id
                ),
                "outgoing_shirt_number": (
                    outgoing.shirt_number if outgoing else None
                ),
                "incoming_player_id": event.related_player_id,
                "incoming_player_name": (
                    incoming.name
                    if incoming
                    else event.related_player_id
                ),
                "incoming_shirt_number": (
                    incoming.shirt_number if incoming else None
                ),
                "reason": event.notes or "Sin motivo indicado",
                "review_status": event.review_status,
            }
        )

    return history
