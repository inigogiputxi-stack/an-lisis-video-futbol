

import json

import pytest

from pitch_replay.domain.models import Player, StaffMember, Team
from pitch_replay.domain.template_storage import (
    load_template_library,
    save_template_library,
)


@pytest.fixture
def teams():
    return [
        Team(
            id="team-001",
            name="Equipo principal",
            coach="Entrenador principal",
            colour="#0000FF",
            players=[
                Player(
                    id="p1",
                    name="Jugador Uno",
                    shirt_number=1,
                    position="Portero",
                ),
                Player(
                    id="p2",
                    name="Jugador Dos",
                    shirt_number=10,
                    position="Delantero",
                ),
            ],
            staff=[
                StaffMember(
                    id="staff-001",
                    name="Preparador físico",
                    role="Preparador físico",
                )
            ],
        ),
        Team(
            id="team-002",
            name="Equipo filial",
            players=[
                Player(
                    id="p3",
                    name="Jugador Tres",
                    shirt_number=5,
                )
            ],
        ),
    ]


def test_save_and_load_template_library(tmp_path, teams):
    path = tmp_path / "plantillas.json"

    save_template_library(path, teams, "team-001")

    loaded_teams, primary_team_id = load_template_library(path)

    assert primary_team_id == "team-001"
    assert len(loaded_teams) == 2


def test_player_data_is_preserved(tmp_path, teams):
    path = tmp_path / "plantillas.json"

    save_template_library(path, teams, "team-001")

    loaded_teams, _ = load_template_library(path)

    player = loaded_teams[0].players[1]

    assert player.id == "p2"
    assert player.name == "Jugador Dos"
    assert player.shirt_number == 10
    assert player.position == "Delantero"


def test_staff_data_is_preserved(tmp_path, teams):
    path = tmp_path / "plantillas.json"

    save_template_library(path, teams, "team-001")

    loaded_teams, _ = load_template_library(path)

    assert loaded_teams[0].coach == "Entrenador principal"
    assert loaded_teams[0].staff[0].name == "Preparador físico"


def test_secondary_team_is_preserved(tmp_path, teams):
    path = tmp_path / "plantillas.json"

    save_template_library(path, teams, "team-001")

    loaded_teams, _ = load_template_library(path)

    assert loaded_teams[1].id == "team-002"
    assert loaded_teams[1].name == "Equipo filial"


def test_missing_file_returns_empty_library(tmp_path):
    path = tmp_path / "inexistente.json"

    loaded_teams, primary_team_id = load_template_library(path)

    assert loaded_teams == []
    assert primary_team_id is None


def test_reject_more_than_five_teams(tmp_path):
    teams = [
        Team(id=f"team-{i}", name=f"Equipo {i}")
        for i in range(6)
    ]

    with pytest.raises(ValueError):
        save_template_library(
            tmp_path / "plantillas.json",
            teams,
            None,
        )


def test_reject_unknown_primary_team(tmp_path, teams):
    with pytest.raises(ValueError):
        save_template_library(
            tmp_path / "plantillas.json",
            teams,
            "team-inexistente",
        )


def test_reject_invalid_json(tmp_path):
    path = tmp_path / "plantillas.json"
    path.write_text("{archivo incorrecto", encoding="utf-8")

    with pytest.raises(ValueError):
        load_template_library(path)


def test_reject_unsupported_version(tmp_path):
    path = tmp_path / "plantillas.json"
    path.write_text(
        json.dumps({"version": 99, "teams": []}),
        encoding="utf-8",
    )

    with pytest.raises(ValueError):
        load_template_library(path)


def test_preserve_player_availability(tmp_path, teams):
    teams[0].players[0].is_available = False

    path = tmp_path / "plantillas.json"

    save_template_library(path, teams, "team-001")

    loaded_teams, _ = load_template_library(path)

    assert loaded_teams[0].players[0].is_available is False


def test_preserve_injured_and_suspended_status(tmp_path, teams):
    teams[0].players[0].is_injured = True
    teams[0].players[1].is_suspended = True

    path = tmp_path / "plantillas.json"

    save_template_library(path, teams, "team-001")

    loaded_teams, _ = load_template_library(path)

    assert loaded_teams[0].players[0].is_injured is True
    assert loaded_teams[0].players[0].is_suspended is False
    assert loaded_teams[0].players[1].is_injured is False
    assert loaded_teams[0].players[1].is_suspended is True


def test_old_template_without_injury_fields_loads_correctly(
    tmp_path,
    teams,
):
    path = tmp_path / "plantillas.json"

    save_template_library(path, teams, "team-001")

    data = json.loads(path.read_text(encoding="utf-8"))

    for team in data["teams"]:
        for player in team["players"]:
            player.pop("is_injured", None)
            player.pop("is_suspended", None)

    path.write_text(
        json.dumps(data, ensure_ascii=False),
        encoding="utf-8",
    )

    loaded_teams, _ = load_template_library(path)

    for team in loaded_teams:
        for player in team.players:
            assert player.is_injured is False
            assert player.is_suspended is False
