
from pitch_replay.domain.identity import TrackIdentityAssignment
from pitch_replay.domain.match_storage import MatchStorage
from pitch_replay.domain.models import Match, Player, Team


def create_match():
    home = Team(
        id="home",
        name="Equipo local",
        players=[
            Player("p1", "Jugador 1", 1),
            Player("p2", "Jugador 2", 2),
        ],
    )

    away = Team(
        id="away",
        name="Equipo visitante",
        players=[
            Player("p3", "Jugador 3", 3),
        ],
    )

    return Match(
        id="match-identity-storage",
        home_team=home,
        away_team=away,
    )


def test_identity_assignments_survive_match_save_and_load(tmp_path):
    storage = MatchStorage(tmp_path)
    match = create_match()

    match.identity_assignments = [
        TrackIdentityAssignment(
            id="identity-001",
            track_id=10,
            team_id="home",
            player_id="p1",
            start_s=15.0,
            end_s=120.0,
            source="manual",
            review_status="confirmed",
        ),
        TrackIdentityAssignment(
            id="identity-002",
            track_id=18,
            team_id="home",
            player_id="p1",
            start_s=130.0,
            end_s=None,
            source="ai",
            confidence=0.94,
            review_status="pending",
        ),
        TrackIdentityAssignment(
            id="identity-003",
            track_id=11,
            team_id="home",
            player_id="p2",
            start_s=15.0,
            end_s=90.0,
            source="manual",
            review_status="corrected",
        ),
    ]

    storage.save_match(match)
    recovered = storage.load_match(match.id)

    assert len(recovered.identity_assignments) == 3

    first, second, third = recovered.identity_assignments

    assert first.id == "identity-001"
    assert first.track_id == 10
    assert first.player_id == "p1"
    assert first.start_s == 15.0
    assert first.end_s == 120.0
    assert first.source == "manual"
    assert first.review_status == "confirmed"

    assert second.id == "identity-002"
    assert second.track_id == 18
    assert second.player_id == "p1"
    assert second.start_s == 130.0
    assert second.end_s is None
    assert second.source == "ai"
    assert second.confidence == 0.94
    assert second.review_status == "pending"

    assert third.id == "identity-003"
    assert third.track_id == 11
    assert third.player_id == "p2"
    assert third.review_status == "corrected"


def test_old_match_without_identity_assignments_loads_empty(tmp_path):
    storage = MatchStorage(tmp_path)
    match = create_match()

    data = {
        "version": 1,
        "match": storage._match_to_dict(match),
    }

    data["match"].pop("identity_assignments", None)

    path = tmp_path / f"{match.id}.json"
    path.write_text(
        __import__("json").dumps(data, ensure_ascii=False),
        encoding="utf-8",
    )

    recovered = storage.load_match(match.id)

    assert recovered.identity_assignments == []
