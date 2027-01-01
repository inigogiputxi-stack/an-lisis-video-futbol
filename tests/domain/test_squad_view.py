
import pytest

from pitch_replay.domain.match_squad_manager import set_match_squad
from pitch_replay.domain.models import Match, Player, Team
from pitch_replay.domain.squad_view import (
    SquadPlayerView,
    TeamSquadView,
    get_team_squad_view,
)


@pytest.fixture
def match():
    home = Team(
        id="home",
        name="Equipo local",
        players=[
            Player(
                id="h1",
                name="Jugador Uno",
                shirt_number=10,
                position="Delantero",
            ),
            Player(
                id="h2",
                name="Jugador Dos",
                shirt_number=5,
                position="Defensa",
            ),
        ],
    )

    away = Team(
        id="away",
        name="Equipo visitante",
        players=[
            Player(
                id="a1",
                name="Jugador Visitante",
                shirt_number=7,
                position="Centrocampista",
            ),
        ],
    )

    return Match(
        id="match-001",
        home_team=home,
        away_team=away,
    )


def test_get_home_squad_view(match):
    set_match_squad(match, "home", ["h1", "h2"])

    result = get_team_squad_view(match, "home")

    assert isinstance(result, TeamSquadView)
    assert result.team_id == "home"
    assert result.team_name == "Equipo local"
    assert result.player_count == 2


def test_squad_view_contains_player_information(match):
    set_match_squad(match, "home", ["h1"])

    result = get_team_squad_view(match, "home")

    player = result.players[0]

    assert isinstance(player, SquadPlayerView)
    assert player.player_id == "h1"
    assert player.name == "Jugador Uno"
    assert player.shirt_number == 10
    assert player.position == "Delantero"
    assert player.is_available is True


def test_squad_view_preserves_squad_order(match):
    set_match_squad(match, "home", ["h2", "h1"])

    result = get_team_squad_view(match, "home")

    assert [player.player_id for player in result.players] == [
        "h2",
        "h1",
    ]


def test_get_away_squad_view(match):
    set_match_squad(match, "away", ["a1"])

    result = get_team_squad_view(match, "away")

    assert result.team_name == "Equipo visitante"
    assert result.player_count == 1
    assert result.players[0].name == "Jugador Visitante"


def test_empty_squad_view(match):
    result = get_team_squad_view(match, "home")

    assert result.player_count == 0
    assert result.players == ()


def test_unknown_team_is_rejected(match):
    with pytest.raises(ValueError, match="no participa"):
        get_team_squad_view(match, "unknown")


def test_squad_view_does_not_modify_match(match):
    set_match_squad(match, "home", ["h1"])

    original_name = match.home_team.players[0].name

    get_team_squad_view(match, "home")

    assert match.home_team.players[0].name == original_name
    assert match.home_squad == ["h1"]


def test_squad_view_is_immutable(match):
    set_match_squad(match, "home", ["h1"])

    result = get_team_squad_view(match, "home")

    with pytest.raises(AttributeError):
        result.team_name = "Otro nombre"

    with pytest.raises(AttributeError):
        result.players[0].name = "Otro jugador"


def test_unavailable_player_is_included_with_status(match):
    match.home_team.players[0].is_available = False
    set_match_squad(match, "home", ["h1"])

    result = get_team_squad_view(match, "home")

    assert result.players[0].is_available is False
