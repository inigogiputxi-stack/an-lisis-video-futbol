
import pytest

from pitch_replay.domain.match_factory import create_match
from pitch_replay.domain.models import Player, StaffMember, Team
from pitch_replay.domain.template_library import TemplateLibrary


def create_team(team_id, name):
    return Team(
        id=team_id,
        name=name,
        players=[
            Player(
                id=f"{team_id}-player-1",
                name="Jugador original",
                shirt_number=10,
            )
        ],
        coach="Entrenador original",
        colour="#0000FF",
        staff=[
            StaffMember(
                id=f"{team_id}-staff-1",
                name="Preparador original",
                role="Preparador físico",
            )
        ],
    )


def create_library(tmp_path):
    library = TemplateLibrary(tmp_path / "templates.json")
    library.add_team(create_team("home", "Equipo local"))
    library.add_team(create_team("away", "Equipo visitante"))
    return library


def test_create_match_from_templates(tmp_path):
    library = create_library(tmp_path)

    match = create_match(
        template_library=library,
        match_id="match-001",
        home_team_id="home",
        away_team_id="away",
        competition="Liga",
    )

    assert match.id == "match-001"
    assert match.home_team.name == "Equipo local"
    assert match.away_team.name == "Equipo visitante"
    assert match.competition == "Liga"
    assert match.home_score == 0
    assert match.away_score == 0


def test_create_match_saves_match_details(tmp_path):
    library = create_library(tmp_path)

    match = create_match(
        template_library=library,
        match_id="match-001",
        home_team_id="home",
        away_team_id="away",
        competition="Liga",
        matchday="Jornada 12",
        date="2027-01-01",
        kickoff_time="18:00",
        venue="Campo principal",
        referee="Árbitro principal",
        assistant_referees=["Asistente 1", "Asistente 2"],
    )

    assert match.competition == "Liga"
    assert match.matchday == "Jornada 12"
    assert match.date == "2027-01-01"
    assert match.kickoff_time == "18:00"
    assert match.venue == "Campo principal"
    assert match.referee == "Árbitro principal"
    assert match.assistant_referees == ["Asistente 1", "Asistente 2"]


def test_match_keeps_independent_team_snapshots(tmp_path):
    library = create_library(tmp_path)

    match = create_match(
        template_library=library,
        match_id="match-001",
        home_team_id="home",
        away_team_id="away",
    )

    # Modificar los datos permanentes después de crear el partido.
    library.update_team(
        Team(
            id="home",
            name="Equipo local actualizado",
            players=[
                Player(
                    id="home-player-1",
                    name="Jugador nuevo",
                    shirt_number=7,
                )
            ],
            coach="Entrenador nuevo",
            colour="#FF0000",
            staff=[
                StaffMember(
                    id="home-staff-1",
                    name="Preparador nuevo",
                    role="Segundo entrenador",
                )
            ],
        )
    )

    # El partido debe conservar los datos originales.
    assert match.home_team.name == "Equipo local"
    assert match.home_team.players[0].name == "Jugador original"
    assert match.home_team.players[0].shirt_number == 10
    assert match.home_team.coach == "Entrenador original"
    assert match.home_team.colour == "#0000FF"
    assert match.home_team.staff[0].name == "Preparador original"

    # La plantilla permanente sí debe contener los cambios.
    updated_team = library.get_team("home")
    assert updated_team.name == "Equipo local actualizado"
    assert updated_team.players[0].name == "Jugador nuevo"


def test_match_teams_are_independent_objects(tmp_path):
    library = create_library(tmp_path)

    match = create_match(
        template_library=library,
        match_id="match-001",
        home_team_id="home",
        away_team_id="away",
    )

    home_template = library.get_team("home")

    assert match.home_team is not home_template
    assert match.home_team.players[0] is not home_template.players[0]
    assert match.home_team.staff[0] is not home_template.staff[0]


def test_create_match_rejects_same_team(tmp_path):
    library = create_library(tmp_path)

    with pytest.raises(ValueError, match="equipos deben ser diferentes"):
        create_match(
            template_library=library,
            match_id="match-001",
            home_team_id="home",
            away_team_id="home",
        )


def test_create_match_rejects_unknown_team(tmp_path):
    library = create_library(tmp_path)

    with pytest.raises(ValueError, match="no existe"):
        create_match(
            template_library=library,
            match_id="match-001",
            home_team_id="home",
            away_team_id="unknown",
        )


def test_create_match_rejects_empty_match_id(tmp_path):
    library = create_library(tmp_path)

    with pytest.raises(ValueError, match="identificador"):
        create_match(
            template_library=library,
            match_id=" ",
            home_team_id="home",
            away_team_id="away",
        )


def test_assistant_referees_are_copied(tmp_path):
    library = create_library(tmp_path)
    assistants = ["Asistente 1", "Asistente 2"]

    match = create_match(
        template_library=library,
        match_id="match-001",
        home_team_id="home",
        away_team_id="away",
        assistant_referees=assistants,
    )

    assistants.append("Asistente 3")

    assert match.assistant_referees == [
        "Asistente 1",
        "Asistente 2",
    ]
