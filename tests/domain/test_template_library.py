
def test_update_team_changes_team_data(tmp_path):
    library = TemplateLibrary(tmp_path / "templates.json")

    original = create_team("team-1", "Nombre antiguo")
    library.add_team(original, primary=True)

    updated = Team(
        id="team-1",
        name="Nombre nuevo",
        players=[
            Player(
                id="player-2",
                name="Jugador nuevo",
                shirt_number=7,
                position="Delantero",
                is_available=False,
            )
        ],
        coach="Entrenador nuevo",
        colour="#FF0000",
    )

    library.update_team(updated)

    saved = library.get_team("team-1")

    assert saved.name == "Nombre nuevo"
    assert saved.players[0].name == "Jugador nuevo"
    assert saved.players[0].shirt_number == 7
    assert saved.players[0].is_available is False
    assert saved.coach == "Entrenador nuevo"
    assert saved.colour == "#FF0000"
    assert library.get_primary_team().id == "team-1"


def test_update_team_is_persisted(tmp_path):
    path = tmp_path / "templates.json"

    library = TemplateLibrary(path)
    library.add_team(create_team("team-1", "Nombre antiguo"))

    updated = Team(
        id="team-1",
        name="Nombre actualizado",
        players=[],
        coach="Nuevo entrenador",
    )

    library.update_team(updated)

    reloaded = TemplateLibrary(path)
    saved = reloaded.get_team("team-1")

    assert saved.name == "Nombre actualizado"
    assert saved.coach == "Nuevo entrenador"


def test_update_unknown_team_is_rejected(tmp_path):
    library = TemplateLibrary(tmp_path / "templates.json")

    try:
        library.update_team(create_team("unknown", "Equipo"))
        assert False, "No debería actualizar un equipo inexistente."
    except ValueError:
        pass


def test_update_team_preserves_its_primary_status(tmp_path):
    library = TemplateLibrary(tmp_path / "templates.json")

    library.add_team(
        create_team("team-1", "Principal"),
        primary=True,
    )
    library.add_team(create_team("team-2", "Secundario"))

    updated = create_team("team-1", "Principal actualizado")
    library.update_team(updated)

    assert library.get_primary_team().name == "Principal actualizado"
    assert [team.id for team in library.get_secondary_teams()] == ["team-2"]
