"""Gestión de sustituciones durante un partido."""

from pitch_replay.domain.models import Match, MatchEvent


def create_substitution_event(
    match: Match,
    team_id: str,
    player_out_id: str,
    player_in_id: str,
    video_time_s: float,
    official_minute: int,
    source: str = "manual",
    confidence: float | None = None,
) -> MatchEvent:
    """Crea un evento de sustitución validando sus participantes.

    player_id identifica al jugador que sale.
    related_player_id identifica al jugador que entra.

    Esta función crea el evento, pero no lo añade automáticamente
    al partido. Esa operación se realizará al confirmar el cambio.
    """

    if team_id == match.home_team.id:
        team = match.home_team
    elif team_id == match.away_team.id:
        team = match.away_team
    else:
        raise ValueError("El equipo indicado no participa en este partido.")

    if player_out_id == player_in_id:
        raise ValueError(
            "El jugador que entra no puede ser el mismo que sale."
        )

    player_ids = {player.id for player in team.players}

    if player_out_id not in player_ids:
        raise ValueError(
            "El jugador que sale no pertenece al equipo indicado."
        )

    if player_in_id not in player_ids:
        raise ValueError(
            "El jugador que entra no pertenece al equipo indicado."
        )

    return MatchEvent(
        id=(
            f"substitution-{team_id}-"
            f"{int(video_time_s * 1000)}"
        ),
        event_type="substitution",
        team_id=team_id,
        video_time_s=video_time_s,
        official_minute=official_minute,
        player_id=player_out_id,
        related_player_id=player_in_id,
        source=source,
        confidence=confidence,
        review_status="pending" if source == "ai" else "confirmed",
    )
