
import pytest

from pitch_replay.domain.match_lineup_manager import (
    set_match_lineup,
)
from pitch_replay.domain.match_squad_manager import (
    add_player_to_squad,
    get_match_squad,
    get_match_squad_players,
    remove_player_from_squad,
    set_match_squad,
)
from pitch_replay.domain.match_lifecycle import change_match_status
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
            Player(
                id=f"h{number}",
                name=f"Local {number}",
                shirt_number=number,
            )
            for number in range(1, 16)
        ],
    )

    away = Team(
        id="away",
        name="Equipo visitante",
        players=[
            Player(
                id=f"a{number}",
                name=f"Visitante {number}",
                shirt_number=number,
            )
            for number in range(1, 16)
        ],
    )

    return Match(
        id="match-001",
        home_team=home,
        away_team=away,
    )


def archive_match(match):
    change_match_status(match, "in_progress")
    change_match_status(match, "completed")
    change_match_status(match, "archived")


def test_set_home_squad(match):
    result = set_match_squad(
        match,
        "home",
        ["h1", "h2", "h3"],
    )

    assert result == ["h1", "h2", "h3"]
    assert match.home_squad == ["h1", "h2", "h3"]


def test_set_away_squad(match):
    result = set_match_squad(
        match,
        "away",
        ["a1", "a2"],
    )

    assert result == ["a1", "a2"]
    assert match.away_squad == ["a1", "a2"]


def test_set_squad_rejects_duplicate_players(match):
    with pytest.raises(ValueError, match="duplicados"):
        set_match_squad(
            match,
            "home",
            ["h1", "h1"],
        )


def test_set_squad_rejects_player_outside_roster(match):
    with pytest.raises(ValueError, match="no pertenece"):
        set_match_squad(
            match,
            "home",
            ["unknown"],
        )


def test_set_squad_rejects_unavailable_player(match):
    match.home_team.players[0].is_available = False

    with pytest.raises(ValueError, match="no disponible"):
        set_match_squad(
            match,
            "home",
            ["h1"],
        )


@pytest.mark.parametrize(
    ("status_field", "error_message"),
    [
        ("is_injured", "lesionado"),
        ("is_suspended", "sancionado"),
    ],
)
def test_set_squad_rejects_injured_or_suspended_player(
    match,
    status_field,
    error_message,
):
    setattr(match.home_team.players[0], status_field, True)

    with pytest.raises(ValueError, match=error_message):
        set_match_squad(
            match,
            "home",
            ["h1"],
        )

    assert match.home_squad == []


def test_add_player_to_squad(match):
    set_match_squad(match, "home", ["h1"])

    result = add_player_to_squad(match, "home", "h2")

    assert result == ["h1", "h2"]


def test_add_player_rejects_existing_player(match):
    set_match_squad(match, "home", ["h1"])

    with pytest.raises(ValueError, match="ya está convocado"):
        add_player_to_squad(match, "home", "h1")


def test_add_player_rejects_unknown_player(match):
    with pytest.raises(ValueError, match="no pertenece"):
        add_player_to_squad(match, "home", "unknown")


@pytest.mark.parametrize(
    ("status_field", "error_message"),
    [
        ("is_injured", "lesionado"),
        ("is_suspended", "sancionado"),
    ],
)
def test_add_player_rejects_injured_or_suspended_player(
    match,
    status_field,
    error_message,
):
    set_match_squad(match, "home", ["h1"])
    setattr(match.home_team.players[1], status_field, True)

    with pytest.raises(ValueError, match=error_message):
        add_player_to_squad(match, "home", "h2")

    assert match.home_squad == ["h1"]


def test_remove_player_from_squad(match):
    set_match_squad(match, "home", ["h1", "h2"])

    result = remove_player_from_squad(match, "home", "h1")

    assert result == ["h2"]
    assert match.home_squad == ["h2"]


def test_remove_player_rejects_player_not_convoked(match):
    with pytest.raises(ValueError, match="no está convocado"):
        remove_player_from_squad(match, "home", "h1")


def test_get_match_squad_returns_copy(match):
    set_match_squad(match, "home", ["h1"])

    result = get_match_squad(match, "home")
    result.append("h2")

    assert match.home_squad == ["h1"]


def test_get_match_squad_players_returns_players(match):
    set_match_squad(match, "home", ["h2", "h1"])

    players = get_match_squad_players(match, "home")

    assert [player.id for player in players] == ["h2", "h1"]
    assert players[0].name == "Local 2"


def test_squad_players_are_independent_copies(match):
    set_match_squad(match, "home", ["h1"])

    players = get_match_squad_players(match, "home")
    players[0].name = "Nombre modificado"

    assert match.home_team.players[0].name == "Local 1"


def test_squad_rejects_unknown_team(match):
    with pytest.raises(ValueError, match="no participa"):
        set_match_squad(match, "unknown", ["h1"])


def test_archived_match_cannot_change_squad(match):
    archive_match(match)

    with pytest.raises(ValueError, match="archivado"):
        set_match_squad(match, "home", ["h1"])


def test_squad_cannot_exclude_existing_starter(match):
    set_match_squad(match, "home", ["h1", "h2"])

    lineup = Lineup(
        team_id="home",
        formation="4-3-3",
        starters=[
            LineupPosition("h1", 0.5, 0.9),
        ],
    )

    set_match_lineup(match, lineup)

    with pytest.raises(ValueError, match="alineación"):
        set_match_squad(match, "home", ["h2"])


def test_squad_cannot_exclude_existing_substitute(match):
    set_match_squad(match, "home", ["h1", "h2"])

    lineup = Lineup(
        team_id="home",
        formation="4-3-3",
        substitutes=["h2"],
    )

    set_match_lineup(match, lineup)

    with pytest.raises(ValueError, match="alineación"):
        set_match_squad(match, "home", ["h1"])


def test_cannot_remove_player_in_starting_lineup(match):
    set_match_squad(match, "home", ["h1", "h2"])

    lineup = Lineup(
        team_id="home",
        formation="4-3-3",
        starters=[
            LineupPosition("h1", 0.5, 0.9),
        ],
    )

    set_match_lineup(match, lineup)

    with pytest.raises(ValueError, match="alineación"):
        remove_player_from_squad(match, "home", "h1")


def test_cannot_remove_player_in_substitutes(match):
    set_match_squad(match, "home", ["h1", "h2"])

    lineup = Lineup(
        team_id="home",
        formation="4-3-3",
        substitutes=["h2"],
    )

    set_match_lineup(match, lineup)

    with pytest.raises(ValueError, match="alineación"):
        remove_player_from_squad(match, "home", "h2")


def test_empty_squad_is_allowed(match):
    result = set_match_squad(match, "home", [])

    assert result == []
    assert match.home_squad == []


def test_empty_squad_does_not_change_other_team(match):
    set_match_squad(match, "away", ["a1"])

    set_match_squad(match, "home", [])

    assert match.home_squad == []
    assert match.away_squad == ["a1"]
