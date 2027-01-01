# Pruebas de comparacion entre equipos

import pytest

from pitch_replay.domain.actions import PlayerAction
from pitch_replay.domain.action_registry import ActionRegistry
from pitch_replay.domain.models import Match, Team, Player
from pitch_replay.domain.team_comparison import compare_teams


@pytest.fixture
def match_and_registry():
    home = Team(
        id="home",
        name="Equipo local",
        players=[
            Player(id="p1", name="Jugador 1", shirt_number=10),
            Player(id="p2", name="Jugador 2", shirt_number=8),
        ],
    )

    away = Team(
        id="away",
        name="Equipo visitante",
        players=[
            Player(id="p3", name="Jugador 3", shirt_number=9),
        ],
    )

    match = Match(
        id="match-1",
        home_team=home,
        away_team=away,
    )

    return match, ActionRegistry(match)


def add_action(
    registry,
    action_id,
    player_id,
    team_id,
    action_type,
    outcome="neutral",
    video_time_s=10.0,
):
    registry.add_action(
        PlayerAction(
            id=action_id,
            match_id="match-1",
            team_id=team_id,
            player_id=player_id,
            action_type=action_type,
            video_time_s=video_time_s,
            official_minute=int(video_time_s // 60),
            outcome=outcome,
        )
    )


def test_compare_home_and_away(match_and_registry):
    _, registry = match_and_registry

    add_action(
        registry, "a1", "p1", "home", "pass", "successful"
    )
    add_action(
        registry, "a2", "p2", "home", "interception"
    )
    add_action(
        registry, "a3", "p3", "away", "pass", "unsuccessful"
    )
    add_action(
        registry, "a4", "p3", "away", "recovery"
    )

    comparison = compare_teams(registry)

    assert comparison.home.passes_attempted == 1
    assert comparison.home.interceptions == 1

    assert comparison.away.passes_attempted == 1
    assert comparison.away.passes_failed == 1
    assert comparison.away.recoveries == 1


def test_comparison_by_period(match_and_registry):
    _, registry = match_and_registry

    add_action(
        registry,
        "a1",
        "p1",
        "home",
        "pass",
        "successful",
        video_time_s=100,
    )
    add_action(
        registry,
        "a2",
        "p3",
        "away",
        "pass",
        "successful",
        video_time_s=1000,
    )

    comparison = compare_teams(
        registry,
        start_s=0,
        end_s=900,
    )

    assert comparison.home.passes_attempted == 1
    assert comparison.away.passes_attempted == 0


def test_comparison_excludes_pending_actions(match_and_registry):
    _, registry = match_and_registry

    registry.add_action(
        PlayerAction(
            id="a1",
            match_id="match-1",
            team_id="home",
            player_id="p1",
            action_type="pass",
            video_time_s=10,
            official_minute=1,
            outcome="successful",
            review_status="pending",
        )
    )

    comparison = compare_teams(registry)

    assert comparison.home.passes_attempted == 0


def test_comparison_has_both_teams(match_and_registry):
    _, registry = match_and_registry

    comparison = compare_teams(registry)

    assert comparison.home.team_id == "home"
    assert comparison.away.team_id == "away"


def test_invalid_period_raises_error(match_and_registry):
    _, registry = match_and_registry

    with pytest.raises(ValueError):
        compare_teams(
            registry,
            start_s=900,
            end_s=900,
        )
