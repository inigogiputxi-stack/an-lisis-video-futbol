“”“Cálculo del tiempo de participación de los jugadores.”””

from dataclasses import dataclass

from pitch_replay.domain.models import Match

@dataclass
class ParticipationInterval:
“”“Intervalo de tiempo durante el que participa un jugador.”””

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
“”“Calcula los intervalos de participación de cada jugador.

Solo se contabilizan las sustituciones confirmadas.
El tiempo se expresa en segundos desde el inicio del vídeo.
"""
if match_duration_s <= 0:
    raise ValueError("La duración del partido debe ser positiva.")
if team_id == match.home_team.id:
    lineup = match.home_lineup
    team = match.home_team
elif team_id == match.away_team.id:
    lineup = match.away_lineup
    team = match.away_team
else:
    raise ValueError("El equipo no pertenece a este partido.")
if lineup is None:
    raise ValueError("El equipo todavía no tiene una alineación.")
roster_ids = {player.id for player in team.players}
starter_ids = [position.player_id for position in lineup.starters]
if len(starter_ids) != len(set(starter_ids)):
    raise ValueError("La alineación contiene titulares repetidos.")
if any(player_id not in roster_ids for player_id in starter_ids):
    raise ValueError("La alineación contiene jugadores ajenos al equipo.")
if any(player_id not in roster_ids for player_id in lineup.substitutes):
    raise ValueError("Hay suplentes que no pertenecen al equipo.")
if set(starter_ids) & set(lineup.substitutes):
    raise ValueError("Un jugador no puede ser titular y suplente a la vez.")
intervals: dict[str, list[ParticipationInterval]] = {
    player_id: [] for player_id in roster_ids
}
active_players = set(starter_ids)
start_times = {player_id: 0.0 for player_id in starter_ids}
substitutions = sorted(
    (
        event
        for event in match.events
        if event.event_type == "substitution"
        and event.team_id == team_id
        and event.review_status in ("confirmed", "corrected")
    ),
    key=lambda event: event.video_time_s,
)
for event in substitutions:
    time_s = event.video_time_s
    player_out = event.player_id
    player_in = event.related_player_id
    if time_s < 0 or time_s > match_duration_s:
        raise ValueError("Una sustitución está fuera de la duración del partido.")
    if player_out is None or player_in is None:
        raise ValueError("La sustitución necesita dos jugadores.")
    if player_out not in active_players:
        raise ValueError(
            "El jugador que sale no estaba participando en ese momento."
        )
    if player_in not in roster_ids:
        raise ValueError(
            "El jugador que entra no pertenece a la plantilla."
        )
    if player_in in active_players:
        raise ValueError(
            "El jugador que entra ya estaba participando."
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
