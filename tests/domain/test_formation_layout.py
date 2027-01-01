
import pytest

from pitch_replay.domain.formation_layout import (
    FORMATION_PRESETS,
    create_starters_for_formation,
    get_formation_positions,
)


@pytest.mark.parametrize(
    "formation",
    ["4-3-3", "4-4-2", "4-2-3-1", "3-5-2"],
)
def test_available_formations_have_eleven_positions(formation):
    positions = get_formation_positions(formation)

    assert len(positions) == 11


@pytest.mark.parametrize(
    "formation",
    ["4-3-3", "4-4-2", "4-2-3-1", "3-5-2"],
)
def test_all_formation_coordinates_are_valid(formation):
    positions = get_formation_positions(formation)

    for x, y in positions:
        assert 0 <= x <= 1
        assert 0 <= y <= 1


def test_all_presets_have_eleven_positions():
    for positions in FORMATION_PRESETS.values():
        assert len(positions) == 11


def test_unknown_formation_is_rejected():
    with pytest.raises(ValueError, match="no disponible"):
        get_formation_positions("5-5-0")


def test_formation_with_whitespace_is_accepted():
    positions = get_formation_positions(" 4-3-3 ")

    assert len(positions) == 11


def test_create_starters_for_formation():
    player_ids = [f"player-{number}" for number in range(1, 12)]

    starters = create_starters_for_formation(
        "4-3-3",
        player_ids,
    )

    assert len(starters) == 11
    assert starters[0].player_id == "player-1"
    assert starters[0].x == 0.50
    assert starters[0].y == 0.92
    assert starters[10].player_id == "player-11"


def test_reject_ten_starters():
    player_ids = [f"player-{number}" for number in range(1, 11)]

    with pytest.raises(ValueError, match="exactamente 11"):
        create_starters_for_formation("4-3-3", player_ids)


def test_reject_twelve_starters():
    player_ids = [f"player-{number}" for number in range(1, 13)]

    with pytest.raises(ValueError, match="exactamente 11"):
        create_starters_for_formation("4-3-3", player_ids)


def test_reject_duplicate_players():
    player_ids = [f"player-{number}" for number in range(1, 11)]
    player_ids.append("player-1")

    with pytest.raises(ValueError, match="repetidos"):
        create_starters_for_formation("4-3-3", player_ids)


def test_reject_empty_player_id():
    player_ids = [f"player-{number}" for number in range(1, 11)]
    player_ids.append("")

    with pytest.raises(ValueError, match="identificador"):
        create_starters_for_formation("4-3-3", player_ids)


def test_player_order_determines_position():
    player_ids = [f"player-{number}" for number in range(1, 12)]

    starters = create_starters_for_formation(
        "4-4-2",
        player_ids,
    )

    expected_positions = get_formation_positions("4-4-2")

    for starter, expected in zip(starters, expected_positions):
        assert (starter.x, starter.y) == expected
