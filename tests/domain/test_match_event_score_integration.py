
import pytest

from pitch_replay.domain.match_event_manager import (
    add_match_event,
    remove_match_event,
    update_match_event,
)
from pitch_replay.domain.models import Match, MatchEvent, Player, Team


@pytest.fixture
def match():
    home = Team(
        id="home",
        name="Equipo local",
        players=[
            Player(id="p1", name="Jugador local", shirt_number=10),
        ],
    )

    away = Team(
        id="away",
        name="Equipo visitante",
        players=[
            Player(id="p2", name="Jugador visitante", shirt_number=9),
        ],
    )

    return Match(
        id="match-001",
        home_team=home,
        away_team=away,
        status="in_progress",
    )


def create_goal(
    event_id="goal-001",
    team_id="home",
    player_id="p1",
    review_status="confirmed",
    goal_type="open_play",
):
    return MatchEvent(
        id=event_id,
        event_type="goal",
        team_id=team_id,
        video_time_s=120,
        official_minute=2,
        player_id=player_id,
        goal_type=goal_type,
        review_status=review_status,
    )


def test_confirmed_goal_updates_score(match):
    add_match_event(match, create_goal())

    assert match.home_score == 1
    assert match.away_score == 0


def test_pending_goal_does_not_update_score(match):
    add_match_event(
        match,
        create_goal(review_status="pending"),
    )

    assert match.home_score == 0
    assert match.away_score == 0


def test_confirming_pending_goal_updates_score(match):
    pending_goal = create_goal(review_status="pending")
    add_match_event(match, pending_goal)

    confirmed_goal = create_goal(review_status="confirmed")
    update_match_event(match, "goal-001", confirmed_goal)

    assert match.home_score == 1
    assert match.away_score == 0


def test_rejecting_goal_recalculates_score(match):
    add_match_event(match, create_goal())

    rejected_goal = create_goal(review_status="rejected")
    update_match_event(match, "goal-001", rejected_goal)

    assert match.home_score == 0
    assert match.away_score == 0


def test_correcting_goal_type_recalculates_score(match):
    add_match_event(match, create_goal())

    corrected_goal = create_goal(goal_type="own_goal")
    update_match_event(match, "goal-001", corrected_goal)

    assert match.home_score == 0
    assert match.away_score == 1


def test_removing_goal_recalculates_score(match):
    add_match_event(match, create_goal())

    remove_match_event(match, "goal-001")

    assert match.home_score == 0
    assert match.away_score == 0


def test_multiple_goals_are_counted_correctly(match):
    add_match_event(match, create_goal("goal-001"))

    add_match_event(
        match,
        create_goal(
            event_id="goal-002",
            team_id="away",
            player_id="p2",
        ),
    )

    add_match_event(
        match,
        create_goal(
            event_id="goal-003",
            team_id="home",
            player_id="p1",
        ),
    )

    assert match.home_score == 2
    assert match.away_score == 1
