
from pitch_replay.domain.match_lifecycle import change_match_status
from pitch_replay.domain.match_lineup_manager import set_match_lineup
from pitch_replay.domain.match_storage import MatchStorage
from pitch_replay.domain.match_substitution_manager import (
    perform_substitution,
)
from pitch_replay.domain.models import (
    Lineup,
    LineupPosition,
    Match,
    Player,
    Team,
)


def create_match():
    home = Team(
        id="home",
        name="Equipo local",
        players=[
            Player("h1", "Portero", 1),
            Player("h2", "Defensa", 2),
            Player("h3", "Centrocampista", 3),
            Player("h4", "Delantero", 4),
        ],
        coach="Entrenador local",
    )

    away = Team(
        id="away",
        name="Equipo visitante",
        players=[
            Player("a1", "Portero visitante", 1),
        ],
        coach="Entrenador visitante",
    )

    match = Match(
        id="match-complete-storage",
        home_team=home,
        away_team=away,
        home_squad=["h1", "h2", "h3", "h4"],
        away_squad=["a1"],
    )

    set_match_lineup(
        match,
        Lineup(
            team_id="home",
            formation="4-3-3",
            starters=[
                LineupPosition("h1", 0.5, 0.9),
                LineupPosition("h2", 0.3, 0.7),
                LineupPosition("h3", 0.5, 0.5),
            ],
            substitutes=["h4"],
        ),
    )

    set_match_lineup(
        match,
        Lineup(
            team_id="away",
            formation="4-4-2",
            starters=[
                LineupPosition("a1", 0.5, 0.9),
            ],
            substitutes=[],
        ),
    )

    return match


def test_complete_match_survives_save_load_and_reopening(tmp_path):
    storage = MatchStorage(tmp_path)
    match = create_match()

    change_match_status(match, "in_progress")

    perform_substitution(
        match=match,
        team_id="home",
        outgoing_player_id="h3",
        incoming_player_id="h4",
        official_minute=60,
        video_time_s=3600,
        event_id="sub-001",
        reason="Cansancio",
    )

    change_match_status(match, "completed")

    storage.save_match(match)

    recovered = storage.load_match("match-complete-storage")

    assert recovered.status == "completed"

    assert recovered.home_squad == ["h1", "h2", "h3", "h4"]
    assert recovered.away_squad == ["a1"]

    assert recovered.home_team.coach == "Entrenador local"
    assert recovered.away_team.coach == "Entrenador visitante"

    assert recovered.home_lineup.formation == "4-3-3"
    assert [
        position.player_id
        for position in recovered.home_lineup.starters
    ] == ["h1", "h2", "h4"]

    assert recovered.home_lineup.substitutes == ["h3"]

    assert len(recovered.events) == 1

    event = recovered.events[0]

    assert event.id == "sub-001"
    assert event.event_type == "substitution"
    assert event.player_id == "h3"
    assert event.related_player_id == "h4"
    assert event.official_minute == 60
    assert event.notes == "Cansancio"

    change_match_status(recovered, "in_progress")
    storage.save_match(recovered)

    reopened = storage.load_match("match-complete-storage")

    assert reopened.status == "in_progress"
    assert len(reopened.events) == 1
    assert reopened.home_lineup.starters[2].player_id == "h4"
    assert reopened.home_lineup.substitutes == ["h3"]
