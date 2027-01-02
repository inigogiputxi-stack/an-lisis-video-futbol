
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
    )

    away = Team(
        id="away",
        name="Equipo visitante",
        players=[
            Player("a1", "Portero visitante", 1),
        ],
    )

    match = Match(
        id="match-substitution",
        home_team=home,
        away_team=away,
        home_squad=["h1", "h2", "h3", "h4"],
        away_squad=["a1"],
        status="in_progress",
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

    return match


def test_substitution_history_survives_save_and_load(tmp_path):
    storage = MatchStorage(tmp_path)
    match = create_match()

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

    storage.save_match(match)
    recovered = storage.load_match("match-substitution")

    assert len(recovered.events) == 1

    event = recovered.events[0]

    assert event.id == "sub-001"
    assert event.event_type == "substitution"
    assert event.team_id == "home"
    assert event.player_id == "h3"
    assert event.related_player_id == "h4"
    assert event.official_minute == 60
    assert event.video_time_s == 3600
    assert event.notes == "Cansancio"


def test_substitution_lineup_survives_save_and_load(tmp_path):
    storage = MatchStorage(tmp_path)
    match = create_match()

    perform_substitution(
        match=match,
        team_id="home",
        outgoing_player_id="h3",
        incoming_player_id="h4",
        official_minute=60,
        video_time_s=3600,
        event_id="sub-001",
        reason="Cambio táctico",
    )

    storage.save_match(match)
    recovered = storage.load_match("match-substitution")

    assert [
        position.player_id
        for position in recovered.home_lineup.starters
    ] == ["h1", "h2", "h4"]

    assert recovered.home_lineup.substitutes == ["h3"]


def test_substitution_reason_is_saved_in_json(tmp_path):
    storage = MatchStorage(tmp_path)
    match = create_match()

    perform_substitution(
        match=match,
        team_id="home",
        outgoing_player_id="h3",
        incoming_player_id="h4",
        official_minute=75,
        video_time_s=4500,
        event_id="sub-002",
        reason="Lesión",
    )

    path = storage.save_match(match)

    import json

    data = json.loads(path.read_text(encoding="utf-8"))

    assert data["match"]["events"][0]["notes"] == "Lesión"
