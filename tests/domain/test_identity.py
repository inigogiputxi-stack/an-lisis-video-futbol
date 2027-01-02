import pytest

from pitch_replay.domain.identity import (
    TrackIdentityAssignment,
    validate_identity_assignment,
)
from pitch_replay.domain.models import Match, Player, Team


def create_match():
    home = Team(
        id="home",
        name="Equipo local",
        players=[
            Player(id="p1", name="Jugador 1", shirt_number=1),
            Player(id="p2", name="Jugador 2", shirt_number=2),
        ],
    )

    away = Team(
        id="away",
        name="Equipo visitante",
        players=[
            Player(id="p3", name="Jugador 3", shirt_number=3),
        ],
    )

    return Match(
        id="match-001",
        home_team=home,
        away_team=away,
    )


def create_assignment(**kwargs):
    data = {
        "id": "identity-001",
        "track_id": 10,
        "team_id": "home",
        "player_id": "p1",
        "start_s": 15.0,
        "end_s": 120.0,
    }
    data.update(kwargs)

    return TrackIdentityAssignment(**data)


def test_manual_identity_assignment_creation():
    assignment = create_assignment()

    assert assignment.track_id == 10
    assert assignment.player_id == "p1"
    assert assignment.source == "manual"
    assert assignment.review_status == "pending"


def test_ai_identity_assignment_starts_pending():
    assignment = create_assignment(
        source="ai",
        confidence=0.92,
    )

    assert assignment.source == "ai"
    assert assignment.confidence == 0.92
    assert assignment.review_status == "pending"


def test_assignment_accepts_open_ended_interval():
    assignment = create_assignment(end_s=None)

    assert assignment.start_s == 15.0
    assert assignment.end_s is None


@pytest.mark.parametrize(
    "field,value",
    [
        ("id", ""),
        ("id", "   "),
        ("team_id", ""),
        ("team_id", "   "),
        ("player_id", ""),
        ("player_id", "   "),
    ],
)
def test_assignment_rejects_empty_identifiers(field, value):
    with pytest.raises(ValueError):
        create_assignment(**{field: value})


@pytest.mark.parametrize(
    "track_id",
    [-1, 1.5, True, "10"],
)
def test_assignment_rejects_invalid_track_id(track_id):
    with pytest.raises(ValueError):
        create_assignment(track_id=track_id)


@pytest.mark.parametrize(
    "start_s",
    [-1, float("nan"), float("inf"), -float("inf"), True],
)
def test_assignment_rejects_invalid_start_time(start_s):
    with pytest.raises(ValueError):
        create_assignment(start_s=start_s)


@pytest.mark.parametrize(
    "end_s",
    [15.0, 10.0, -1, float("nan"), float("inf"), True],
)
def test_assignment_rejects_invalid_end_time(end_s):
    with pytest.raises(ValueError):
        create_assignment(start_s=15.0, end_s=end_s)


@pytest.mark.parametrize(
    "source",
    ["automatic", "human", "", None],
)
def test_assignment_rejects_invalid_source(source):
    with pytest.raises(ValueError):
        create_assignment(source=source)


@pytest.mark.parametrize(
    "status",
    ["approved", "unknown", "", None],
)
def test_assignment_rejects_invalid_review_status(status):
    with pytest.raises(ValueError):
        create_assignment(review_status=status)


def test_ai_assignment_cannot_start_confirmed():
    with pytest.raises(ValueError, match="debe revisarse"):
        create_assignment(
            source="ai",
            review_status="confirmed",
        )


@pytest.mark.parametrize(
    "confidence",
    [-0.1, 1.1, float("nan"), float("inf"), -float("inf"), True],
)
def test_assignment_rejects_invalid_confidence(confidence):
    with pytest.raises(ValueError):
        create_assignment(confidence=confidence)


def test_assignment_accepts_confidence_boundaries():
    low = create_assignment(
        source="ai",
        confidence=0.0,
    )
    high = create_assignment(
        source="ai",
        confidence=1.0,
    )

    assert low.confidence == 0.0
    assert high.confidence == 1.0


def test_validate_assignment_for_home_player():
    match = create_match()
    assignment = create_assignment()

    validate_identity_assignment(
        match,
        assignment,
        match_duration_s=5400.0,
    )


def test_validate_assignment_for_away_player():
    match = create_match()
    assignment = create_assignment(
        team_id="away",
        player_id="p3",
    )

    validate_identity_assignment(
        match,
        assignment,
        match_duration_s=5400.0,
    )


def test_validate_rejects_team_not_in_match():
    match = create_match()
    assignment = create_assignment(
        team_id="other-team",
        player_id="p1",
    )

    with pytest.raises(ValueError, match="no participa"):
        validate_identity_assignment(
            match,
            assignment,
            match_duration_s=5400.0,
        )


def test_validate_rejects_player_from_another_team():
    match = create_match()
    assignment = create_assignment(
        team_id="home",
        player_id="p3",
    )

    with pytest.raises(ValueError, match="no pertenece"):
        validate_identity_assignment(
            match,
            assignment,
            match_duration_s=5400.0,
        )


@pytest.mark.parametrize(
    "duration",
    [0, -1, float("nan"), float("inf"), True],
)
def test_validate_rejects_invalid_match_duration(duration):
    match = create_match()
    assignment = create_assignment()

    with pytest.raises(ValueError, match="duración"):
        validate_identity_assignment(
            match,
            assignment,
            match_duration_s=duration,
        )


def test_validate_rejects_assignment_start_outside_match():
    match = create_match()
    assignment = create_assignment(
        start_s=5400.0,
        end_s=None,
    )

    with pytest.raises(ValueError, match="inicio"):
        validate_identity_assignment(
            match,
            assignment,
            match_duration_s=5400.0,
        )

def test_validate_rejects_assignment_end_outside_match():
    match = create_match()
    assignment = create_assignment(end_s=5401.0)

    with pytest.raises(ValueError, match="final"):
        validate_identity_assignment(
            match,
            assignment,
            match_duration_s=5400.0,
        )


def test_validate_accepts_assignment_ending_at_match_duration():
    match = create_match()
    assignment = create_assignment(end_s=5400.0)

    validate_identity_assignment(
        match,
        assignment,
        match_duration_s=5400.0,
    )
