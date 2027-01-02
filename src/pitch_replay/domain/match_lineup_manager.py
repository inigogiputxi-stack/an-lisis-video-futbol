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


def _get_initial_lineup(match: Match, team_id: str) -> Lineup | None:
    """Devuelve la alineación inicial del equipo."""

    if team_id == match.home_team.id:
        return match.home_initial_lineup

    if team_id == match.away_team.id:
        return match.away_initial_lineup

    raise ValueError("El equipo no participa en este partido.")


def _set_initial_lineup(
    match: Match,
    team_id: str,
    lineup: Lineup | None,
) -> None:
    """Guarda una copia independiente de la alineación inicial."""

    saved_lineup = deepcopy(lineup)

    if team_id == match.home_team.id:
        match.home_initial_lineup = saved_lineup
        return

    if team_id == match.away_team.id:
        match.away_initial_lineup = saved_lineup
        return

    raise ValueError("El equipo no participa en este partido.")


def set_match_lineup(match: Match, lineup: Lineup) -> Lineup:
    """Asigna o sustituye la alineación de un equipo."""

    ensure_match_editable(match)
    _validate_lineup(match, lineup)

    # Guardamos la alineación actual antes de sustituirla.
    previous_lineup = get_match_lineup(match, lineup.team_id)

    saved_lineup = deepcopy(lineup)

    if lineup.team_id == match.home_team.id:
        match.home_lineup = saved_lineup
    else:
        match.away_lineup = saved_lineup

    if match.status == "created":
        # Antes del inicio, los cambios de alineación actualizan
        # también la alineación que se considera inicial.
        _set_initial_lineup(
            match,
            lineup.team_id,
            saved_lineup,
        )

    elif _get_initial_lineup(match, lineup.team_id) is None:
        # Compatibilidad con partidos antiguos que todavía no tienen
        # registrada la alineación inicial.
        # Si existe una alineación anterior, la conservamos como inicial.
        if previous_lineup is not None:
            _set_initial_lineup(
                match,
                lineup.team_id,
                previous_lineup,
            )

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
    """Devuelve la alineación actual del equipo indicado."""

    _get_team(match, team_id)

    if team_id == match.home_team.id:
        return match.home_lineup

    return match.away_lineup


def get_match_initial_lineup(
    match: Match,
    team_id: str,
) -> Lineup | None:
    """Devuelve la alineación original del equipo indicado."""

    _get_team(match, team_id)

    return _get_initial_lineup(match, team_id)


def remove_match_lineup(match: Match, team_id: str) -> Lineup:
    """Elimina la alineación actual de un equipo del partido."""

    ensure_match_editable(match)
    _get_team(match, team_id)

    lineup = get_match_lineup(match, team_id)

    if lineup is None:
        raise ValueError("El equipo todavía no tiene alineación.")

    if team_id == match.home_team.id:
        match.home_lineup = None
    else:
        match.away_lineup = None

    if match.status == "created":
        # Si todavía no ha empezado el partido, al eliminar la
        # alineación actual también eliminamos su copia inicial.
        _set_initial_lineup(match, team_id, None)

    return lineup
