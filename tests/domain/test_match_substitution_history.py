
import pytest

from pitch_replay.domain.match_substitution_manager import (
    get_substitution_history,
)
from pitch_replay.domain.models import (
    Match,
    MatchEvent,
    Player,
    Team,
)


def create_match():
    home = Team(
        id="home",
        name="Equipo local",
        players=[
            Player("h1", "Jugador Uno", 1),
            Player("h2", "Jugador Dos", 2),
            Player("h3", "Jugador Tres", 3),
            Player("h4", "Jugador Cuatro", 4),
        ],
    )

    away = Team(
        id="away",
        name="Equipo visitante",
        players=[
            Player("a1", "Jugador Visitante", 10),
            Player("a2", "Suplente Visitante", 11),
        ],
    )

    match = Match(
        id="match-history",
        home_team=home,
        away_team=away,
        home_squad=["h1", "h2", "h3", "h4"],
        away_squad=["a1", "a2"],
        status="in_progress",
    )

    match.events.extend(
        [
            MatchEvent(
                id="sub-late",
                event_type="substitution",
                team_id="home",
                video_time_s=3600,
                official_minute=60,
                player_id="h2",
                related_player_id="h4",
                notes="Cambio táctico",
            ),
            MatchEvent(
                id="sub-early",
                event_type="substitution",
                team_id="home",
                video_time_s=1800,
                official_minute=30,
                player_id="h1",
                related_player_id="h3",
                notes="Cansancio",
            ),
            MatchEvent(
                id="sub-away",
                event_type="substitution",
                team_id="away",
                video_time_s=2700,
                official_minute=45,
                player_id="a1",
                related_player_id="a2",
                notes="Lesión",
            ),
            MatchEvent(
                id="goal-001",
                event_type="goal",
                team_id="home",
                video_time_s=1200,
                official_minute=20,
                player_id="h1",
                goal_type="open_play",
            ),
        ]
    )

    return match


def test_history_returns_substitutions_in_chronological_order():
    match = create_match()

    history = get_substitution_history(match)

    assert [item["event_id"] for item in history] == [
        "sub-early",
        "sub-away",
        "sub-late",
    ]


def test_history_includes_player_names_and_shirt_numbers():
    match = create_match()

    history = get_substitution_history(match, team_id="home")

    first = history[0]

    assert first["outgoing_player_name"] == "Jugador Uno"
    assert first["outgoing_shirt_number"] == 1
    assert first["incoming_player_name"] == "Jugador Tres"
    assert first["incoming_shirt_number"] == 3


def test_history_includes_reason_and_match_minute():
    match = create_match()

    history = get_substitution_history(match, team_id="home")

    first = history[0]

    assert first["official_minute"] == 30
    assert first["video_time_s"] == 1800
    assert first["reason"] == "Cansancio"


def test_history_can_be_filtered_by_team():
    match = create_match()

    history = get_substitution_history(match, team_id="away")

    assert len(history) == 1
    assert history[0]["event_id"] == "sub-away"
    assert history[0]["team_name"] == "Equipo visitante"


def test_history_rejects_unknown_team():
    match = create_match()

    with pytest.raises(ValueError, match="El equipo no participa"):
        get_substitution_history(match, team_id="unknown")


def test_history_returns_empty_list_without_substitutions():
    match = create_match()
    match.events = [
        event
        for event in match.events
        if event.event_type != "substitution"
    ]

    assert get_substitution_history(match) == []
