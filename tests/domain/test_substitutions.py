import pytest

from pitch_replay.domain.models import Match, Player, Team
from pitch_replay.domain.substitutions import create_substitution_event


@pytest.fixture
def match():
    home = Team(
        id="home",
        name="Equipo local",
        players=[
            Player(id="p1", name="Jugador 1", shirt_number=1),
            Player(id="p2", name="Jugador 2", shirt_number=2),
        ],
    )

    away = Team(
        id="away",
        name="Equipo visitante",
        players=[
            Player(id="p3", name="Jugador 3", shirt_number=3),
        ],
    )

    return Match(
        id="match-001",
        home_team=home,
        away_team=away,
    )


def test_create_manual_substitution(match):
    event = create_substitution_event(
        match=match,
        team_id="home",
        player_out_id="p1",
        player_in_id="p2",
        video_time_s=1250.5,
        official_minute=21,
    )

    assert event.event_type == "substitution"
    assert event.player_id == "p1"
    assert event.related_player_id == "p2"
    assert event.official_minute == 21
    assert event.video_time_s == 1250.5
    assert event.review_status == "confirmed"


def test_ai_substitution_requires_review(match):
    event = create_substitution_event(
        match=match,
        team_id="home",
        player_out_id="p1",
        player_in_id="p2",
        video_time_s=1800,
        official_minute=30,
        source="ai",
        confidence=0.95,
    )

    assert event.source == "ai"
    assert event.confidence == 0.95
    assert event.review_status == "pending"


def test_reject_unknown_team(match):
    with pytest.raises(ValueError):
        create_substitution_event(
            match, "unknown", "p1", "p2", 100, 10
        )


def test_reject_player_from_another_team(match):
    with pytest.raises(ValueError):
        create_substitution_event(
            match, "home", "p1", "p3", 100, 10
        )


def test_reject_same_player_in_and_out(match):
    with pytest.raises(ValueError):
        create_substitution_event(
            match, "home", "p1", "p1", 100, 10
        )
