import pytest

from pitch_replay.domain.actions import PlayerAction


def create_action(**overrides):
    data = {
        "id": "action-001",
        "match_id": "match-001",
        "team_id": "home",
        "player_id": "p1",
        "action_type": "interception",
        "video_time_s": 125.5,
        "official_minute": 3,
    }

    data.update(overrides)
    return PlayerAction(**data)


def test_defensive_action_category():
    action = create_action(action_type="interception")
    assert action.category == "defensive"


def test_pass_category():
    action = create_action(action_type="pass")
    assert action.category == "pass"


def test_duel_category():
    action = create_action(action_type="defensive_duel")
    assert action.category == "duel"


def test_offensive_action_category():
    action = create_action(action_type="dribble")
    assert action.category == "offensive"


def test_ai_action_requires_review():
    action = create_action(
        source="ai",
        confidence=0.92,
        review_status="pending",
    )

    assert action.source == "ai"
    assert action.review_status == "pending"
    assert action.confidence == 0.92


def test_ai_action_can_be_corrected_after_review():
    action = create_action(
        source="ai",
        confidence=0.92,
        review_status="corrected",
    )

    assert action.review_status == "corrected"


def test_ai_action_cannot_start_confirmed():
    with pytest.raises(ValueError, match="IA debe revisarse"):
        create_action(
            source="ai",
            review_status="confirmed",
        )


def test_reject_negative_video_time():
    with pytest.raises(ValueError):
        create_action(video_time_s=-1)


def test_reject_negative_official_minute():
    with pytest.raises(ValueError):
        create_action(official_minute=-1)


def test_reject_invalid_confidence():
    with pytest.raises(ValueError):
        create_action(confidence=1.5)


def test_reject_negative_confidence():
    with pytest.raises(ValueError):
        create_action(confidence=-0.1)


def test_reject_unknown_action_type():
    with pytest.raises(ValueError, match="Tipo de accion"):
        create_action(action_type="unknown")


@pytest.mark.parametrize(
    "outcome",
    [
        "unknown",
        "completed",
        "",
    ],
)
def test_reject_invalid_outcome(outcome):
    with pytest.raises(ValueError, match="Resultado"):
        create_action(outcome=outcome)


@pytest.mark.parametrize(
    "source",
    [
        "automatic",
        "video",
        "",
    ],
)
def test_reject_invalid_source(source):
    with pytest.raises(ValueError, match="Origen"):
        create_action(source=source)


@pytest.mark.parametrize(
    "review_status",
    [
        "approved",
        "unchecked",
        "",
    ],
)
def test_reject_invalid_review_status(review_status):
    with pytest.raises(ValueError, match="Estado de revision"):
        create_action(review_status=review_status)


def test_reject_empty_action_id():
    with pytest.raises(ValueError):
        create_action(id="")


def test_reject_empty_match_id():
    with pytest.raises(ValueError):
        create_action(match_id="")


def test_reject_empty_team_id():
    with pytest.raises(ValueError):
        create_action(team_id="")


def test_reject_empty_player_id():
    with pytest.raises(ValueError):
        create_action(player_id="")
