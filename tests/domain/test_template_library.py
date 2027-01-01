

from pitch_replay.domain.models import Player, Team
from pitch_replay.domain.template_library import TemplateLibrary


def create_team(team_id: str, name: str) -> Team:
    return Team(
        id=team_id,
        name=name,
        players=[
            Player(
                id=f"{team_id}-player-1",
                name="Jugador de prueba",
                shirt_number=10,
            )
        ],
    )


def test_add_primary_team(tmp_path):
    library = TemplateLibrary(tmp_path / "templates.json")
    team = create_team("team-1", "Equipo principal")

    library.add_team(team, primary=True)

    assert library.get_primary_team().id == "team-1"
    assert library.get_all_teams() == [team]


def test_add_secondary_team(tmp_path):
    library = TemplateLibrary(tmp_path / "templates.json")
    team = create_team("team-1", "Equipo secundario")

    library.add_team(team)

    assert library.get_primary_team() is None
    assert library.get_secondary_teams() == [team]


def test_only_one_primary_team_allowed(tmp_path):
    library = TemplateLibrary(tmp_path / "templates.json")
    library.add_team(create_team("team-1", "Principal"), primary=True)

    try:
        library.add_team(create_team("team-2", "Otro principal"), primary=True)
        assert False, "Debería impedir crear un segundo equipo principal."
    except ValueError:
        pass


def test_duplicate_team_is_rejected(tmp_path):
    library = TemplateLibrary(tmp_path / "templates.json")
    team = create_team("team-1", "Equipo")
    library.add_team(team)

    try:
        library.add_team(team)
        assert False, "Debería impedir equipos duplicados."
    except ValueError:
        pass


def test_maximum_five_teams(tmp_path):
    library = TemplateLibrary(tmp_path / "templates.json")

    for number in range(5):
        library.add_team(
            create_team(f"team-{number}", f"Equipo {number}"),
            primary=(number == 0),
        )

    try:
        library.add_team(create_team("team-6", "Sexto equipo"))
        assert False, "No debería permitir más de cinco equipos."
    except ValueError:
        pass

    assert len(library.get_all_teams()) == 5


def test_secondary_teams_are_sorted_by_name(tmp_path):
    library = TemplateLibrary(tmp_path / "templates.json")
    library.add_team(create_team("team-1", "Principal"), primary=True)
    library.add_team(create_team("team-2", "Zaragoza"))
    library.add_team(create_team("team-3", "Athletic"))
    library.add_team(create_team("team-4", "Barcelona"))

    names = [team.name for team in library.get_secondary_teams()]

    assert names == ["Athletic", "Barcelona", "Zaragoza"]


def test_set_primary_team(tmp_path):
    library = TemplateLibrary(tmp_path / "templates.json")
    library.add_team(create_team("team-1", "Equipo uno"))
    library.add_team(create_team("team-2", "Equipo dos"))

    library.set_primary_team("team-2")

    assert library.get_primary_team().id == "team-2"
    assert [team.id for team in library.get_secondary_teams()] == ["team-1"]


def test_set_unknown_primary_team_is_rejected(tmp_path):
    library = TemplateLibrary(tmp_path / "templates.json")

    try:
        library.set_primary_team("unknown")
        assert False, "No debería aceptar un equipo inexistente."
    except ValueError:
        pass


def test_get_unknown_team_is_rejected(tmp_path):
    library = TemplateLibrary(tmp_path / "templates.json")

    try:
        library.get_team("unknown")
        assert False, "No debería devolver un equipo inexistente."
    except ValueError:
        pass


def test_remove_secondary_team(tmp_path):
    library = TemplateLibrary(tmp_path / "templates.json")
    team = create_team("team-1", "Equipo")
    library.add_team(team)

    removed = library.remove_team("team-1")

    assert removed.id == "team-1"
    assert library.get_all_teams() == []


def test_remove_primary_team_clears_primary(tmp_path):
    library = TemplateLibrary(tmp_path / "templates.json")
    team = create_team("team-1", "Principal")
    library.add_team(team, primary=True)

    library.remove_team("team-1")

    assert library.get_primary_team() is None
    assert library.get_all_teams() == []


