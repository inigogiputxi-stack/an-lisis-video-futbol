
import pytest

from pitch_replay.domain.models import (
    Lineup,
    LineupPosition,
    Match,
    MatchEvent,
    Player,
    Team,
)


def create_teams():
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

    return home, away


def create_lineup(team_id):
    return Lineup(
        team_id=team_id,
        formation="4-3-3",
        starters=[
            LineupPosition(
                player_id="p1",
                x=0.5,
                y=0.5,
            )
        ],
    )


def test_player_creation():
    player = Player(
        id="p1",
        name="Jugador",
        shirt_number=10,
    )

    assert player.name == "Jugador"
    assert player.shirt_number == 10


def test_player_rejects_invalid_shirt_number():
    with pytest.raises(ValueError):
        Player(id="p1", name="Jugador", shirt_number=100)


def test_team_rejects_duplicate_player_ids():
    players = [
        Player(id="p1", name="Jugador 1", shirt_number=1),
        Player(id="p1", name="Jugador 2", shirt_number=2),
    ]

    with pytest.raises(ValueError):
        Team(id="home", name="Local", players=players)


def test_team_rejects_duplicate_shirt_numbers():
    players = [
        Player(id="p1", name="Jugador 1", shirt_number=10),
        Player(id="p2", name="Jugador 2", shirt_number=10),
    ]

    with pytest.raises(ValueError, match="dorsales repetidos"):
        Team(id="home", name="Local", players=players)


def test_team_accepts_different_shirt_numbers():
    players = [
        Player(id="p1", name="Jugador 1", shirt_number=1),
        Player(id="p2", name="Jugador 2", shirt_number=10),
        Player(id="p3", name="Jugador 3", shirt_number=99),
    ]

    team = Team(id="home", name="Local", players=players)

    assert [player.shirt_number for player in team.players] == [1, 10, 99]


def test_lineup_position_coordinates():
    position = LineupPosition(
        player_id="p1",
        x=0.5,
        y=0.5,
    )

    assert position.x == 0.5
    assert position.y == 0.5


def test_lineup_rejects_more_than_eleven_starters():
    starters = [
        LineupPosition(
            player_id=f"p{i}",
            x=0.5,
            y=0.5,
        )
        for i in range(12)
    ]

    with pytest.raises(ValueError):
        Lineup(
            team_id="home",
            formation="4-3-3",
            starters=starters,
        )


def test_match_creation():
    home, away = create_teams()

    match = Match(
        id="match-001",
        home_team=home,
        away_team=away,
        competition="Liga",
    )

    assert match.home_team.name == "Equipo local"
    assert match.away_team.name == "Equipo visitante"
    assert match.home_score == 0


def test_match_rejects_same_team_twice():
    home, _ = create_teams()

    with pytest.raises(ValueError):
        Match(
            id="match-001",
            home_team=home,
            away_team=home,
        )


def test_match_accepts_lineups_for_correct_teams():
    home, away = create_teams()

    match = Match(
        id="match-001",
        home_team=home,
        away_team=away,
        home_lineup=create_lineup("home"),
        away_lineup=create_lineup("away"),
    )

    assert match.home_lineup.team_id == "home"
    assert match.away_lineup.team_id == "away"


def test_match_rejects_wrong_home_lineup():
    home, away = create_teams()

    with pytest.raises(
        ValueError,
        match="alineacion local debe pertenecer",
    ):
        Match(
            id="match-001",
            home_team=home,
            away_team=away,
            home_lineup=create_lineup("away"),
        )


def test_match_rejects_wrong_away_lineup():
    home, away = create_teams()

    with pytest.raises(
        ValueError,
        match="alineacion visitante debe pertenecer",
    ):
        Match(
            id="match-001",
            home_team=home,
            away_team=away,
            away_lineup=create_lineup("home"),
        )


def test_match_rejects_event_from_non_participating_team():
    home, away = create_teams()

    event = MatchEvent(
        id="event-001",
        event_type="yellow_card",
        team_id="other-team",
        video_time_s=120.0,
        official_minute=2,
    )

    with pytest.raises(
        ValueError,
        match="equipo que no participa",
    ):
        Match(
            id="match-001",
            home_team=home,
            away_team=away,
            events=[event],
        )


def test_match_accepts_events_from_participating_teams():
    home, away = create_teams()

    events = [
        MatchEvent(
            id="event-001",
            event_type="yellow_card",
            team_id="home",
            video_time_s=120.0,
            official_minute=2,
        ),
        MatchEvent(
            id="event-002",
            event_type="red_card",
            team_id="away",
            video_time_s=1800.0,
            official_minute=30,
        ),
    ]

    match = Match(
        id="match-001",
        home_team=home,
        away_team=away,
        events=events,
    )

    assert len(match.events) == 2


def test_goal_requires_goal_type():
    with pytest.raises(ValueError):
        MatchEvent(
            id="event-001",
            event_type="goal",
            team_id="home",
            video_time_s=120.0,
            official_minute=2,
        )


def test_valid_goal_event():
    event = MatchEvent(
        id="event-002",
        event_type="goal",
        team_id="home",
        video_time_s=120.0,
        official_minute=2,
        player_id="p1",
        goal_type="open_play",
    )

    assert event.event_type == "goal"
    assert event.goal_type == "open_play"
