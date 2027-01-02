
import pytest

from pitch_replay.domain.identity import (
    TrackIdentityAssignment,
    validate_identity_assignments,
)
from pitch_replay.domain.models import (
    Lineup,
    LineupPosition,
    Match,
    Player,
    Team,
)


def create_match():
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
    )


def assignment(
    identity_id,
    track_id,
    player_id,
    start_s,
    end_s,
    team_id="home",
    status="pending",
):
    return TrackIdentityAssignment(
        id=identity_id,
        track_id=track_id,
        team_id=team_id,
        player_id=player_id,
        start_s=start_s,
        end_s=end_s,
        review_status=status,
    )


def validate(assignments):
    validate_identity_assignments(
        create_match(),
        assignments,
        match_duration_s=5400.0,
    )


def test_rejects_same_track_assigned_to_two_players():
    first = assignment("id-1", 10, "p1", 100, 300)
    second = assignment("id-2", 10, "p2", 200, 400)

    with pytest.raises(ValueError, match="misma trayectoria"):
        validate([first, second])


def test_rejects_same_track_assigned_to_players_from_different_teams():
    first = assignment("id-1", 10, "p1", 100, 300)
    second = assignment(
        "id-2", 10, "p3", 200, 400, team_id="away"
    )

    with pytest.raises(ValueError, match="misma trayectoria"):
        validate([first, second])


def test_rejects_two_simultaneous_tracks_for_same_player():
    first = assignment("id-1", 10, "p1", 100, 300)
    second = assignment("id-2", 11, "p1", 200, 400)

    with pytest.raises(ValueError, match="dos trayectorias"):
        validate([first, second])


def test_rejects_overlapping_duplicate_assignment():
    first = assignment("id-1", 10, "p1", 100, 300)
    second = assignment("id-2", 10, "p1", 200, 400)

    with pytest.raises(ValueError, match="asociaciones solapadas"):
        validate([first, second])


def test_accepts_different_tracks_for_same_player_at_different_times():
    first = assignment("id-1", 10, "p1", 100, 200)
    second = assignment("id-2", 11, "p1", 200, 400)

    validate([first, second])


def test_accepts_same_track_reassigned_after_previous_interval():
    first = assignment("id-1", 10, "p1", 100, 200)
    second = assignment("id-2", 10, "p2", 200, 400)

    validate([first, second])


def test_accepts_same_player_with_new_track_after_previous_interval():
    first = assignment("id-1", 10, "p1", 100, 200)
    second = assignment("id-2", 11, "p1", 200, 400)

    validate([first, second])


def test_rejected_assignment_does_not_block_another_identity():
    rejected = assignment(
        "id-1", 10, "p1", 100, 300, status="rejected"
    )
    accepted = assignment(
        "id-2", 10, "p2", 200, 400
    )

    validate([rejected, accepted])


def test_rejects_duplicate_assignment_ids():
    first = assignment("same-id", 10, "p1", 100, 200)
    second = assignment("same-id", 11, "p2", 300, 400)

    with pytest.raises(ValueError, match="identificadores"):
        validate([first, second])
