
import pytest

from pitch_replay.domain.match_lineup_manager import set_match_lineup
from pitch_replay.domain.match_substitution_manager import (
    perform_substitution,
)
from pitch_replay.domain.models import (
    Lineup,
    LineupPosition,
    Match,
    Player,
    Team,
)


@pytest.fixture
def match():
    home = Team(
        id="home",
        name="Equipo local",
        players=[
            Player(id="p1", name="Portero", shirt_number=1),
            Player(id="p2", name="Defensa", shirt_number=2),
            Player(id="p3", name="Centrocampista", shirt_number=3),
            Player(id="p4", name="Delantero", shirt_number=4),
        ],
    )

    away = Team(
        id="away",
        name="Equipo visitante",
        players=[
            Player(id="p5", name="Visitante", shirt_number=5),
        ],
    )

    match = Match(
        id="match-001",
        home_team=home,
        away_team=away,
        home_squad=["p1", "p2", "p3", "p4"],
        away_squad=["p5"],
        status="in_progress",
    )

    set_match_lineup(
        match,
        Lineup(
            team_id="home",
            formation="4-3-3",
            starters=[
                LineupPosition("p1", 0.5, 0.9),
                LineupPosition("p2", 0.3, 0.7),
                LineupPosition("p3", 0.5, 0.5),
            ],
            substitutes=["p4"],
        ),
    )

    return match


def perform(match, **overrides):
    data = {
        "team_id": "home",
        "outgoing_player_id": "p3",
        "incoming_player_id": "p4",
        "official_minute": 60,
        "video_time_s": 3600,
        "event_id": "sub-001",
    }
    data.update(overrides)
    return perform_substitution(match, **data)


def test_perform_substitution_updates_lineup(match):
    perform(match)

    lineup = match.home_lineup

    assert [p.player_id for p in lineup.starters] == [
        "p1",
        "p2",
        "p4",
    ]
    assert lineup.substitutes == ["p3"]


def test_first_substitution_preserves_initial_lineup(match):
    original_lineup = match.home_lineup

    perform(match)

    assert match.home_initial_lineup is not None
    assert match.home_initial_lineup is not original_lineup

    assert [
        position.player_id
        for position in match.home_initial_lineup.starters
    ] == ["p1", "p2", "p3"]

    assert match.home_initial_lineup.substitutes == ["p4"]


def test_second_substitution_does_not_overwrite_initial_lineup(match):
    perform(match)

    original_initial_lineup = match.home_initial_lineup

    perform(
        match,
        outgoing_player_id="p4",
        incoming_player_id="p3",
        official_minute=75,
        video_time_s=4500,
        event_id="sub-002",
    )

    assert match.home_initial_lineup is original_initial_lineup

    assert [
        position.player_id
        for position in match.home_initial_lineup.starters
    ] == ["p1", "p2", "p3"]


def test_substitution_preserves_position_coordinates(match):
    perform(match)

    position = next(
        p for p in match.home_lineup.starters
        if p.player_id == "p4"
    )

    assert position.x == 0.5
    assert position.y == 0.5


def test_substitution_records_event_and_minute(match):
    event = perform(match)

    assert event.event_type == "substitution"
    assert event.player_id == "p3"
    assert event.related_player_id == "p4"
    assert event.official_minute == 60
    assert event.video_time_s == 3600
    assert event.notes == "Sustitución"
    assert match.events == [event]


def test_substitution_records_custom_reason(match):
    event = perform(
        match,
        reason="Lesión muscular",
    )

    assert event.notes == "Lesión muscular"


def test_substitution_uses_default_reason_when_empty(match):
    event = perform(match, reason="   ")

    assert event.notes == "Sustitución"


def test_substitution_rejects_player_not_on_field(match):
    with pytest.raises(ValueError, match="actualmente en el campo"):
        perform(
            match,
            outgoing_player_id="p4",
            incoming_player_id="p2",
        )

    assert match.events == []


def test_substitution_rejects_player_not_on_bench(match):
    with pytest.raises(ValueError, match="entre los suplentes"):
        perform(match, incoming_player_id="p2")

    assert match.events == []


def test_substitution_rejects_unconvoked_incoming_player(match):
    match.home_squad.remove("p4")

    with pytest.raises(ValueError, match="no pertenece a la convocatoria"):
        perform(match)

    assert match.events == []


@pytest.mark.parametrize(
    ("status_field", "message"),
    [
        ("is_available", "no disponible"),
        ("is_injured", "lesionado"),
        ("is_suspended", "sancionado"),
    ],
)
def test_substitution_rejects_unavailable_incoming_player(
    match,
    status_field,
    message,
):
    player = match.home_team.players[3]

    if status_field == "is_available":
        player.is_available = False
    else:
        setattr(player, status_field, True)

    with pytest.raises(ValueError, match=message):
        perform(match)

    assert match.events == []


def test_substitution_rejects_same_player(match):
    with pytest.raises(ValueError, match="mismo que sale"):
        perform(match, incoming_player_id="p3")

    assert match.events == []


def test_substitution_rejects_unknown_team(match):
    with pytest.raises(ValueError, match="no participa"):
        perform(match, team_id="unknown")


def test_substitution_rejects_duplicate_event_id(match):
    perform(match)

    with pytest.raises(ValueError, match="Ya existe"):
        perform(
            match,
            outgoing_player_id="p4",
            incoming_player_id="p3",
        )


def test_substitution_does_not_change_other_team(match):
    original_lineup = match.away_lineup

    perform(match)

    assert match.away_lineup is original_lineup


def test_archived_match_cannot_substitute(match):
    match.status = "archived"

    with pytest.raises(ValueError, match="archivado"):
        perform(match)

    assert match.events == []
    assert [p.player_id for p in match.home_lineup.starters] == [
        "p1",
        "p2",
        "p3",
    ]
