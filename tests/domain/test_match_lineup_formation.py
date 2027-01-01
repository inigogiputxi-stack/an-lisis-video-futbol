
import pytest

from pitch_replay.domain.match_lifecycle import change_match_status
from pitch_replay.domain.match_lineup_manager import (
    get_match_lineup,
    set_match_lineup,
    set_match_lineup_formation,
)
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
                id=f"p{number}",
                name=f"Jugador {number}",
                shirt_number=number,
            )
            for number in range(1, 13)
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
            for number in range(1, 12)
        ],
    )

    return Match(
        id="match-001",
        home_team=home,
        away_team=away,
    )


@pytest.fixture
def starter_ids():
    return [f"p{number}" for number in range(1, 12)]


@pytest.fixture
def home_squad(match):
    player_ids = [player.id for player in match.home_team.players]
    set_match_squad(match, "home", player_ids)
    return player_ids


def archive_match(match):
    change_match_status(match, "in_progress")
    change_match_status(match, "completed")
    change_match_status(match, "archived")


@pytest.mark.parametrize(
    "formation",
    ["4-3-3", "4-4-2", "4-2-3-1", "3-5-2"],
)
def test_create_lineup_with_formation(
    match,
    starter_ids,
    home_squad,
    formation,
):
    lineup = set_match_lineup_formation(
        match,
        "home",
        formation,
        starter_ids,
    )

    assert lineup.formation == formation
    assert len(lineup.starters) == 11
    assert [
        position.player_id for position in lineup.starters
    ] == starter_ids


def test_formation_assigns_correct_coordinates(
    match,
    starter_ids,
    home_squad,
):
    lineup = set_match_lineup_formation(
        match,
        "home",
        "4-3-3",
        starter_ids,
    )

    goalkeeper = lineup.starters[0]

    assert goalkeeper.player_id == "p1"
    assert goalkeeper.x == 0.50
    assert goalkeeper.y == 0.92


def test_formation_can_be_created_for_away_team(match):
    starter_ids = [f"a{number}" for number in range(1, 12)]
    set_match_squad(match, "away", starter_ids)

    lineup = set_match_lineup_formation(
        match,
        "away",
        "4-4-2",
        starter_ids,
    )

    assert match.away_lineup.formation == "4-4-2"
    assert len(lineup.starters) == 11


def test_formation_preserves_existing_substitutes(
    match,
    starter_ids,
    home_squad,
):
    initial_lineup = Lineup(
        team_id="home",
        formation="4-3-3",
        substitutes=["p12"],
    )

    set_match_lineup(match, initial_lineup)

    updated = set_match_lineup_formation(
        match,
        "home",
        "4-4-2",
        starter_ids,
    )

    assert updated.substitutes == ["p12"]


def test_formation_accepts_new_substitutes(
    match,
    starter_ids,
    home_squad,
):
    lineup = set_match_lineup_formation(
        match,
        "home",
        "4-3-3",
        starter_ids,
        substitutes=["p12"],
    )

    assert lineup.substitutes == ["p12"]


def test_formation_rejects_unknown_system(
    match,
    starter_ids,
    home_squad,
):
    with pytest.raises(ValueError, match="no disponible"):
        set_match_lineup_formation(
            match,
            "home",
            "5-5-0",
            starter_ids,
        )


def test_formation_rejects_wrong_number_of_starters(
    match,
    home_squad,
):
    with pytest.raises(ValueError, match="exactamente 11"):
        set_match_lineup_formation(
            match,
            "home",
            "4-3-3",
            ["p1", "p2", "p3"],
        )


def test_formation_rejects_duplicate_starters(
    match,
    home_squad,
):
    starter_ids = [f"p{number}" for number in range(1, 11)]
    starter_ids.append("p1")

    with pytest.raises(ValueError, match="repetidos"):
        set_match_lineup_formation(
            match,
            "home",
            "4-3-3",
            starter_ids,
        )


def test_formation_rejects_player_outside_roster(
    match,
    home_squad,
):
    starter_ids = [f"p{number}" for number in range(1, 11)]
    starter_ids.append("unknown")

    with pytest.raises(ValueError, match="no pertenece"):
        set_match_lineup_formation(
            match,
            "home",
            "4-3-3",
            starter_ids,
        )


def test_formation_rejects_starter_also_as_substitute(
    match,
    starter_ids,
    home_squad,
):
    with pytest.raises(ValueError, match="titular y suplente"):
        set_match_lineup_formation(
            match,
            "home",
            "4-3-3",
            starter_ids,
            substitutes=["p1"],
        )


def test_formation_rejects_duplicate_substitutes(
    match,
    starter_ids,
    home_squad,
):
    with pytest.raises(ValueError, match="suplentes repetidos"):
        set_match_lineup_formation(
            match,
            "home",
            "4-3-3",
            starter_ids,
            substitutes=["p12", "p12"],
        )


def test_unknown_team_is_rejected(match, starter_ids):
    with pytest.raises(ValueError, match="no participa"):
        set_match_lineup_formation(
            match,
            "unknown",
            "4-3-3",
            starter_ids,
        )


def test_archived_match_cannot_change_formation(
    match,
    starter_ids,
    home_squad,
):
    archive_match(match)

    with pytest.raises(ValueError, match="archivado"):
        set_match_lineup_formation(
            match,
            "home",
            "4-3-3",
            starter_ids,
        )


def test_invalid_formation_does_not_replace_existing_lineup(
    match,
    starter_ids,
    home_squad,
):
    original = Lineup(
        team_id="home",
        formation="4-4-2",
        starters=[
            LineupPosition("p1", 0.5, 0.5),
        ],
    )

    set_match_lineup(match, original)

    with pytest.raises(ValueError):
        set_match_lineup_formation(
            match,
            "home",
            "5-5-0",
            starter_ids,
        )

    current = get_match_lineup(match, "home")

    assert current.formation == "4-4-2"
    assert len(current.starters) == 1
