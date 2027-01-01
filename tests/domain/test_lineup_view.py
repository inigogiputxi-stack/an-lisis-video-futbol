
import pytest

from pitch_replay.domain.lineup_view import get_team_lineup_view
from pitch_replay.domain.match_lineup_manager import set_match_lineup
from pitch_replay.domain.match_squad_manager import set_match_squad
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
                id="p1",
                name="Portero",
                shirt_number=1,
                position="Portero",
            ),
            Player(
                id="p2",
                name="Defensa",
                shirt_number=4,
                position="Defensa",
            ),
            Player(
                id="p3",
                name="Suplente",
                shirt_number=12,
                position="Centrocampista",
            ),
        ],
    )

    away = Team(
        id="away",
        name="Equipo visitante",
        players=[
            Player(
                id="p4",
                name="Visitante",
                shirt_number=9,
                position="Delantero",
            ),
        ],
    )

    match = Match(
        id="match-001",
        home_team=home,
        away_team=away,
    )

    set_match_squad(match, "home", ["p1", "p2", "p3"])
    set_match_squad(match, "away", ["p4"])

    return match


@pytest.fixture
def home_lineup():
    return Lineup(
        team_id="home",
        formation="4-3-3",
        starters=[
            LineupPosition("p1", 0.50, 0.92),
            LineupPosition("p2", 0.30, 0.75),
        ],
        substitutes=["p3"],
    )


def test_get_home_lineup_view(match, home_lineup):
    set_match_lineup(match, home_lineup)

    result = get_team_lineup_view(match, "home")

    assert result.team_id == "home"
    assert result.team_name == "Equipo local"
    assert result.formation == "4-3-3"
    assert len(result.starters) == 2
    assert len(result.substitutes) == 1


def test_starters_include_name_number_position_and_coordinates(
    match,
    home_lineup,
):
    set_match_lineup(match, home_lineup)

    result = get_team_lineup_view(match, "home")
    goalkeeper = result.starters[0]

    assert goalkeeper.player_id == "p1"
    assert goalkeeper.name == "Portero"
    assert goalkeeper.shirt_number == 1
    assert goalkeeper.position == "Portero"
    assert goalkeeper.x == 0.50
    assert goalkeeper.y == 0.92


def test_substitutes_include_name_and_number_without_coordinates(
    match,
    home_lineup,
):
    set_match_lineup(match, home_lineup)

    result = get_team_lineup_view(match, "home")
    substitute = result.substitutes[0]

    assert substitute.player_id == "p3"
    assert substitute.name == "Suplente"
    assert substitute.shirt_number == 12
    assert substitute.position == "Centrocampista"
    assert substitute.x is None
    assert substitute.y is None


def test_view_preserves_starter_order(match, home_lineup):
    set_match_lineup(match, home_lineup)

    result = get_team_lineup_view(match, "home")

    assert [
        player.player_id for player in result.starters
    ] == ["p1", "p2"]


def test_view_preserves_substitute_order(match):
    lineup = Lineup(
        team_id="home",
        formation="4-3-3",
        substitutes=["p3", "p2"],
    )

    set_match_lineup(match, lineup)

    result = get_team_lineup_view(match, "home")

    assert [
        player.player_id for player in result.substitutes
    ] == ["p3", "p2"]


def test_get_away_lineup_view(match):
    lineup = Lineup(
        team_id="away",
        formation="4-4-2",
        starters=[
            LineupPosition("p4", 0.50, 0.23),
        ],
    )

    set_match_lineup(match, lineup)

    result = get_team_lineup_view(match, "away")

    assert result.team_name == "Equipo visitante"
    assert result.formation == "4-4-2"
    assert result.starters[0].name == "Visitante"
    assert result.starters[0].shirt_number == 9


def test_missing_lineup_returns_none(match):
    assert get_team_lineup_view(match, "home") is None


def test_unknown_team_is_rejected(match):
    with pytest.raises(ValueError, match="no participa"):
        get_team_lineup_view(match, "unknown")


def test_missing_starter_in_roster_is_rejected(match):
    match.home_lineup = Lineup(
        team_id="home",
        formation="4-3-3",
        starters=[
            LineupPosition("unknown", 0.5, 0.5),
        ],
    )

    with pytest.raises(ValueError, match="titular"):
        get_team_lineup_view(match, "home")


def test_missing_substitute_in_roster_is_rejected(match):
    match.home_lineup = Lineup(
        team_id="home",
        formation="4-3-3",
        substitutes=["unknown"],
    )

    with pytest.raises(ValueError, match="suplente"):
        get_team_lineup_view(match, "home")


def test_view_does_not_modify_match(match, home_lineup):
    set_match_lineup(match, home_lineup)

    original_formation = match.home_lineup.formation
    original_starters = list(match.home_lineup.starters)
    original_substitutes = list(match.home_lineup.substitutes)

    get_team_lineup_view(match, "home")

    assert match.home_lineup.formation == original_formation
    assert match.home_lineup.starters == original_starters
    assert match.home_lineup.substitutes == original_substitutes
