
import json

import pytest

from pitch_replay.domain.match_storage import MatchStorage
from pitch_replay.domain.models import Match, Player, Team


def create_match(status="created"):
    home = Team(
        id="home",
        name="Equipo local",
        players=[
            Player(
                id="home-player-1",
                name="Jugador local",
                shirt_number=10,
            )
        ],
        coach="Entrenador local",
    )

    away = Team(
        id="away",
        name="Equipo visitante",
        players=[
            Player(
                id="away-player-1",
                name="Jugador visitante",
                shirt_number=9,
            )
        ],
        coach="Entrenador visitante",
    )

    return Match(
        id="match-001",
        home_team=home,
        away_team=away,
        competition="Liga",
        matchday="Jornada 1",
        date="2027-01-01",
        kickoff_time="18:00",
        venue="Campo principal",
        referee="Árbitro principal",
        assistant_referees=["Asistente 1", "Asistente 2"],
        status=status,
    )


def test_save_and_load_match(tmp_path):
    storage = MatchStorage(tmp_path)
    original = create_match()

    storage.save_match(original)
    recovered = storage.load_match("match-001")

    assert recovered.id == original.id
    assert recovered.home_team.name == "Equipo local"
    assert recovered.away_team.name == "Equipo visitante"
    assert recovered.competition == "Liga"
    assert recovered.matchday == "Jornada 1"
    assert recovered.date == "2027-01-01"
    assert recovered.kickoff_time == "18:00"
    assert recovered.venue == "Campo principal"
    assert recovered.referee == "Árbitro principal"
    assert recovered.assistant_referees == [
        "Asistente 1",
        "Asistente 2",
    ]


@pytest.mark.parametrize(
    "status",
    [
        "created",
        "in_progress",
        "completed",
        "archived",
    ],
)
def test_save_and_load_match_status(tmp_path, status):
    storage = MatchStorage(tmp_path)
    match = create_match(status=status)

    storage.save_match(match)
    recovered = storage.load_match("match-001")

    assert recovered.status == status


def test_saved_json_contains_match_status(tmp_path):
    storage = MatchStorage(tmp_path)
    match = create_match(status="in_progress")

    path = storage.save_match(match)
    data = json.loads(path.read_text(encoding="utf-8"))

    assert data["match"]["status"] == "in_progress"


def test_old_match_without_status_defaults_to_created(tmp_path):
    storage = MatchStorage(tmp_path)
    match = create_match()

    data = {
        "version": 1,
        "match": storage._match_to_dict(match),
    }

    del data["match"]["status"]

    tmp_path.mkdir(parents=True, exist_ok=True)
    path = tmp_path / "match-001.json"
    path.write_text(
        json.dumps(data, ensure_ascii=False),
        encoding="utf-8",
    )

    recovered = storage.load_match("match-001")

    assert recovered.status == "created"


def test_loaded_objects_are_independent(tmp_path):
    storage = MatchStorage(tmp_path)
    original = create_match()

    storage.save_match(original)
    recovered = storage.load_match("match-001")

    recovered.home_team.name = "Nombre modificado"
    recovered.home_team.players[0].name = "Jugador modificado"

    assert original.home_team.name == "Equipo local"
    assert original.home_team.players[0].name == "Jugador local"


def test_save_match_updates_existing_file(tmp_path):
    storage = MatchStorage(tmp_path)
    match = create_match()

    storage.save_match(match)

    match.status = "completed"
    storage.save_match(match)

    recovered = storage.load_match("match-001")

    assert recovered.status == "completed"
    assert len(storage.list_matches()) == 1


def test_list_matches_returns_saved_matches(tmp_path):
    storage = MatchStorage(tmp_path)

    first = create_match()
    storage.save_match(first)

    second = create_match()
    second.id = "match-002"
    second.date = "2027-01-02"
    storage.save_match(second)

    matches = storage.list_matches()

    assert len(matches) == 2
    assert matches[0].id == "match-001"
    assert matches[1].id == "match-002"


def test_list_matches_returns_empty_when_directory_does_not_exist(
    tmp_path,
):
    storage = MatchStorage(tmp_path / "nonexistent")

    assert storage.list_matches() == []


def test_load_unknown_match_raises_error(tmp_path):
    storage = MatchStorage(tmp_path)

    with pytest.raises(FileNotFoundError):
        storage.load_match("unknown")


def test_invalid_match_id_is_rejected(tmp_path):
    storage = MatchStorage(tmp_path)

    with pytest.raises(ValueError, match="identificador"):
        storage.load_match("../invalid")


def test_invalid_json_is_rejected(tmp_path):
    storage = MatchStorage(tmp_path)
    tmp_path.mkdir(parents=True, exist_ok=True)

    path = tmp_path / "match-001.json"
    path.write_text("{invalid json", encoding="utf-8")

    with pytest.raises(ValueError, match="datos válidos"):
        storage.load_match("match-001")


def test_incompatible_file_version_is_rejected(tmp_path):
    storage = MatchStorage(tmp_path)
    tmp_path.mkdir(parents=True, exist_ok=True)

    path = tmp_path / "match-001.json"
    path.write_text(
        json.dumps({"version": 999, "match": {}}),
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="versión"):
        storage.load_match("match-001")