def test_remove_unknown_team_is_rejected(tmp_path):
    library = TemplateLibrary(tmp_path / "templates.json")

    try:
        library.remove_team("unknown")
        assert False, "No debería eliminar un equipo inexistente."
    except ValueError:
        pass


def test_library_persists_changes(tmp_path):
    path = tmp_path / "templates.json"
    library = TemplateLibrary(path)

    library.add_team(create_team("team-1", "Principal"), primary=True)
    library.add_team(create_team("team-2", "Secundario"))

    reloaded = TemplateLibrary(path)

    assert reloaded.get_primary_team().id == "team-1"
    assert [team.id for team in reloaded.get_secondary_teams()] == ["team-2"]


def test_primary_team_change_is_persisted(tmp_path):
    path = tmp_path / "templates.json"
    library = TemplateLibrary(path)

    library.add_team(create_team("team-1", "Equipo uno"))
    library.add_team(create_team("team-2", "Equipo dos"))
    library.set_primary_team("team-2")

    reloaded = TemplateLibrary(path)

    assert reloaded.get_primary_team().id == "team-2"


def test_team_removal_is_persisted(tmp_path):
    path = tmp_path / "templates.json"
    library = TemplateLibrary(path)
    library.add_team(create_team("team-1", "Equipo"))

    library.remove_team("team-1")

    reloaded = TemplateLibrary(path)

    assert reloaded.get_all_teams() == []


def test_update_team_changes_team_data(tmp_path):
    library = TemplateLibrary(tmp_path / "templates.json")
    library.add_team(create_team("team-1", "Nombre antiguo"), primary=True)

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
    library.add_team(create_team("team-1", "Principal"), primary=True)
    library.add_team(create_team("team-2", "Secundario"))

    updated = create_team("team-1", "Principal actualizado")
    library.update_team(updated)

    assert library.get_primary_team().name == "Principal actualizado"
    assert [team.id for team in library.get_secondary_teams()] == ["team-2"]
    
def test_add_player_to_team(tmp_path):
    library = TemplateLibrary(tmp_path / "templates.json")
    library.add_team(create_team("team-1", "Equipo"))

    player = Player(
        id="player-2",
        name="Nuevo jugador",
        shirt_number=7,
        position="Delantero",
    )

    library.add_player("team-1", player)

    saved = library.get_team("team-1")
    assert len(saved.players) == 2
    assert saved.players[1] == player


def test_add_player_rejects_duplicate_id(tmp_path):
    library = TemplateLibrary(tmp_path / "templates.json")
    library.add_team(create_team("team-1", "Equipo"))

    duplicate = Player(
        id="team-1-player-1",
        name="Otro jugador",
        shirt_number=7,
    )

    try:
        library.add_player("team-1", duplicate)
        assert False, "No debería aceptar un ID duplicado."
    except ValueError:
        pass


def test_add_player_rejects_duplicate_shirt_number(tmp_path):
    library = TemplateLibrary(tmp_path / "templates.json")
    library.add_team(create_team("team-1", "Equipo"))

    duplicate = Player(
        id="player-2",
        name="Otro jugador",
        shirt_number=10,
    )

    try:
        library.add_player("team-1", duplicate)
        assert False, "No debería aceptar un dorsal duplicado."
    except ValueError:
        pass


def test_update_player_changes_data(tmp_path):
    library = TemplateLibrary(tmp_path / "templates.json")
    library.add_team(create_team("team-1", "Equipo"))

    updated = Player(
        id="team-1-player-1",
        name="Nombre actualizado",
        shirt_number=8,
        position="Centrocampista",
        is_available=False,
    )

    library.update_player("team-1", updated)

    saved = library.get_team("team-1").players[0]

    assert saved.name == "Nombre actualizado"
    assert saved.shirt_number == 8
    assert saved.position == "Centrocampista"
    assert saved.is_available is False


