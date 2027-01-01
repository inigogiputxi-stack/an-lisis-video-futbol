
import json

from pitch_replay.domain.match_storage import MatchStorage
from pitch_replay.domain.models import Match, Player, Team


def create_match():
    home = Team(
        id="home",
        name="Equipo local",
        players=[
            Player("h1", "Jugador local 1", 1),
            Player("h2", "Jugador local 2", 2),
        ],
    )

    away = Team(
        id="away",
        name="Equipo visitante",
        players=[
            Player("a1", "Jugador visitante 1", 1),
            Player("a2", "Jugador visitante 2", 2),
        ],
    )

    return Match(
        id="match-001",
        home_team=home,
        away_team=away,
        home_squad=["h1", "h2"],
        away_squad=["a1"],
    )


def test_save_and_load_match_squads(tmp_path):
    storage = MatchStorage(tmp_path)
    match = create_match()

    storage.save_match(match)
    recovered = storage.load_match("match-001")

    assert recovered.home_squad == ["h1", "h2"]
    assert recovered.away_squad == ["a1"]


def test_saved_json_contains_both_squads(tmp_path):
    storage = MatchStorage(tmp_path)
    match = create_match()

    path = storage.save_match(match)
    data = json.loads(path.read_text(encoding="utf-8"))

    assert data["match"]["home_squad"] == ["h1", "h2"]
    assert data["match"]["away_squad"] == ["a1"]


def test_old_match_without_squads_loads_with_empty_squads(tmp_path):
    storage = MatchStorage(tmp_path)
    match = create_match()

    data = {
        "version": 1,
        "match": storage._match_to_dict(match),
    }

    del data["match"]["home_squad"]
    del data["match"]["away_squad"]

    path = tmp_path / "match-001.json"
    path.write_text(
        json.dumps(data, ensure_ascii=False),
        encoding="utf-8",
    )

    recovered = storage.load_match("match-001")

    assert recovered.home_squad == []
    assert recovered.away_squad == []


def test_squads_are_independent_after_loading(tmp_path):
    storage = MatchStorage(tmp_path)
    match = create_match()

    storage.save_match(match)
    recovered = storage.load_match("match-001")

    recovered.home_squad.append("new-player")

    assert match.home_squad == ["h1", "h2"]


def test_preserve_injured_and_suspended_status_in_match(tmp_path):
    storage = MatchStorage(tmp_path)
    match = create_match()

    match.home_team.players[0].is_injured = True
    match.home_team.players[1].is_suspended = True

    storage.save_match(match)
    recovered = storage.load_match("match-001")

    assert recovered.home_team.players[0].is_injured is True
    assert recovered.home_team.players[0].is_suspended is False
    assert recovered.home_team.players[1].is_injured is False
    assert recovered.home_team.players[1].is_suspended is True


def test_old_match_without_injury_fields_loads_correctly(tmp_path):
    storage = MatchStorage(tmp_path)
    match = create_match()

    data = {
        "version": 1,
        "match": storage._match_to_dict(match),
    }

    for team_key in ("home_team", "away_team"):
        for player in data["match"][team_key]["players"]:
            player.pop("is_injured", None)
            player.pop("is_suspended", None)

    path = tmp_path / "match-001.json"
    path.write_text(
        json.dumps(data, ensure_ascii=False),
        encoding="utf-8",
    )

    recovered = storage.load_match("match-001")

    for team in (recovered.home_team, recovered.away_team):
        for player in team.players:
            assert player.is_injured is False
            assert player.is_suspended is False
