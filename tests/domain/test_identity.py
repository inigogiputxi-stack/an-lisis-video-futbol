
import pytest

from pitch_replay.domain.identity import (
    TrackIdentityAssignment,
    validate_identity_assignment,
)
from pitch_replay.domain.models import (
    Lineup,
    LineupPosition,
    Match,
    MatchEvent,
    Player,
    Team,
)


def create_match(events=None):
    home = Team(
        id="home",
        name="Equipo local",
        players=[
            Player(id="p1", name="Jugador 1", shirt_number=1),
            Player(id="p2", name="Jugador 2", shirt_number=2),
            Player(id="p4", name="Jugador 4", shirt_number=4),
        ],
    )

    away = Team(
        id="away",
        name="Equipo visitante",
        players=[
            Player(id="p3", name="Jugador 3", shirt_number=3),
        ],
    )

    home_lineup = Lineup(
        team_id="home",
        formation="2-1",
        starters=[
            LineupPosition("p1", 0.2, 0.5),
            LineupPosition("p2", 0.5, 0.5),
        ],
        substitutes=["p4"],
    )

    away_lineup = Lineup(
        team_id="away",
        formation="1",
        starters=[
            LineupPosition("p3", 0.5, 0.5),
        ],
    )

    return Match(
        id="match-001",
        home_team=home,
        away_team=away,
        home_lineup=home_lineup,
        away_lineup=away_lineup,
        home_initial_lineup=home_lineup,
        away_initial_lineup=away_lineup,
        events=events or [],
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


def create_substitution(
    player_out="p1",
    player_in="p4",
    time_s=3600.0,
    status="confirmed",
):
    return MatchEvent(
        id="substitution-001",
        event_type="substitution",
        team_id="home",
        video_time_s=time_s,
        official_minute=60,
        player_id=player_out,
        related_player_id=player_in,
        review_status=status,
    )


def validate(match, assignment, duration=5400.0):
    validate_identity_assignment(
        match,
        assignment,
        match_duration_s=duration,
    )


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
    low = create_assignment(source="ai", confidence=0.0)
    high = create_assignment(source="ai", confidence=1.0)

    assert low.confidence == 0.0
    assert high.confidence == 1.0


def test_validate_assignment_for_home_player():
    validate(create_match(), create_assignment())


def test_validate_assignment_for_away_player():
    assignment = create_assignment(
        team_id="away",
        player_id="p3",
    )

    validate(create_match(), assignment)


def test_validate_rejects_team_not_in_match():
    assignment = create_assignment(
        team_id="other-team",
        player_id="p1",
    )

    with pytest.raises(ValueError, match="no participa"):
        validate(create_match(), assignment)


def test_validate_rejects_player_from_another_team():
    assignment = create_assignment(
        team_id="home",
        player_id="p3",
    )

    with pytest.raises(ValueError, match="no pertenece"):
        validate(create_match(), assignment)


@pytest.mark.parametrize(
    "duration",
    [0, -1, float("nan"), float("inf"), True],
)
def test_validate_rejects_invalid_match_duration(duration):
    with pytest.raises(ValueError, match="duración"):
        validate(
            create_match(),
            create_assignment(),
            duration=duration,
        )


def test_validate_rejects_assignment_start_outside_match():
    assignment = create_assignment(start_s=5400.0, end_s=None)

    with pytest.raises(ValueError, match="inicio"):
        validate(create_match(), assignment)


def test_validate_rejects_assignment_end_outside_match():
    assignment = create_assignment(end_s=5401.0)

    with pytest.raises(ValueError, match="final"):
        validate(create_match(), assignment)


def test_validate_accepts_assignment_ending_at_match_duration():
    assignment = create_assignment(end_s=5400.0)

    validate(create_match(), assignment)


def test_validate_accepts_substitute_after_entering():
    match = create_match(events=[create_substitution()])

    assignment = create_assignment(
        player_id="p4",
        start_s=3600.0,
        end_s=4000.0,
    )

    validate(match, assignment)


def test_validate_rejects_substitute_before_entering():
    match = create_match(events=[create_substitution()])

    assignment = create_assignment(
        player_id="p4",
        start_s=1000.0,
        end_s=2000.0,
    )

    with pytest.raises(ValueError, match="participación"):
        validate(match, assignment)


def test_validate_rejects_substituted_player_after_leaving():
    match = create_match(events=[create_substitution()])

    assignment = create_assignment(
        player_id="p1",
        start_s=3700.0,
        end_s=4000.0,
    )

    with pytest.raises(ValueError, match="participación"):
        validate(match, assignment)


def test_validate_rejects_assignment_crossing_substitution():
    match = create_match(events=[create_substitution()])

    assignment = create_assignment(
        player_id="p1",
        start_s=3500.0,
        end_s=3700.0,
    )

    with pytest.raises(ValueError, match="sustitución"):
        validate(match, assignment)


def test_validate_accepts_player_until_substitution_time():
    match = create_match(events=[create_substitution()])

    assignment = create_assignment(
        player_id="p1",
        start_s=3500.0,
        end_s=3600.0,
    )

    validate(match, assignment)


def test_pending_substitution_does_not_change_participation():
    match = create_match(
        events=[create_substitution(status="pending")]
    )

    # El jugador que iba a salir sigue participando.
    outgoing = create_assignment(
        player_id="p1",
        start_s=3700.0,
        end_s=4000.0,
    )

    validate(match, outgoing)

    # El suplente todavía no ha entrado.
    incoming = create_assignment(
        player_id="p4",
        start_s=3700.0,
        end_s=4000.0,
    )

    with pytest.raises(ValueError, match="participación"):
        validate(match, incoming)
def test_rejected_substitution_does_not_change_participation():
    match = create_match(
        events=[create_substitution(status="rejected")]
    )

    outgoing = create_assignment(
        player_id="p1",
        start_s=3700.0,
        end_s=4000.0,
    )

    validate(match, outgoing)


def test_corrected_substitution_changes_participation():
    match = create_match(
        events=[create_substitution(status="corrected")]
    )

    incoming = create_assignment(
        player_id="p4",
        start_s=3700.0,
        end_s=4000.0,
    )

    validate(match, incoming)