def test_update_player_rejects_unknown_player(tmp_path):
    library = TemplateLibrary(tmp_path / "templates.json")
    library.add_team(create_team("team-1", "Equipo"))

    unknown = Player(
        id="unknown",
        name="Jugador desconocido",
        shirt_number=8,
    )

    try:
        library.update_player("team-1", unknown)
        assert False, "No debería actualizar un jugador inexistente."
    except ValueError:
        pass


def test_remove_player_from_team(tmp_path):
    library = TemplateLibrary(tmp_path / "templates.json")
    library.add_team(create_team("team-1", "Equipo"))

    removed = library.remove_player("team-1", "team-1-player-1")

    assert removed.id == "team-1-player-1"
    assert library.get_team("team-1").players == []


def test_remove_unknown_player_is_rejected(tmp_path):
    library = TemplateLibrary(tmp_path / "templates.json")
    library.add_team(create_team("team-1", "Equipo"))

    try:
        library.remove_player("team-1", "unknown")
        assert False, "No debería eliminar un jugador inexistente."
    except ValueError:
        pass


def test_player_changes_are_persisted(tmp_path):
    path = tmp_path / "templates.json"
    library = TemplateLibrary(path)
    library.add_team(create_team("team-1", "Equipo"))

    player = Player(
        id="player-2",
        name="Jugador añadido",
        shirt_number=7,
        position="Delantero",
    )
    library.add_player("team-1", player)

    updated = Player(
        id="player-2",
        name="Jugador modificado",
        shirt_number=9,
        position="Extremo",
        is_available=False,
    )
    library.update_player("team-1", updated)

    reloaded = TemplateLibrary(path)
    saved = reloaded.get_team("team-1").players

    assert len(saved) == 2
    assert saved[1].name == "Jugador modificado"
    assert saved[1].shirt_number == 9
    assert saved[1].is_available is False


def test_player_removal_is_persisted(tmp_path):
    path = tmp_path / "templates.json"
    library = TemplateLibrary(path)
    library.add_team(create_team("team-1", "Equipo"))

    library.remove_player("team-1", "team-1-player-1")

    reloaded = TemplateLibrary(path)

    assert reloaded.get_team("team-1").players == []
from pitch_replay.domain.models import StaffMember


def test_add_staff_member(tmp_path):
    library = TemplateLibrary(tmp_path / "templates.json")
    library.add_team(create_team("team-1", "Equipo"))

    member = StaffMember(
        id="staff-1",
        name="Preparador físico",
        role="Preparador físico",
    )

    library.add_staff_member("team-1", member)

    assert library.get_team("team-1").staff == [member]


def test_add_staff_member_rejects_duplicate_id(tmp_path):
    library = TemplateLibrary(tmp_path / "templates.json")
    library.add_team(
        Team(
            id="team-1",
            name="Equipo",
            staff=[
                StaffMember(
                    id="staff-1",
                    name="Entrenador",
                    role="Entrenador",
                )
            ],
        )
    )

    duplicate = StaffMember(
        id="staff-1",
        name="Otro entrenador",
        role="Entrenador",
    )

    try:
        library.add_staff_member("team-1", duplicate)
        assert False, "No debería aceptar un ID duplicado."
    except ValueError:
        pass


def test_update_staff_member(tmp_path):
    library = TemplateLibrary(tmp_path / "templates.json")
    library.add_team(
        Team(
            id="team-1",
            name="Equipo",
            staff=[
                StaffMember(
                    id="staff-1",
                    name="Nombre antiguo",
                    role="Entrenador",
                )
            ],
        )
    )

    updated = StaffMember(
        id="staff-1",
        name="Nombre actualizado",
        role="Segundo entrenador",
    )

    library.update_staff_member("team-1", updated)

    assert library.get_team("team-1").staff[0] == updated


