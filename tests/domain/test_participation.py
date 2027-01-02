
import pytest

from pitch_replay.domain.models import (
    Lineup,
    LineupPosition,
    Match,
    MatchEvent,
    Player,
    Team,
)
from pitch_replay.domain.participation import calculate_participation


@pytest.fixture
def match():
    home = Team(
        id="home",
        name="Equipo local",
        players=[
            Player(id="p1", name="Jugador 1", shirt_number=1),
            Player(id="p2", name="Jugador 2", shirt_number=2),
            Player(id="p3", name="Jugador 3", shirt_number=3),
            Player(id="p4", name="Jugador 4", shirt_number=4),
        ],
    )

    away = Team(
        id="away",
        name="Equipo visitante",
        players=[
            Player(id="p5", name="Jugador 5", shirt_number=5),
        ],
    )

    game = Match(
        id="match-001",
        home_team=home,
        away_team=away,
    )

    game.home_lineup = Lineup(
        team_id="home",
        formation="4-3-3",
        starters=[
            LineupPosition("p1", 0.5, 0.1),
            LineupPosition("p2", 0.5, 0.5),
        ],
        substitutes=["p3", "p4"],
    )

    return game


def test_starter_participates_entire_match(match):
    result = calculate_participation(match, "home", 5400)

    assert result["p1"][0].start_s == 0
    assert result["p1"][0].end_s == 5400
    assert result["p1"][0].duration_s == 5400


def test_substitution_calculates_participation(match):
    match.events.append(
        MatchEvent(
            id="sub-001",
            event_type="substitution",
            team_id="home",
            video_time_s=3120,
            official_minute=52,
            player_id="p1",
            related_player_id="p3",
        )
    )

    result = calculate_participation(match, "home", 5400)

    assert result["p1"][0].duration_s == 3120
    assert result["p3"][0].start_s == 3120
    assert result["p3"][0].duration_s == 2280


def test_initial_lineup_is_used_after_current_lineup_changes(match):
    match.home_initial_lineup = Lineup(
        team_id="home",
        formation="4-3-3",
        starters=[
            LineupPosition("p1", 0.5, 0.1),
            LineupPosition("p2", 0.5, 0.5),
        ],
        substitutes=["p3", "p4"],
    )

    match.home_lineup = Lineup(
        team_id="home",
        formation="4-3-3",
        starters=[
            LineupPosition("p3", 0.5, 0.1),
            LineupPosition("p2", 0.5, 0.5),
        ],
        substitutes=["p1", "p4"],
    )

    match.events.append(
        MatchEvent(
            id="sub-004",
            event_type="substitution",
            team_id="home",
            video_time_s=3120,
            official_minute=52,
            player_id="p1",
            related_player_id="p3",
        )
    )

    result = calculate_participation(match, "home", 5400)

    assert result["p1"][0].start_s == 0
    assert result["p1"][0].end_s == 3120
    assert result["p1"][0].duration_s == 3120

    assert result["p3"][0].start_s == 3120
    assert result["p3"][0].end_s == 5400
    assert result["p3"][0].duration_s == 2280


def test_two_substitutions_in_same_minute_calculate_participation(
    match,
):
    match.home_initial_lineup = Lineup(
        team_id="home",
        formation="2-0",
        starters=[
            LineupPosition("p1", 0.3, 0.8),
            LineupPosition("p2", 0.7, 0.8),
        ],
        substitutes=["p3", "p4"],
    )

    match.events.extend(
        [
            MatchEvent(
                id="sub-001",
                event_type="substitution",
                team_id="home",
                video_time_s=3600,
                official_minute=60,
                player_id="p1",
                related_player_id="p3",
            ),
            MatchEvent(
                id="sub-002",
                event_type="substitution",
                team_id="home",
                video_time_s=3600,
                official_minute=60,
                player_id="p2",
                related_player_id="p4",
            ),
        ]
    )

    result = calculate_participation(match, "home", 5400)

    assert result["p1"][0].start_s == 0
    assert result["p1"][0].end_s == 3600
    assert result["p1"][0].duration_s == 3600

    assert result["p2"][0].start_s == 0
    assert result["p2"][0].end_s == 3600
    assert result["p2"][0].duration_s == 3600

    assert result["p3"][0].start_s == 3600
    assert result["p3"][0].end_s == 5400
    assert result["p3"][0].duration_s == 1800

    assert result["p4"][0].start_s == 3600
    assert result["p4"][0].end_s == 5400
    assert result["p4"][0].duration_s == 1800


def test_two_substitutions_in_same_official_minute_respect_video_time(
    match,
):
    match.home_initial_lineup = Lineup(
        team_id="home",
        formation="2-0",
        starters=[
            LineupPosition("p1", 0.3, 0.8),
            LineupPosition("p2", 0.7, 0.8),
        ],
        substitutes=["p3", "p4"],
    )

    # Se añaden en orden inverso para comprobar que el cálculo
    # respeta el segundo real del vídeo y no el orden de inserción.
    match.events.extend(
        [
            MatchEvent(
                id="sub-002",
                event_type="substitution",
                team_id="home",
                video_time_s=3580,
                official_minute=60,
                player_id="p2",
                related_player_id="p4",
            ),
            MatchEvent(
                id="sub-001",
                event_type="substitution",
                team_id="home",
                video_time_s=3500,
                official_minute=60,
                player_id="p1",
                related_player_id="p3",
            ),
        ]
    )

    result = calculate_participation(match, "home", 5400)

    assert result["p1"][0].start_s == 0
    assert result["p1"][0].end_s == 3500
    assert result["p1"][0].duration_s == 3500

    assert result["p2"][0].start_s == 0
    assert result["p2"][0].end_s == 3580
    assert result["p2"][0].duration_s == 3580

    assert result["p3"][0].start_s == 3500
    assert result["p3"][0].end_s == 5400
    assert result["p3"][0].duration_s == 1900

    assert result["p4"][0].start_s == 3580
    assert result["p4"][0].end_s == 5400
    assert result["p4"][0].duration_s == 1820


def test_pending_ai_substitution_is_ignored(match):
    match.events.append(
        MatchEvent(
            id="sub-002",
            event_type="substitution",
            team_id="home",
            video_time_s=3120,
            official_minute=52,
            player_id="p1",
            related_player_id="p3",
            source="ai",
            confidence=0.90,
            review_status="pending",
        )
    )

    result = calculate_participation(match, "home", 5400)

    assert result["p1"][0].duration_s == 5400
    assert "p3" not in result


def test_reject_substitution_of_inactive_player(match):
    match.events.append(
        MatchEvent(
            id="sub-003",
            event_type="substitution",
            team_id="home",
            video_time_s=1000,
            official_minute=17,
            player_id="p3",
            related_player_id="p2",
        )
    )

    with pytest.raises(ValueError):
        calculate_participation(match, "home", 5400)


def test_reject_invalid_match_duration(match):
    with pytest.raises(ValueError):
        calculate_participation(match, "home", 0)


def test_reject_unknown_team(match):
    with pytest.raises(ValueError):
        calculate_participation(match, "unknown", 5400)
