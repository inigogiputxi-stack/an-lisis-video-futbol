
# Pruebas de estadisticas individuales

import pytest

from pitch_replay.domain.actions import PlayerAction
from pitch_replay.domain.action_registry import ActionRegistry
from pitch_replay.domain.models import Match, Team, Player
from pitch_replay.domain.player_statistics import (
    calculate_player_statistics,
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
    action_type,
    outcome="neutral",
    review_status="confirmed",
    video_time_s=10.0,
):
    registry.add_action(
        PlayerAction(
            id=action_id,
            match_id="match-1",
            team_id="home",
            player_id="p1",
            action_type=action_type,
            video_time_s=video_time_s,
            official_minute=int(video_time_s // 60),
            outcome=outcome,
            review_status=review_status,
        )
    )


def test_pass_statistics(match_and_registry):
    _, registry = match_and_registry

    add_action(registry, "a1", "pass", "successful")
    add_action(registry, "a2", "pass", "successful")
    add_action(registry, "a3", "cross", "unsuccessful")
    add_action(registry, "a4", "aerial_pass", "unsuccessful")

    stats = calculate_player_statistics(registry, "p1")

    assert stats.passes_attempted == 4
    assert stats.passes_completed == 2
    assert stats.passes_failed == 2
    assert stats.pass_accuracy == 50.0


def test_defensive_statistics(match_and_registry):
    _, registry = match_and_registry

    add_action(registry, "a1", "interception")
    add_action(registry, "a2", "steal")
    add_action(registry, "a3", "recovery")
    add_action(registry, "a4", "clearance")

    stats = calculate_player_statistics(registry, "p1")

    assert stats.interceptions == 1
    assert stats.steals == 1
    assert stats.recoveries == 1
    assert stats.clearances == 1


def test_duel_statistics(match_and_registry):
    _, registry = match_and_registry

    add_action(registry, "a1", "defensive_duel", "won")
    add_action(registry, "a2", "offensive_duel", "won")
    add_action(registry, "a3", "aerial_duel", "lost")

    stats = calculate_player_statistics(registry, "p1")

    assert stats.duels_won == 2
    assert stats.duels_lost == 1
    assert stats.duels_total == 3
    assert stats.duel_success_rate == 66.67


def test_ball_losses_are_separate_from_failed_passes(match_and_registry):
    _, registry = match_and_registry

    add_action(registry, "a1", "pass", "unsuccessful")
    add_action(registry, "a2", "ball_loss")

    stats = calculate_player_statistics(registry, "p1")

    assert stats.passes_failed == 1
    assert stats.ball_losses == 1
    assert stats.passes_attempted == 1


def test_offensive_statistics(match_and_registry):
    _, registry = match_and_registry

    add_action(registry, "a1", "carry")
    add_action(registry, "a2", "dribble")
    add_action(registry, "a3", "shot")
    add_action(registry, "a4", "chance_created")

    stats = calculate_player_statistics(registry, "p1")

    assert stats.carries == 1
    assert stats.dribbles == 1
    assert stats.shots == 1
    assert stats.chances_created == 1
    assert stats.offensive_actions == 4


def test_pending_actions_are_not_counted(match_and_registry):
    _, registry = match_and_registry

    add_action(
        registry,
        "a1",
        "pass",
        "successful",
        "pending",
    )

    stats = calculate_player_statistics(registry, "p1")

    assert stats.passes_attempted == 0
    assert stats.passes_completed == 0


def test_empty_statistics(match_and_registry):
    _, registry = match_and_registry

    stats = calculate_player_statistics(registry, "p1")

    assert stats.passes_attempted == 0
    assert stats.pass_accuracy == 0.0
    assert stats.duels_total == 0
    assert stats.duel_success_rate == 0.0
    assert stats.ball_losses == 0


def test_statistics_filter_by_period(match_and_registry):
    _, registry = match_and_registry

    add_action(
        registry, "a1", "pass", "successful", video_time_s=100
    )
    add_action(
        registry, "a2", "pass", "unsuccessful", video_time_s=500
    )
    add_action(
        registry, "a3", "interception", video_time_s=1000
    )

    stats = calculate_player_statistics(
        registry,
        "p1",
        start_s=0,
        end_s=900,
    )

    assert stats.passes_attempted == 2
    assert stats.passes_completed == 1
    assert stats.passes_failed == 1
    assert stats.interceptions == 0


def test_period_boundaries_do_not_overlap(match_and_registry):
    _, registry = match_and_registry

    add_action(
        registry, "a1", "pass", "successful", video_time_s=899
    )
    add_action(
        registry, "a2", "pass", "successful", video_time_s=900
    )

    first_period = calculate_player_statistics(
        registry, "p1", start_s=0, end_s=900
    )

    second_period = calculate_player_statistics(
        registry, "p1", start_s=900, end_s=1800
    )

    assert first_period.passes_attempted == 1
    assert second_period.passes_attempted == 1


def test_invalid_period_raises_error(match_and_registry):
    _, registry = match_and_registry

    with pytest.raises(ValueError):
        calculate_player_statistics(
            registry, "p1", start_s=900, end_s=900
        )


def test_updating_action_recalculates_statistics(match_and_registry):
    _, registry = match_and_registry

    add_action(registry, "a1", "pass", "successful")

    before = calculate_player_statistics(registry, "p1")
    assert before.passes_completed == 1
    assert before.passes_failed == 0

    registry.update_action("a1", outcome="unsuccessful")

    after = calculate_player_statistics(registry, "p1")
    assert after.passes_attempted == 1
    assert after.passes_completed == 0
    assert after.passes_failed == 1


def test_deleting_action_removes_it_from_statistics(match_and_registry):
    _, registry = match_and_registry

    add_action(registry, "a1", "interception")

    before = calculate_player_statistics(registry, "p1")
    assert before.interceptions == 1

    registry.delete_action("a1")

    after = calculate_player_statistics(registry, "p1")
    assert after.interceptions == 0


def test_rejected_action_is_removed_from_statistics(match_and_registry):
    _, registry = match_and_registry

    add_action(registry, "a1", "pass", "successful")

    before = calculate_player_statistics(registry, "p1")
    assert before.passes_completed == 1

    registry.update_action("a1", review_status="rejected")

    after = calculate_player_statistics(registry, "p1")
    assert after.passes_attempted == 0
    assert after.passes_completed == 0