def test_update_unknown_staff_member_is_rejected(tmp_path):
    library = TemplateLibrary(tmp_path / "templates.json")
    library.add_team(create_team("team-1", "Equipo"))

    unknown = StaffMember(
        id="unknown",
        name="Persona desconocida",
        role="Entrenador",
    )

    try:
        library.update_staff_member("team-1", unknown)
        assert False, "No debería actualizar un miembro inexistente."
    except ValueError:
        pass


def test_remove_staff_member(tmp_path):
    library = TemplateLibrary(tmp_path / "templates.json")
    member = StaffMember(
        id="staff-1",
        name="Entrenador",
        role="Entrenador",
    )
    library.add_team(
        Team(id="team-1", name="Equipo", staff=[member])
    )

    removed = library.remove_staff_member("team-1", "staff-1")

    assert removed == member
    assert library.get_team("team-1").staff == []


def test_remove_unknown_staff_member_is_rejected(tmp_path):
    library = TemplateLibrary(tmp_path / "templates.json")
    library.add_team(create_team("team-1", "Equipo"))

    try:
        library.remove_staff_member("team-1", "unknown")
        assert False, "No debería eliminar un miembro inexistente."
    except ValueError:
        pass


def test_staff_changes_are_persisted(tmp_path):
    path = tmp_path / "templates.json"
    library = TemplateLibrary(path)
    library.add_team(create_team("team-1", "Equipo"))

    member = StaffMember(
        id="staff-1",
        name="Entrenador",
        role="Entrenador",
    )
    library.add_staff_member("team-1", member)

    updated = StaffMember(
        id="staff-1",
        name="Entrenador actualizado",
        role="Primer entrenador",
    )
    library.update_staff_member("team-1", updated)

    reloaded = TemplateLibrary(path)

    assert reloaded.get_team("team-1").staff == [updated]


def test_staff_removal_is_persisted(tmp_path):
    path = tmp_path / "templates.json"
    library = TemplateLibrary(path)
    member = StaffMember(
        id="staff-1",
        name="Entrenador",
        role="Entrenador",
    )
    library.add_team(
        Team(id="team-1", name="Equipo", staff=[member])
    )

    library.remove_staff_member("team-1", "staff-1")

    reloaded = TemplateLibrary(path)

    assert reloaded.get_team("team-1").staff == []
    def test_set_coach(tmp_path):
    library = TemplateLibrary(tmp_path / "templates.json")
    library.add_team(create_team("team-1", "Equipo"))

    library.set_coach("team-1", "Entrenador principal")

    assert library.get_team("team-1").coach == "Entrenador principal"


def test_update_coach(tmp_path):
    library = TemplateLibrary(tmp_path / "templates.json")
    library.add_team(
        Team(
            id="team-1",
            name="Equipo",
            coach="Entrenador antiguo",
        )
    )

    library.set_coach("team-1", "Entrenador nuevo")

    assert library.get_team("team-1").coach == "Entrenador nuevo"


def test_remove_coach(tmp_path):
    library = TemplateLibrary(
        tmp_path / "templates.json"
    )
    library.add_team(
        Team(
            id="team-1",
            name="Equipo",
            coach="Entrenador",
        )
    )

    library.set_coach("team-1", None)

    assert library.get_team("team-1").coach is None


def test_empty_coach_name_becomes_none(tmp_path):
    library = TemplateLibrary(tmp_path / "templates.json")
    library.add_team(create_team("team-1", "Equipo"))

    library.set_coach("team-1", "   ")

    assert library.get_team("team-1").coach is None


def test_coach_changes_are_persisted(tmp_path):
    path = tmp_path / "templates.json"
    library = TemplateLibrary(path)
    library.add_team(create_team("team-1", "Equipo"))

    library.set_coach("team-1", "Entrenador principal")

    reloaded = TemplateLibrary(path)

    assert (
        reloaded.get_team("team-1").coach
        == "Entrenador principal"
    )


def test_set_coach_rejects_unknown_team(tmp_path):
    library = TemplateLibrary(tmp_path / "templates.json")

    try:
        library.set_coach("unknown", "Entrenador")
        assert False, "No debería aceptar un equipo inexistente."
    except ValueError:
        pass
