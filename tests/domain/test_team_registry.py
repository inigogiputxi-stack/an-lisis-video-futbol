
import pytest

from pitch_replay.domain.models import Player, Team
from pitch_replay.domain.team_registry import TeamRegistry


@pytest.fixture
def registry():
    result = TeamRegistry()

    team = Team(
        id="team-001",
        name="Equipo local",
        players=[
            Player(id="p1", name="Jugador 1", shirt_number=1),
            Player(id="p2", name="Jugador 2", shirt_number=2),
        ],
    )

    result.add_team(team)
    return result


def test_add_and_get_team(registry):
    team = registry.get_team("team-001")

    assert team.name == "Equipo local"
    assert len(team.players) == 2


def test_reject_duplicate_team_id(registry):
    duplicate = Team(id="team-001", name="Otro equipo")

    with pytest.raises(ValueError):
        registry.add_team(duplicate)


def test_get_all_teams_sorted_by_name(registry):
    registry.add_team(Team(id="team-002", name="Atlético"))

    teams = registry.get_all_teams()

    assert [team.name for team in teams] == [
        "Atlético",
        "Equipo local",
    ]


def test_add_player(registry):
    player = Player(
        id="p3",
        name="Jugador 3",
        shirt_number=3,
    )

    registry.add_player("team-001", player)

    assert len(registry.get_team("team-001").players) == 3


def test_reject_duplicate_player_id(registry):
    player = Player(
        id="p1",
        name="Otro jugador",
        shirt_number=10,
    )

    with pytest.raises(ValueError):
        registry.add_player("team-001", player)


def test_reject_duplicate_shirt_number(registry):
    player = Player(
        id="p3",
        name="Jugador 3",
        shirt_number=1,
    )

    with pytest.raises(ValueError):
        registry.add_player("team-001", player)


def test_remove_player(registry):
    removed = registry.remove_player("team-001", "p1")

    assert removed.name == "Jugador 1"
    assert [p.id for p in registry.get_team("team-001").players] == ["p2"]


def test_remove_unknown_player(registry):
    with pytest.raises(ValueError):
        registry.remove_player("team-001", "unknown")


def test_update_player(registry):
    updated = Player(
        id="p1",
        name="Jugador actualizado",
        shirt_number=10,
    )

    registry.update_player("team-001", updated)

    player = registry.get_team("team-001").players[0]

    assert player.name == "Jugador actualizado"
    assert player.shirt_number == 10


def test_update_player_rejects_duplicate_shirt_number(registry):
    updated = Player(
        id="p1",
        name="Jugador actualizado",
        shirt_number=2,
    )

    with pytest.raises(ValueError):
        registry.update_player("team-001", updated)


def test_remove_team(registry):
    removed = registry.remove_team("team-001")

    assert removed.name == "Equipo local"
    assert registry.get_all_teams() == []


def test_get_unknown_team(registry):
    with pytest.raises(ValueError):
        registry.get_team("unknown")
