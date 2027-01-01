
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
            Player(id="p1", name="Jugador local 1", shirt_number=1),
            Player(id="p2", name="Jugador local 2", shirt_number=2),
        ],
    )

    away = Team(
        id="away",
        name="Equipo visitante",
        players=[
            Player(id="p3", name="Jugador visitante 1", shirt_number=3),
        ],
    )

    return Match(
        id="match-001",
        home_team=home,
        away_team=away,
    )


def goal(event_id, team_id="home", player_id="p1",
         review_status="confirmed", goal_type="open_play"):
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


def test_adding_goal_updates_score(match):
    add_match_event(match, goal("g1"))

    assert match.home_score == 1
    assert match.away_score == 0


def test_adding_away_goal_updates_score(match):
    add_match_event(
        match,
        goal("g1", team_id="away", player_id="p3"),
    )

    assert match.home_score == 0
    assert match.away_score == 1


def test_pending_goal_does_not_update_score(match):
    add_match_event(
        match,
        goal("g1", review_status="pending"),
    )

    assert match.home_score == 0
    assert match.away_score == 0


def test_adding_own_goal_scores_for_opponent(match):
    add_match_event(
        match,
        goal("g1", goal_type="own_goal"),
    )

    assert match.home_score == 0
    assert match.away_score == 1


def test_correcting_goal_updates_score(match):
    add_match_event(match, goal("g1"))

    corrected = goal(
        "g1",
        team_id="away",
        player_id="p3",
    )

    update_match_event(match, "g1", corrected)

    assert match.home_score == 0
    assert match.away_score == 1


def test_rejecting_goal_removes_it_from_score(match):
    add_match_event(match, goal("g1"))

    rejected = goal(
        "g1",
        review_status="rejected",
    )

    update_match_event(match, "g1", rejected)

    assert match.home_score == 0
    assert match.away_score == 0


def test_confirming_pending_goal_updates_score(match):
    add_match_event(
        match,
        goal("g1", review_status="pending"),
    )

    confirmed = goal(
        "g1",
        review_status="confirmed",
    )

    update_match_event(match, "g1", confirmed)

    assert match.home_score == 1
    assert match.away_score == 0


def test_removing_goal_updates_score(match):
    add_match_event(match, goal("g1"))
    add_match_event(match, goal("g2"))

    remove_match_event(match, "g1")

    assert match.home_score == 1
    assert match.away_score == 0


def test_removing_non_goal_preserves_score(match):
    add_match_event(match, goal("g1"))

    card = MatchEvent(
        id="card-001",
        event_type="yellow_card",
        team_id="home",
        video_time_s=300,
        official_minute=5,
        player_id="p1",
    )

    add_match_event(match, card)
    remove_match_event(match, "card-001")

    assert match.home_score == 1
    assert match.away_score == 0


def test_correcting_goal_to_card_removes_goal_from_score(match):
    add_match_event(match, goal("g1"))

    corrected = MatchEvent(
        id="g1",
        event_type="yellow_card",
        team_id="home",
        video_time_s=120,
        official_minute=2,
        player_id="p1",
    )

    update_match_event(match, "g1", corrected)

    assert match.home_score == 0
    assert match.away_score == 0
