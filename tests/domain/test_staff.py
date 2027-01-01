import pytest

from pitch_replay.domain.models import StaffMember, Team


def test_staff_member_accepts_valid_data():
    member = StaffMember(
        id="staff-1",
        name="Entrenador asistente",
        role="Segundo entrenador",
    )

    assert member.id == "staff-1"
    assert member.name == "Entrenador asistente"
    assert member.role == "Segundo entrenador"


def test_staff_member_rejects_empty_id():
    with pytest.raises(ValueError, match="identificador"):
        StaffMember(id="", name="Asistente", role="Preparador físico")


def test_staff_member_rejects_empty_name():
    with pytest.raises(ValueError, match="nombre"):
        StaffMember(id="staff-1", name="   ", role="Asistente")


def test_staff_member_rejects_empty_role():
    with pytest.raises(ValueError, match="cargo"):
        StaffMember(id="staff-1", name="Asistente", role="  ")


def test_team_accepts_staff_members():
    member = StaffMember(
        id="staff-1",
        name="Preparador físico",
        role="Preparador físico",
    )

    team = Team(
        id="team-1",
        name="Equipo local",
        staff=[member],
    )

    assert len(team.staff) == 1
    assert team.staff[0].id == "staff-1"


def test_team_rejects_repeated_staff_ids():
    first = StaffMember(
        id="staff-1",
        name="Entrenador asistente",
        role="Asistente",
    )
    second = StaffMember(
        id="staff-1",
        name="Preparador físico",
        role="Preparador",
    )

    with pytest.raises(ValueError, match="ID repetido"):
        Team(
            id="team-1",
            name="Equipo local",
            staff=[first, second],
        )
