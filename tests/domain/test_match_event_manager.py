
import pytest

from pitch_replay.domain.match_event_manager import (
    add_match_event,
    get_match_events,
    remove_match_event,
    update_match_event,
)
from pitch_replay.domain.match_lifecycle import change_match_status
from pitch_replay.domain.models import Match, MatchEvent, Player, Team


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


def create_goal(
    event_id="goal-001",
    video_time_s=120.0,
    official_minute=2,
    player_id="p1",
):
    return MatchEvent(
        id=event_id,
        event_type="goal",
        team_id="home",
        video_time_s=video_time_s,
        official_minute=official_minute,
        player_id=player_id,
        goal_type="open_play",
    )


def archive_match(match):
    change_match_status(match, "in_progress")
    change_match_status(match, "completed")
    change_match_status(match, "archived")


def test_add_match_event(match):
    event = create_goal()

    result = add_match_event(match, event)

    assert result is event
    assert len(match.events) == 1
    assert match.events[0].id == "goal-001"


def test_reject_duplicate_event_id(match):
    add_match_event(match, create_goal())

    with pytest.raises(ValueError, match="Ya existe"):
        add_match_event(match, create_goal())


def test_reject_event_from_unknown_team(match):
    event = MatchEvent(
        id="card-001",
        event_type="yellow_card",
        team_id="unknown",
        video_time_s=100,
        official_minute=2,
        player_id="p1",
    )

    with pytest.raises(ValueError, match="no participa"):
        add_match_event(match, event)


def test_reject_player_from_another_team(match):
    event = MatchEvent(
        id="goal-002",
        event_type="goal",
        team_id="home",
        video_time_s=100,
        official_minute=2,
        player_id="p3",
        goal_type="open_play",
    )

    with pytest.raises(ValueError, match="no pertenece"):
        add_match_event(match, event)


def test_reject_goal_without_player(match):
    event = MatchEvent(
        id="goal-003",
        event_type="goal",
        team_id="home",
        video_time_s=100,
        official_minute=2,
        goal_type="open_play",
    )

    with pytest.raises(ValueError, match="necesita identificar"):
        add_match_event(match, event)


def test_add_substitution_event(match):
    event = MatchEvent(
        id="sub-001",
        event_type="substitution",
        team_id="home",
        video_time_s=1200,
        official_minute=20,
        player_id="p1",
        related_player_id="p2",
    )

    add_match_event(match, event)

    assert len(match.events) == 1
    assert match.events[0].related_player_id == "p2"


def test_reject_substitution_without_two_players(match):
    event = MatchEvent(
        id="sub-002",
        event_type="substitution",
        team_id="home",
        video_time_s=1200,
        official_minute=20,
        player_id="p1",
    )

    with pytest.raises(ValueError, match="necesita identificar"):
        add_match_event(match, event)


def test_reject_substitution_with_same_player(match):
    event = MatchEvent(
        id="sub-003",
        event_type="substitution",
        team_id="home",
        video_time_s=1200,
        official_minute=20,
        player_id="p1",
        related_player_id="p1",
    )

    with pytest.raises(ValueError, match="mismo que sale"):
        add_match_event(match, event)


def test_update_match_event(match):
    add_match_event(match, create_goal())

    corrected = create_goal(
        event_id="goal-001",
        video_time_s=180,
        official_minute=3,
        player_id="p2",
    )

    result = update_match_event(match, "goal-001", corrected)

    assert result is corrected
    assert len(match.events) == 1
    assert match.events[0].player_id == "p2"
    assert match.events[0].official_minute == 3


def test_update_rejects_different_event_id(match):
    add_match_event(match, create_goal())

    corrected = create_goal(event_id="goal-002")

    with pytest.raises(ValueError, match="identificador"):
        update_match_event(match, "goal-001", corrected)


def test_update_rejects_unknown_event(match):
    with pytest.raises(ValueError, match="No se ha encontrado"):
        update_match_event(
            match,
            "missing",
            create_goal(event_id="missing"),
        )


def test_remove_match_event(match):
    add_match_event(match, create_goal())

    removed = remove_match_event(match, "goal-001")

    assert removed.id == "goal-001"
    assert match.events == []


def test_remove_rejects_unknown_event(match):
    with pytest.raises(ValueError, match="No se ha encontrado"):
        remove_match_event(match, "missing")


def test_get_match_events_returns_chronological_order(match):
    add_match_event(
        match,
        create_goal("goal-003", video_time_s=300),
    )
    add_match_event(
        match,
        create_goal("goal-001", video_time_s=100),
    )
    add_match_event(
        match,
        create_goal("goal-002", video_time_s=200),
    )

    events = get_match_events(match)

    assert [event.id for event in events] == [
        "goal-001",
        "goal-002",
        "goal-003",
    ]


def test_get_match_events_does_not_modify_original_list(match):
    add_match_event(
        match,
        create_goal("goal-002", video_time_s=200),
    )
    add_match_event(
        match,
        create_goal("goal-001", video_time_s=100),
    )

    original_order = [event.id for event in match.events]

    get_match_events(match)

    assert [event.id for event in match.events] == original_order


def test_archived_match_cannot_add_event(match):
    archive_match(match)

    with pytest.raises(ValueError, match="archivado"):
        add_match_event(match, create_goal())


def test_archived_match_cannot_update_event(match):
    add_match_event(match, create_goal())
    archive_match(match)

    with pytest.raises(ValueError, match="archivado"):
        update_match_event(match, "goal-001", create_goal())


def test_archived_match_cannot_remove_event(match):
    add_match_event(match, create_goal())
    archive_match(match)

    with pytest.raises(ValueError, match="archivado"):
        remove_match_event(match, "goal-001")


def test_failed_archived_edit_preserves_events(match):
    add_match_event(match, create_goal())
    archive_match(match)

    with pytest.raises(ValueError):
        remove_match_event(match, "goal-001")

    assert len(match.events) == 1
    assert match.events[0].id == "goal-001"
