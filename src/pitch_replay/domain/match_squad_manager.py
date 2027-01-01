
"""Gestión de las convocatorias de los partidos."""

from copy import deepcopy

from pitch_replay.domain.match_lifecycle import ensure_match_editable
from pitch_replay.domain.models import Match


def _get_team_and_squad(match: Match, team_id: str):
    """Obtiene el equipo y su convocatoria."""

    if team_id == match.home_team.id:
        return match.home_team, match.home_squad

    if team_id == match.away_team.id:
        return match.away_team, match.away_squad

    raise ValueError("El equipo no participa en este partido.")


def _get_lineup(match: Match, team_id: str):
    """Obtiene la alineación del equipo."""

    if team_id == match.home_team.id:
        return match.home_lineup

    if team_id == match.away_team.id:
        return match.away_lineup

    raise ValueError("El equipo no participa en este partido.")


def _validate_squad(match: Match, team_id: str, player_ids: list[str]):
    """Valida una convocatoria completa."""

    team, _ = _get_team_and_squad(match, team_id)

    if len(player_ids) != len(set(player_ids)):
        raise ValueError("La convocatoria contiene jugadores duplicados.")

    roster = {player.id: player for player in team.players}

    for player_id in player_ids:
        if player_id not in roster:
            raise ValueError(
                "Un jugador convocado no pertenece a la plantilla."
            )

        player = roster[player_id]

        if not player.is_available:
            raise ValueError(
                "No se puede convocar a un jugador no disponible."
            )

        if player.is_injured:
            raise ValueError(
                "No se puede convocar a un jugador lesionado."
            )

        if player.is_suspended:
            raise ValueError(
                "No se puede convocar a un jugador sancionado."
            )


def set_match_squad(
    match: Match,
    team_id: str,
    player_ids: list[str],
) -> list[str]:
    """Establece la convocatoria completa de un equipo."""

    ensure_match_editable(match)

    _, current_squad = _get_team_and_squad(match, team_id)
    _validate_squad(match, team_id, player_ids)

    lineup = _get_lineup(match, team_id)

    if lineup is not None:
        starter_ids = {
            position.player_id for position in lineup.starters
        }
        substitute_ids = set(lineup.substitutes)
        missing_players = (
            starter_ids | substitute_ids
        ) - set(player_ids)

        if missing_players:
            raise ValueError(
                "La convocatoria no puede excluir jugadores "
                "presentes en la alineación."
            )

    saved_squad = list(player_ids)

    if team_id == match.home_team.id:
        match.home_squad = saved_squad
    else:
        match.away_squad = saved_squad

    return list(saved_squad)


def add_player_to_squad(
    match: Match,
    team_id: str,
    player_id: str,
) -> list[str]:
    """Añade un jugador a la convocatoria."""

    ensure_match_editable(match)

    _, current_squad = _get_team_and_squad(match, team_id)

    if player_id in current_squad:
        raise ValueError("El jugador ya está convocado.")

    _validate_squad(match, team_id, [player_id])

    updated_squad = list(current_squad)
    updated_squad.append(player_id)

    if team_id == match.home_team.id:
        match.home_squad = updated_squad
    else:
        match.away_squad = updated_squad

    return list(updated_squad)


def remove_player_from_squad(
    match: Match,
    team_id: str,
    player_id: str,
) -> list[str]:
    """Retira un jugador de la convocatoria."""

    ensure_match_editable(match)

    _, current_squad = _get_team_and_squad(match, team_id)

    if player_id not in current_squad:
        raise ValueError("El jugador no está convocado.")

    lineup = _get_lineup(match, team_id)

    if lineup is not None:
        lineup_player_ids = {
            position.player_id for position in lineup.starters
        } | set(lineup.substitutes)

        if player_id in lineup_player_ids:
            raise ValueError(
                "No se puede retirar a un jugador que aparece "
                "en la alineación."
            )

    updated_squad = [
        current_id
        for current_id in current_squad
        if current_id != player_id
    ]

    if team_id == match.home_team.id:
        match.home_squad = updated_squad
    else:
        match.away_squad = updated_squad

    return list(updated_squad)


def get_match_squad(
    match: Match,
    team_id: str,
) -> list[str]:
    """Devuelve una copia de la convocatoria."""

    _, squad = _get_team_and_squad(match, team_id)
    return list(squad)


def get_match_squad_players(
    match: Match,
    team_id: str,
):
    """Devuelve los jugadores convocados en el orden registrado."""

    team, squad = _get_team_and_squad(match, team_id)

    players_by_id = {
        player.id: player
        for player in team.players
    }

    return [
        deepcopy(players_by_id[player_id])
        for player_id in squad
        if player_id in players_by_id
    ]
