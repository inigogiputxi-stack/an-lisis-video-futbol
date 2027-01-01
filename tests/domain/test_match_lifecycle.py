
import pytest

from pitch_replay.domain.match_lifecycle import (
    change_match_status,
    get_allowed_transitions,
)
from pitch_replay.domain.models import Match, Player, Team


def create_match():
    home = Team(
        id="home",
        name="Equipo local",
        players=[
            Player(
                id="p1",
                name="Jugador local",
                shirt_number=10,
            )
        ],
    )

    away = Team(
        id="away",
        name="Equipo visitante",
        players=[
            Player(
                id="p2",
                name="Jugador visitante",
                shirt_number=9,
            )
        ],
    )

    return Match(
        id="match-001",
        home_team=home,
        away_team=away,
    )


def test_new_match_starts_as_created():
    match = create_match()

    assert match.status == "created"


def test_created_match_can_start():
    match = create_match()

    change_match_status(match, "in_progress")

    assert match.status == "in_progress"


def test_in_progress_match_can_be_completed():
    match = create_match()

    change_match_status(match, "in_progress")
    change_match_status(match, "completed")

    assert match.status == "completed"


def test_completed_match_can_be_reopened():
    match = create_match()

    change_match_status(match, "in_progress")
    change_match_status(match, "completed")
    change_match_status(match, "in_progress")

    assert match.status == "in_progress"


def test_reopened_match_can_be_completed_again():
    match = create_match()

    change_match_status(match, "in_progress")
    change_match_status(match, "completed")
    change_match_status(match, "in_progress")
    change_match_status(match, "completed")

    assert match.status == "completed"


def test_completed_match_can_be_archived():
    match = create_match()

    change_match_status(match, "in_progress")
    change_match_status(match, "completed")
    change_match_status(match, "archived")

    assert match.status == "archived"


def test_archived_match_cannot_be_reopened():
    match = create_match()

    change_match_status(match, "in_progress")
    change_match_status(match, "completed")
    change_match_status(match, "archived")

    with pytest.raises(ValueError, match="No se puede cambiar"):
        change_match_status(match, "in_progress")


def test_created_match_cannot_be_completed_directly():
    match = create_match()

    with pytest.raises(ValueError, match="No se puede cambiar"):
        change_match_status(match, "completed")


def test_in_progress_match_cannot_be_archived_directly():
    match = create_match()

    change_match_status(match, "in_progress")

    with pytest.raises(ValueError, match="No se puede cambiar"):
        change_match_status(match, "archived")


def test_completed_match_cannot_return_to_created():
    match = create_match()

    change_match_status(match, "in_progress")
    change_match_status(match, "completed")

    with pytest.raises(ValueError, match="No se puede cambiar"):
        change_match_status(match, "created")


def test_same_status_does_not_change_match():
    match = create_match()

    result = change_match_status(match, "created")

    assert result is match
    assert match.status == "created"


def test_get_allowed_transitions_for_created_match():
    match = create_match()

    assert get_allowed_transitions(match) == ("in_progress",)


def test_get_allowed_transitions_for_completed_match():
    match = create_match()

    change_match_status(match, "in_progress")
    change_match_status(match, "completed")

    assert get_allowed_transitions(match) == (
        "in_progress",
        "archived",
    )


def test_archived_match_has_no_allowed_transitions():
    match = create_match()

    change_match_status(match, "in_progress")
    change_match_status(match, "completed")
    change_match_status(match, "archived")

    assert get_allowed_transitions(match) == ()

import pytest

from pitch_replay.domain.match_lifecycle import (
    change_match_status,
    ensure_match_editable,
    get_allowed_transitions,
)
from pitch_replay.domain.models import Match, Player, Team


def create_match():
    home = Team(
        id="home",
        name="Equipo local",
        players=[
            Player(
                id="p1",
                name="Jugador local",
                shirt_number=10,
            )
        ],
    )

    away = Team(
        id="away",
        name="Equipo visitante",
        players=[
            Player(
                id="p2",
                name="Jugador visitante",
                shirt_number=9,
            )
        ],
    )

    return Match(
        id="match-001",
        home_team=home,
        away_team=away,
    )


def archive_match():
    match = create_match()
    change_match_status(match, "in_progress")
    change_match_status(match, "completed")
    change_match_status(match, "archived")
    return match


def test_new_match_starts_as_created():
    match = create_match()
    assert match.status == "created"


def test_created_match_can_start():
    match = create_match()
    change_match_status(match, "in_progress")
    assert match.status == "in_progress"


def test_in_progress_match_can_be_completed():
    match = create_match()
    change_match_status(match, "in_progress")
    change_match_status(match, "completed")
    assert match.status == "completed"


def test_completed_match_can_be_reopened():
    match = create_match()
    change_match_status(match, "in_progress")
    change_match_status(match, "completed")
    change_match_status(match, "in_progress")
    assert match.status == "in_progress"


def test_reopened_match_can_be_completed_again():
    match = create_match()
    change_match_status(match, "in_progress")
    change_match_status(match, "completed")
    change_match_status(match, "in_progress")
    change_match_status(match, "completed")
    assert match.status == "completed"


def test_completed_match_can_be_archived():
    match = create_match()
    change_match_status(match, "in_progress")
    change_match_status(match, "completed")
    change_match_status(match, "archived")
    assert match.status == "archived"


def test_archived_match_cannot_be_reopened():
    match = archive_match()

    with pytest.raises(ValueError, match="No se puede cambiar"):
        change_match_status(match, "in_progress")


def test_created_match_cannot_be_completed_directly():
    match = create_match()

    with pytest.raises(ValueError, match="No se puede cambiar"):
        change_match_status(match, "completed")


def test_in_progress_match_cannot_be_archived_directly():
    match = create_match()
    change_match_status(match, "in_progress")

    with pytest.raises(ValueError, match="No se puede cambiar"):
        change_match_status(match, "archived")


def test_completed_match_cannot_return_to_created():
    match = create_match()
    change_match_status(match, "in_progress")
    change_match_status(match, "completed")

    with pytest.raises(ValueError, match="No se puede cambiar"):
        change_match_status(match, "created")


def test_same_status_does_not_change_match():
    match = create_match()
    result = change_match_status(match, "created")

    assert result is match
    assert match.status == "created"


def test_get_allowed_transitions_for_created_match():
    match = create_match()
    assert get_allowed_transitions(match) == ("in_progress",)


def test_get_allowed_transitions_for_completed_match():
    match = create_match()
    change_match_status(match, "in_progress")
    change_match_status(match, "completed")

    assert get_allowed_transitions(match) == (
        "in_progress",
        "archived",
    )


def test_archived_match_has_no_allowed_transitions():
    match = archive_match()
    assert get_allowed_transitions(match) == ()


def test_created_match_is_editable():
    match = create_match()
    ensure_match_editable(match)


def test_in_progress_match_is_editable():
    match = create_match()
    change_match_status(match, "in_progress")
    ensure_match_editable(match)


def test_completed_match_is_editable_after_reopening():
    match = create_match()
    change_match_status(match, "in_progress")
    change_match_status(match, "completed")
    change_match_status(match, "in_progress")

    ensure_match_editable(match)


def test_archived_match_cannot_be_edited():
    match = archive_match()

    with pytest.raises(
        ValueError,
        match="archivado y solo permite consulta",
    ):
        ensure_match_editable(match)


def test_failed_edit_check_does_not_change_match():
    match = archive_match()
    original_status = match.status
    original_score = match.home_score

    with pytest.raises(ValueError):
        ensure_match_editable(match)

    assert match.status == original_status
    assert match.home_score == original_score
