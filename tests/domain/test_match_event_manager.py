
import pytest

from pitch_replay.domain.match_event_manager import (
    add_match_event,
    get_match_events,
    remove_match_event,
    update_match_event,
)
from pitch_replay.domain.match_lifecycle import change_match_status
from pitch_replay.domain.models import (
    Lineup,
    LineupPosition,
    Match,
    MatchEvent,
    Player,
    Team,
)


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


@pytest.fixture
def match_with_lineup():
    home = Team(
        id="home",
        name="Equipo local",
        players=[
            Player(id="p1", name="Jugador 1", shirt_number=1),
            Player(id="p2", name="Jugador 2", shirt_number=2),
            Player(id="p3", name="Jugador 3", shirt_number=3),
        ],
    )

    away = Team(
        id="away",
        name="Equipo visitante",
        players=[
            Player(id="p4", name="Jugador 4", shirt_number=4),
        ],
    )

    initial_lineup = Lineup(
        team_id="home",
        formation="1-0",
        starters=[
            LineupPosition(player_id="p1", x=0.5, y=0.8),
        ],
        substitutes=["p2", "p3"],
    )

    match = Match(
        id="match-002",
        home_team=home,
        away_team=away,
        home_lineup=initial_lineup,
        away_lineup=Lineup(
            team_id="away",
            formation="1-0",
            starters=[
                LineupPosition(player_id="p4", x=0.5, y=0.8),
            ],
            substitutes=[],
        ),
        status="in_progress",
    )

    return match


@pytest.fixture
def match_with_two_starters():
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

    return Match(
        id="match-003",
        home_team=home,
        away_team=away,
        home_lineup=Lineup(
            team_id="home",
            formation="2-0",
            starters=[
                LineupPosition(player_id="p1", x=0.3, y=0.8),
                LineupPosition(player_id="p2", x=0.7, y=0.8),
            ],
            substitutes=["p3", "p4"],
        ),
        away_lineup=Lineup(
            team_id="away",
            formation="1-0",
            starters=[
                LineupPosition(player_id="p5", x=0.5, y=0.8),
            ],
            substitutes=[],
        ),
        status="in_progress",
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


def create_substitution(
    event_id="sub-001",
    outgoing="p1",
    incoming="p2",
    review_status="confirmed",
    video_time_s=1200,
    official_minute=20,
):
    return MatchEvent(
        id=event_id,
        event_type="substitution",
        team_id="home",
        video_time_s=video_time_s,
        official_minute=official_minute,
        player_id=outgoing,
        related_player_id=incoming,
        review_status=review_status,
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
    event = create_substitution()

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
    event = create_substitution(
        event_id="sub-003",
        outgoing="p1",
        incoming="p1",
    )

    with pytest.raises(ValueError, match="mismo que sale"):
        add_match_event(match, event)


def test_add_substitution_updates_current_lineup(match_with_lineup):
    match = match_with_lineup

    add_match_event(match, create_substitution())

    assert [position.player_id for position in match.home_lineup.starters] == [
        "p2",
    ]
    assert match.home_lineup.substitutes == ["p3", "p1"]

    assert match.home_initial_lineup is not None
    assert [
        position.player_id
        for position in match.home_initial_lineup.starters
    ] == ["p1"]


def test_multiple_substitutions_in_same_minute_and_second_are_allowed(
    match_with_two_starters,
):
    match = match_with_two_starters

    second_substitution = create_substitution(
        event_id="sub-002",
        outgoing="p2",
        incoming="p4",
        video_time_s=3600,
        official_minute=60,
    )

    first_substitution = create_substitution(
        event_id="sub-001",
        outgoing="p1",
        incoming="p3",
        video_time_s=3600,
        official_minute=60,
    )

    # Se añaden en orden inverso para comprobar que el motor
    # reconstruye la alineación siguiendo el orden cronológico estable.
    add_match_event(match, second_substitution)
    add_match_event(match, first_substitution)

    assert len(match.events) == 2

    assert [position.player_id for position in match.home_lineup.starters] == [
        "p3",
        "p4",
    ]

    assert match.home_lineup.substitutes == ["p1", "p2"]

    assert match.home_initial_lineup is not None
    assert [
        position.player_id
        for position in match.home_initial_lineup.starters
    ] == ["p1", "p2"]

    ordered_events = get_match_events(match)

    assert [event.id for event in ordered_events] == [
        "sub-001",
        "sub-002",
    ]


def test_remove_substitution_restores_initial_lineup(match_with_lineup):
    match = match_with_lineup

    add_match_event(match, create_substitution())
    remove_match_event(match, "sub-001")

    assert [position.player_id for position in match.home_lineup.starters] == [
        "p1",
    ]
    assert match.home_lineup.substitutes == ["p2", "p3"]
    assert match.events == []


def test_pending_substitution_does_not_change_lineup(match_with_lineup):
    match = match_with_lineup

    add_match_event(
        match,
        create_substitution(review_status="pending"),
    )

    assert [position.player_id for position in match.home_lineup.starters] == [
        "p1",
    ]
    assert match.home_lineup.substitutes == ["p2", "p3"]


def test_confirming_pending_substitution_updates_lineup(match_with_lineup):
    match = match_with_lineup

    pending = create_substitution(review_status="pending")
    add_match_event(match, pending)

    confirmed = create_substitution(review_status="confirmed")
    update_match_event(match, "sub-001", confirmed)

    assert [position.player_id for position in match.home_lineup.starters] == [
        "p2",
    ]
    assert match.home_lineup.substitutes == ["p3", "p1"]


def test_rejecting_substitution_restores_initial_lineup(match_with_lineup):
    match = match_with_lineup

    add_match_event(match, create_substitution())

    rejected = create_substitution(review_status="rejected")
    update_match_event(match, "sub-001", rejected)

    assert [position.player_id for position in match.home_lineup.starters] == [
        "p1",
    ]
    assert match.home_lineup.substitutes == ["p2", "p3"]


def test_invalid_substitution_does_not_change_match(match_with_lineup):
    match = match_with_lineup

    invalid = create_substitution(
        outgoing="p3",
        incoming="p2",
    )

    with pytest.raises(ValueError, match="no está entre los titulares"):
        add_match_event(match, invalid)

    assert match.events == []
    assert [position.player_id for position in match.home_lineup.starters] == [
        "p1",
    ]
    assert match.home_initial_lineup is None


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
