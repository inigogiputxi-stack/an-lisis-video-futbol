
"""Almacenamiento permanente de las plantillas."""

import json
from pathlib import Path

from pitch_replay.domain.models import Player, StaffMember, Team


def save_template_library(
    path: str | Path,
    teams: list[Team],
    primary_team_id: str | None,
) -> None:
    path = Path(path)

    if len(teams) > 5:
        raise ValueError(
            "Solo se permite un equipo principal y cuatro secundarios."
        )

    team_ids = [team.id for team in teams]

    if len(team_ids) != len(set(team_ids)):
        raise ValueError("Hay equipos con identificadores repetidos.")

    if primary_team_id is not None and primary_team_id not in team_ids:
        raise ValueError(
            "El equipo principal debe existir en la biblioteca."
        )

    data = {
        "version": 1,
        "primary_team_id": primary_team_id,
        "teams": [
            {
                "id": team.id,
                "name": team.name,
                "coach": team.coach,
                "colour": team.colour,
                "players": [
                    {
                        "id": player.id,
                        "name": player.name,
                        "shirt_number": player.shirt_number,
                        "position": player.position,
                        "is_available": player.is_available,
                        "is_injured": player.is_injured,
                        "is_suspended": player.is_suspended,
                    }
                    for player in team.players
                ],
                "staff": [
                    {
                        "id": member.id,
                        "name": member.name,
                        "role": member.role,
                    }
                    for member in team.staff
                ],
            }
            for team in teams
        ],
    }

    path.parent.mkdir(parents=True, exist_ok=True)

    temporary_path = path.with_name(path.name + ".tmp")

    try:
        temporary_path.write_text(
            json.dumps(data, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        temporary_path.replace(path)
    finally:
        if temporary_path.exists():
            temporary_path.unlink()


def load_template_library(
    path: str | Path,
) -> tuple[list[Team], str | None]:
    path = Path(path)

    if not path.exists():
        return [], None

    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, UnicodeDecodeError) as error:
        raise ValueError(
            "El archivo de plantillas no contiene datos válidos."
        ) from error

    if data.get("version") != 1:
        raise ValueError(
            "La versión del archivo de plantillas no es compatible."
        )

    teams = []

    for team_data in data.get("teams", []):
        players = [
            Player(
                id=player["id"],
                name=player["name"],
                shirt_number=player["shirt_number"],
                position=player.get("position"),
                is_available=player.get("is_available", True),
                is_injured=player.get("is_injured", False),
                is_suspended=player.get("is_suspended", False),
            )
            for player in team_data.get("players", [])
        ]

        staff = [
            StaffMember(
                id=member["id"],
                name=member["name"],
                role=member["role"],
            )
            for member in team_data.get("staff", [])
        ]

        teams.append(
            Team(
                id=team_data["id"],
                name=team_data["name"],
                players=players,
                coach=team_data.get("coach"),
                colour=team_data.get("colour"),
                staff=staff,
            )
        )

    if len(teams) > 5:
        raise ValueError(
            "El archivo contiene más de cinco equipos."
        )

    team_ids = [team.id for team in teams]

    if len(team_ids) != len(set(team_ids)):
        raise ValueError(
            "El archivo contiene equipos duplicados."
        )

    primary_team_id = data.get("primary_team_id")

    if primary_team_id is not None and primary_team_id not in team_ids:
        raise ValueError(
            "El equipo principal no existe en el archivo."
        )

    return teams, primary_team_id
