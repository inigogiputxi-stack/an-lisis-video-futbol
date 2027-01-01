
"""Gestión de las alineaciones de los partidos."""

from copy import deepcopy

from pitch_replay.domain.formation_layout import (
    create_starters_for_formation,
)
from pitch_replay.domain.match_lifecycle import ensure_match_editable
from pitch_replay.domain.models import Lineup, Match


def _get_team(match: Match, team_id: str):
    """Obtiene el equipo participante."""

    if team_id == match.home_team.id:
        return match.home_team

    if team_id == match.away_team.id:
        return match.away_team

    raise ValueError("El equipo no participa en este partido.")


def _get_squad_ids(match: Match, team_id: str) -> set[str]:
    """Devuelve los identificadores de los jugadores convocados."""

    if team_id == match.home_team.id:
        return set(match.home_squad)

    if team_id == match.away_team.id:
        return set(match.away_squad)

    raise ValueError("El equipo no participa en este partido.")


def _validate_lineup(match: Match, lineup: Lineup) -> None:
    """Valida que la alineación corresponda a plantilla y convocatoria."""

    team = _get_team(match, lineup.team_id)
    roster = {player.id: player for player in team.players}
    squad_ids = _get_squad_ids(match, lineup.team_id)

    starter_ids = [
        position.player_id for position in lineup.starters
    ]
    substitute_ids = lineup.substitutes

    if len(starter_ids) != len(set(starter_ids)):
        raise ValueError("Hay titulares repetidos en la alineación.")

    if len(substitute_ids) != len(set(substitute_ids)):
        raise ValueError("Hay suplentes repetidos en la alineación.")

    if any(player_id not in roster for player_id in starter_ids):
        raise ValueError("Un titular no pertenece a la plantilla.")

    if any(player_id not in roster for player_id in substitute_ids):
        raise ValueError("Un suplente no pertenece a la plantilla.")

    if set(starter_ids) & set(substitute_ids):
        raise ValueError(
            "Un jugador no puede ser titular y suplente a la vez."
        )

    for player_id in starter_ids:
        if player_id not in squad_ids:
            raise ValueError(
                "No se puede seleccionar como titular a un jugador "
                "que no está convocado."
            )

    for player_id in substitute_ids:
        if player_id not in squad_ids:
            raise ValueError(
                "No se puede seleccionar como suplente a un jugador "
                "que no está convocado."
            )

    for player_id in starter_ids:
        player = roster[player_id]

        if not player.is_available:
            raise ValueError(
                "No se puede seleccionar como titular a un jugador "
                "no disponible."
            )

        if player.is_injured:
            raise ValueError(
                "No se puede seleccionar como titular a un jugador "
                "lesionado."
            )

        if player.is_suspended:
            raise ValueError(
                "No se puede seleccionar como titular a un jugador "
                "sancionado."
            )

    for player_id in substitute_ids:
        player = roster[player_id]

        if not player.is_available:
            raise ValueError(
                "No se puede seleccionar como suplente a un jugador "
                "no disponible."
            )

        if player.is_injured:
            raise ValueError(
                "No se puede seleccionar como suplente a un jugador "
                "lesionado."
            )

        if player.is_suspended:
            raise ValueError(
                "No se puede seleccionar como suplente a un jugador "
                "sancionado."
            )


def set_match_lineup(match: Match, lineup: Lineup) -> Lineup:
    """Asigna o sustituye la alineación de un equipo."""

    ensure_match_editable(match)
    _validate_lineup(match, lineup)

    saved_lineup = deepcopy(lineup)

    if lineup.team_id == match.home_team.id:
        match.home_lineup = saved_lineup
    else:
        match.away_lineup = saved_lineup

    return saved_lineup


def set_match_lineup_formation(
    match: Match,
    team_id: str,
    formation: str,
    starter_ids: list[str],
    substitutes: list[str] | None = None,
) -> Lineup:
    """
    Crea una alineación colocando automáticamente a los titulares.

    El orden de starter_ids determina las posiciones:
    portero, defensas, centrocampistas y delanteros.

    Si no se proporciona una nueva lista de suplentes y ya existe
    una alineación, se conservan los suplentes anteriores.
    """

    ensure_match_editable(match)
    _get_team(match, team_id)

    if substitutes is None:
        current_lineup = get_match_lineup(match, team_id)
        substitute_ids = (
            list(current_lineup.substitutes)
            if current_lineup is not None
            else []
        )
    else:
        substitute_ids = list(substitutes)

    starters = create_starters_for_formation(
        formation,
        starter_ids,
    )

    lineup = Lineup(
        team_id=team_id,
        formation=formation.strip(),
        starters=starters,
        substitutes=substitute_ids,
    )

    return set_match_lineup(match, lineup)


def get_match_lineup(match: Match, team_id: str) -> Lineup | None:
    """Devuelve la alineación del equipo indicado."""

    _get_team(match, team_id)

    if team_id == match.home_team.id:
        return match.home_lineup

    return match.away_lineup


def remove_match_lineup(match: Match, team_id: str) -> Lineup:
    """Elimina la alineación de un equipo del partido."""

    ensure_match_editable(match)
    _get_team(match, team_id)

    lineup = get_match_lineup(match, team_id)

    if lineup is None:
        raise ValueError("El equipo todavía no tiene alineación.")

    if team_id == match.home_team.id:
        match.home_lineup = None
    else:
        match.away_lineup = None

    return lineup
