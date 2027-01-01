# Pruebas de estadisticas colectivas

import pytest

from pitch_replay.domain.actions import PlayerAction
from pitch_replay.domain.action_registry import ActionRegistry
from pitch_replay.domain.models import Match, Team, Player
from pitch_replay.domain.team_statistics import (
    calculate_team_statistics,
)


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

    registry = ActionRegistry(match)

    return match, registry


def add_action(
    registry,
    action_id,
    player_id,
    team_id,
    action_type,
    outcome="neutral",
    review_status="confirmed",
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
            review_status=review_status,
        )
    )


def test_team_pass_statistics(match_and_registry):
    _, registry = match_and_registry

    add_action(
        registry, "a1", "p1", "home", "pass", "successful"
    )
    add_action(
        registry, "a2", "p2", "home", "pass", "successful"
    )
    add_action(
        registry, "a3", "p1", "home", "pass", "unsuccessful"
    )

    stats = calculate_team_statistics(registry, "home")

    assert stats.passes_attempted == 3
    assert stats.passes_completed == 2
    assert stats.passes_failed == 1
    assert stats.pass_accuracy == 66.67


def test_team_defensive_statistics(match_and_registry):
    _, registry = match_and_registry

    add_action(
        registry, "a1", "p1", "home", "interception"
    )
    add_action(
        registry, "a2", "p2", "home", "steal"
    )
    add_action(
        registry, "a3", "p1", "home", "recovery"
    )
    add_action(
        registry, "a4", "p2", "home", "clearance"
    )

    stats = calculate_team_statistics(registry, "home")

    assert stats.interceptions == 1
    assert stats.steals == 1
    assert stats.recoveries == 1
    assert stats.clearances == 1


def test_team_duel_statistics(match_and_registry):
    _, registry = match_and_registry

    add_action(
        registry, "a1", "p1", "home", "defensive_duel", "won"
    )
    add_action(
        registry, "a2", "p2", "home", "offensive_duel", "lost"
    )

    stats = calculate_team_statistics(registry, "home")

    assert stats.duels_won == 1
    assert stats.duels_lost == 1
    assert stats.duels_total == 2
    assert stats.duel_success_rate == 50.0


def test_team_ball_losses(match_and_registry):
    _, registry = match_and_registry

    add_action(
        registry, "a1", "p1", "home", "ball_loss"
    )
    add_action(
        registry, "a2", "p2", "home", "ball_loss"
    )

    stats = calculate_team_statistics(registry, "home")

    assert stats.ball_losses == 2


def test_home_and_away_statistics_are_separate(match_and_registry):
    _, registry = match_and_registry

    add_action(
        registry, "a1", "p1", "home", "interception"
    )
    add_action(
        registry, "a2", "p3", "away", "recovery"
    )

    home_stats = calculate_team_statistics(registry, "home")
    away_stats = calculate_team_statistics(registry, "away")

    assert home_stats.interceptions == 1
    assert home_stats.recoveries == 0

    assert away_stats.interceptions == 0
    assert away_stats.recoveries == 1


def test_team_statistics_filter_by_period(match_and_registry):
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
        "p2",
        "home",
        "pass",
        "unsuccessful",
        video_time_s=1000,
    )

    first_period = calculate_team_statistics(
        registry, "home", start_s=0, end_s=900
    )

    second_period = calculate_team_statistics(
        registry, "home", start_s=900, end_s=1800
    )

    assert first_period.passes_attempted == 1
    assert second_period.passes_attempted == 1


def test_pending_actions_are_not_counted(match_and_registry):
    _, registry = match_and_registry

    add_action(
        registry,
        "a1",
        "p1",
        "home",
        "pass",
        "successful",
        review_status="pending",
    )

    stats = calculate_team_statistics(registry, "home")

    assert stats.passes_attempted == 0


def test_unknown_team_raises_error(match_and_registry):
    _, registry = match_and_registry

    with pytest.raises(ValueError):
        calculate_team_statistics(registry, "unknown")


def test_invalid_period_raises_error(match_and_registry):
    _, registry = match_and_registry

    with pytest.raises(ValueError):
        calculate_team_statistics(
            registry, "home", start_s=900, end_s=900
        )
