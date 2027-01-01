
import pytest

from pitch_replay.domain.match_lifecycle import change_match_status
from pitch_replay.domain.match_lineup_manager import (
    get_match_lineup,
    remove_match_lineup,
    set_match_lineup,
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

    return Match(
        id="match-001",
        home_team=home,
        away_team=away,
        home_squad=["p1", "p2", "p3"],
        away_squad=["p4"],
    )


@pytest.fixture
def lineup():
    return Lineup(
        team_id="home",
        formation="4-3-3",
        starters=[
            LineupPosition("p1", 0.5, 0.1),
            LineupPosition("p2", 0.3, 0.5),
        ],
        substitutes=["p3"],
    )


def archive_match(match):
    change_match_status(match, "in_progress")
    change_match_status(match, "completed")
    change_match_status(match, "archived")


def test_assign_home_lineup(match, lineup):
    result = set_match_lineup(match, lineup)

    assert match.home_lineup is not None
    assert match.home_lineup.formation == "4-3-3"
    assert result.team_id == "home"


def test_assign_away_lineup(match):
    lineup = Lineup(
        team_id="away",
        formation="4-4-2",
        starters=[
            LineupPosition("p4", 0.5, 0.5),
        ],
    )

    set_match_lineup(match, lineup)

    assert match.away_lineup.formation == "4-4-2"


def test_get_existing_lineup(match, lineup):
    set_match_lineup(match, lineup)

    result = get_match_lineup(match, "home")

    assert result.formation == "4-3-3"


def test_get_missing_lineup(match):
    assert get_match_lineup(match, "home") is None


def test_reject_unknown_team(match):
    lineup = Lineup(
        team_id="unknown",
        formation="4-3-3",
    )

    with pytest.raises(ValueError, match="no participa"):
        set_match_lineup(match, lineup)


def test_reject_starter_outside_roster(match):
    lineup = Lineup(
        team_id="home",
        formation="4-3-3",
        starters=[
            LineupPosition("unknown", 0.5, 0.5),
        ],
    )

    with pytest.raises(ValueError, match="titular no pertenece"):
        set_match_lineup(match, lineup)


def test_reject_substitute_outside_roster(match):
    lineup = Lineup(
        team_id="home",
        formation="4-3-3",
        substitutes=["unknown"],
    )

    with pytest.raises(ValueError, match="suplente no pertenece"):
        set_match_lineup(match, lineup)


def test_reject_unconvoked_starter(match):
    match.home_squad.remove("p1")

    lineup = Lineup(
        team_id="home",
        formation="4-3-3",
        starters=[
            LineupPosition("p1", 0.5, 0.5),
        ],
    )

    with pytest.raises(ValueError, match="no está convocado"):
        set_match_lineup(match, lineup)

    assert match.home_lineup is None


def test_reject_unconvoked_substitute(match):
    match.home_squad.remove("p3")

    lineup = Lineup(
        team_id="home",
        formation="4-3-3",
        substitutes=["p3"],
    )

    with pytest.raises(ValueError, match="no está convocado"):
        set_match_lineup(match, lineup)

    assert match.home_lineup is None


def test_reject_duplicate_starters(match):
    lineup = Lineup(
        team_id="home",
        formation="4-3-3",
        starters=[
            LineupPosition("p1", 0.5, 0.1),
            LineupPosition("p1", 0.5, 0.5),
        ],
    )

    with pytest.raises(ValueError, match="titulares repetidos"):
        set_match_lineup(match, lineup)


def test_reject_duplicate_substitutes(match):
    lineup = Lineup(
        team_id="home",
        formation="4-3-3",
        substitutes=["p3", "p3"],
    )

    with pytest.raises(ValueError, match="suplentes repetidos"):
        set_match_lineup(match, lineup)


def test_reject_player_as_starter_and_substitute(match):
    lineup = Lineup(
        team_id="home",
        formation="4-3-3",
        starters=[
            LineupPosition("p1", 0.5, 0.1),
        ],
        substitutes=["p1"],
    )

    with pytest.raises(ValueError, match="titular y suplente"):
        set_match_lineup(match, lineup)


def test_saved_lineup_is_independent(match, lineup):
    set_match_lineup(match, lineup)

    lineup.formation = "4-4-2"

    assert match.home_lineup.formation == "4-3-3"


@pytest.mark.parametrize(
    ("status_field", "error_message"),
    [
        ("is_injured", "lesionado"),
        ("is_suspended", "sancionado"),
    ],
)
def test_reject_injured_or_suspended_starter(
    match,
    status_field,
    error_message,
):
    setattr(match.home_team.players[0], status_field, True)

    lineup = Lineup(
        team_id="home",
        formation="4-3-3",
        starters=[
            LineupPosition("p1", 0.5, 0.1),
        ],
    )

    with pytest.raises(ValueError, match=error_message):
        set_match_lineup(match, lineup)

    assert match.home_lineup is None


@pytest.mark.parametrize(
    ("status_field", "error_message"),
    [
        ("is_injured", "lesionado"),
        ("is_suspended", "sancionado"),
    ],
)
def test_reject_injured_or_suspended_substitute(
    match,
    status_field,
    error_message,
):
    setattr(match.home_team.players[2], status_field, True)

    lineup = Lineup(
        team_id="home",
        formation="4-3-3",
        substitutes=["p3"],
    )

    with pytest.raises(ValueError, match=error_message):
        set_match_lineup(match, lineup)

    assert match.home_lineup is None


def test_reject_unavailable_starter(match):
    match.home_team.players[0].is_available = False

    lineup = Lineup(
        team_id="home",
        formation="4-3-3",
        starters=[
            LineupPosition("p1", 0.5, 0.1),
        ],
    )

    with pytest.raises(ValueError, match="no disponible"):
        set_match_lineup(match, lineup)


def test_reject_unavailable_substitute(match):
    match.home_team.players[2].is_available = False

    lineup = Lineup(
        team_id="home",
        formation="4-3-3",
        substitutes=["p3"],
    )

    with pytest.raises(ValueError, match="no disponible"):
        set_match_lineup(match, lineup)


def test_failed_lineup_change_preserves_previous_lineup(
    match,
    lineup,
):
    set_match_lineup(match, lineup)

    match.home_team.players[0].is_injured = True

    replacement = Lineup(
        team_id="home",
        formation="4-4-2",
        starters=[
            LineupPosition("p1", 0.5, 0.1),
        ],
    )

    with pytest.raises(ValueError, match="lesionado"):
        set_match_lineup(match, replacement)

    assert match.home_lineup.formation == "4-3-3"
    assert match.home_lineup.starters[0].player_id == "p1"
    assert match.home_lineup.substitutes == ["p3"]


def test_remove_lineup(match, lineup):
    set_match_lineup(match, lineup)

    removed = remove_match_lineup(match, "home")

    assert removed.formation == "4-3-3"
    assert match.home_lineup is None


def test_remove_missing_lineup(match):
    with pytest.raises(ValueError, match="todavía no tiene"):
        remove_match_lineup(match, "home")


def test_archived_match_cannot_change_lineup(match, lineup):
    archive_match(match)

    with pytest.raises(ValueError, match="archivado"):
        set_match_lineup(match, lineup)


def test_archived_match_cannot_remove_lineup(match, lineup):
    set_match_lineup(match, lineup)
    archive_match(match)

    with pytest.raises(ValueError, match="archivado"):
        remove_match_lineup(match, "home")
