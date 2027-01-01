import pytest

from pitch_replay.domain.actions import PlayerAction
from pitch_replay.domain.action_registry import ActionRegistry
from pitch_replay.domain.models import Match, Player, Team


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


def create_action(**overrides):
    data = {
        "id": "action-001",
        "match_id": "match-001",
        "team_id": "home",
        "player_id": "p1",
        "action_type": "pass",
        "video_time_s": 100,
        "official_minute": 2,
    }
    data.update(overrides)
    return PlayerAction(**data)


def test_add_action(match):
    registry = ActionRegistry(match)
    action = create_action()

    registry.add_action(action)

    assert registry.get_all_actions() == [action]


def test_reject_duplicate_action_id(match):
    registry = ActionRegistry(match)
    registry.add_action(create_action())

    with pytest.raises(ValueError):
        registry.add_action(create_action())


def test_reject_player_from_another_team(match):
    registry = ActionRegistry(match)

    with pytest.raises(ValueError):
        registry.add_action(
            create_action(player_id="p3")
        )


def test_reject_unknown_team(match):
    registry = ActionRegistry(match)

    with pytest.raises(ValueError):
        registry.add_action(
            create_action(team_id="unknown")
        )


def test_filter_player_actions(match):
    registry = ActionRegistry(match)

    first = create_action()
    second = create_action(
        id="action-002",
        player_id="p2",
    )

    registry.add_action(first)
    registry.add_action(second)

    assert registry.get_player_actions("p1") == [first]


def test_filter_category_actions(match):
    registry = ActionRegistry(match)

    pass_action = create_action()
    defensive_action = create_action(
        id="action-002",
        action_type="interception",
    )

    registry.add_action(pass_action)
    registry.add_action(defensive_action)

    assert registry.get_category_actions("pass") == [pass_action]
    assert registry.get_category_actions("defensive") == [defensive_action]


def test_pending_and_confirmed_actions(match):
    registry = ActionRegistry(match)

    confirmed = create_action()
    pending = create_action(
        id="action-002",
        action_type="shot",
        source="ai",
        confidence=0.90,
        review_status="pending",
    )

    registry.add_action(confirmed)
    registry.add_action(pending)

    assert registry.get_confirmed_actions() == [confirmed]
    assert registry.get_pending_actions() == [pending]


def test_actions_are_sorted_by_video_time(match):
    registry = ActionRegistry(match)

    later = create_action(
        id="action-002",
        video_time_s=200,
    )
    earlier = create_action(
        id="action-003",
        video_time_s=50,
    )

    registry.add_action(later)
    registry.add_action(earlier)

    assert registry.get_all_actions() == [earlier, later]


def test_reject_unknown_category(match):
    registry = ActionRegistry(match)

    with pytest.raises(ValueError):
        registry.get_category_actions("unknown")
