"""Cálculo de la participación de los jugadores durante un partido."""

from dataclasses import dataclass

from pitch_replay.domain.models import Match


@dataclass
class ParticipationInterval:
    """Intervalo de tiempo durante el que participa un jugador."""

    player_id: str
    start_s: float
    end_s: float

    @property
    def duration_s(self) -> float:
        return self.end_s - self.start_s


def calculate_participation(
    match: Match,
    team_id: str,
    match_duration_s: float,
) -> dict[str, list[ParticipationInterval]]:
    """
    Calcula los minutos de participación de cada jugador.

    Utiliza la alineación inicial como punto de partida y aplica
    las sustituciones confirmadas o corregidas cronológicamente.

    Si un partido antiguo no tiene alineación inicial guardada,
    utiliza su alineación actual como alternativa compatible.
    """

    if match_duration_s <= 0:
        raise ValueError("Duración de partido no válida")

    if team_id == match.home_team.id:
        team = match.home_team
        lineup = (
            match.home_initial_lineup
            if match.home_initial_lineup is not None
            else match.home_lineup
        )

    elif team_id == match.away_team.id:
        team = match.away_team
        lineup = (
            match.away_initial_lineup
            if match.away_initial_lineup is not None
            else match.away_lineup
        )

    else:
        raise ValueError("Equipo desconocido")

    if lineup is None:
        raise ValueError("El equipo no tiene alineación inicial")

    roster_ids = {player.id for player in team.players}

    starter_ids = [
        position.player_id
        for position in lineup.starters
    ]

    substitute_ids = list(lineup.substitutes)

    if len(starter_ids) != len(set(starter_ids)):
        raise ValueError("Hay titulares repetidos")

    if len(substitute_ids) != len(set(substitute_ids)):
        raise ValueError("Hay suplentes repetidos")

    if any(player_id not in roster_ids for player_id in starter_ids):
        raise ValueError("Titular ajeno al equipo")

    if any(player_id not in roster_ids for player_id in substitute_ids):
        raise ValueError("Suplente ajeno al equipo")

    if set(starter_ids) & set(substitute_ids):
        raise ValueError("Titular y suplente duplicado")

    intervals = {
        player_id: []
        for player_id in roster_ids
    }

    active_players = set(starter_ids)

    start_times = {
        player_id: 0.0
        for player_id in starter_ids
    }

    substitutions = sorted(
        (
            event
            for event in match.events
            if event.event_type == "substitution"
            and event.team_id == team_id
            and event.review_status in ("confirmed", "corrected")
        ),
        key=lambda event: (
            event.video_time_s,
            event.official_minute,
            event.id,
        ),
    )

    for event in substitutions:
        time_s = event.video_time_s
        player_out = event.player_id
        player_in = event.related_player_id

        if time_s < 0 or time_s > match_duration_s:
            raise ValueError("Sustitución fuera del partido")

        if player_out is None or player_in is None:
            raise ValueError(
                "Faltan jugadores en la sustitución"
            )

        if player_out not in active_players:
            raise ValueError(
                "El jugador que sale no estaba jugando"
            )

        if player_in not in roster_ids:
            raise ValueError(
                "El jugador entrante no pertenece al equipo"
            )

        if player_in in active_players:
            raise ValueError(
                "El jugador entrante ya estaba jugando"
            )

        intervals[player_out].append(
            ParticipationInterval(
                player_id=player_out,
                start_s=start_times[player_out],
                end_s=time_s,
            )
        )

        active_players.remove(player_out)
        del start_times[player_out]

        active_players.add(player_in)
        start_times[player_in] = time_s

    for player_id in active_players:
        intervals[player_id].append(
            ParticipationInterval(
                player_id=player_id,
                start_s=start_times[player_id],
                end_s=match_duration_s,
            )
        )

    return {
        player_id: player_intervals
        for player_id, player_intervals in intervals.items()
        if player_intervals
    }
