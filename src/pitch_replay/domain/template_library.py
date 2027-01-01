
# Biblioteca permanente de equipos de PitchReplay IA

from dataclasses import replace
from pathlib import Path

from pitch_replay.domain.models import Player, StaffMember, Team
from pitch_replay.domain.template_storage import (
    load_template_library,
    save_template_library,
)


class TemplateLibrary:
    def __init__(self, path: str | Path):
        self.path = Path(path)
        teams, primary_team_id = load_template_library(self.path)

        self._teams: dict[str, Team] = {
            team.id: team for team in teams
        }
        self._primary_team_id = primary_team_id

        self._validate_library()

    def _validate_library(self) -> None:
        if len(self._teams) > 5:
            raise ValueError("La biblioteca admite un máximo de cinco equipos.")

        secondary_count = len(self._teams)

        if self._primary_team_id is not None:
            secondary_count -= 1

        if secondary_count > 4:
            raise ValueError("Solo se permiten cuatro equipos secundarios.")

        if (
            self._primary_team_id is not None
            and self._primary_team_id not in self._teams
        ):
            raise ValueError("El equipo principal no existe en la biblioteca.")

    def _save(self) -> None:
        save_template_library(
            self.path,
            list(self._teams.values()),
            self._primary_team_id,
        )

    def add_team(self, team: Team, primary: bool = False) -> None:
        if team.id in self._teams:
            raise ValueError("Ese equipo ya existe en la biblioteca.")

        if len(self._teams) >= 5:
            raise ValueError("La biblioteca ya tiene cinco equipos.")

        if primary and self._primary_team_id is not None:
            raise ValueError("Ya existe un equipo principal.")

        if not primary:
            secondary_count = len(self._teams)

            if self._primary_team_id is not None:
                secondary_count -= 1

            if secondary_count >= 4:
                raise ValueError("Ya existen cuatro equipos secundarios.")

        self._teams[team.id] = team

        if primary:
            self._primary_team_id = team.id

        try:
            self._save()
        except Exception:
            self._teams.pop(team.id, None)
            if primary:
                self._primary_team_id = None
            raise

    def update_team(self, team: Team) -> None:
        if team.id not in self._teams:
            raise ValueError("El equipo no existe en la biblioteca.")

        previous_team = self._teams[team.id]
        self._teams[team.id] = team

        try:
            self._save()
        except Exception:
            self._teams[team.id] = previous_team
            raise
   
    # GESTIÓN DE JUGADORES

    def add_player(self, team_id: str, player: Player) -> None:
        team = self.get_team(team_id)

        updated_team = replace(
            team,
            players=[*team.players, player],
        )

        self.update_team(updated_team)

    def update_player(self, team_id: str, player: Player) -> None:
        team = self.get_team(team_id)

        if not any(existing.id == player.id for existing in team.players):
            raise ValueError("El jugador no existe en ese equipo.")

        updated_players = [
            player if existing.id == player.id else existing
            for existing in team.players
        ]

        updated_team = replace(
            team,
            players=updated_players,
        )

        self.update_team(updated_team)

    def remove_player(self, team_id: str, player_id: str) -> Player:
        team = self.get_team(team_id)

        player_to_remove = next(
            (
                player
                for player in team.players
                if player.id == player_id
            ),
            None,
        )

        if player_to_remove is None:
            raise ValueError("El jugador no existe en ese equipo.")

        updated_team = replace(
            team,
            players=[
                player
                for player in team.players
                if player.id != player_id
            ],
        )

        self.update_team(updated_team)

        return player_to_remove

    # GESTIÓN DEL CUERPO TÉCNICO

    def add_staff_member(
        self,
        team_id: str,
        member: StaffMember,
    ) -> None:
        team = self.get_team(team_id)

        updated_team = replace(
            team,
            staff=[*team.staff, member],
        )

        self.update_team(updated_team)

    def update_staff_member(
        self,
        team_id: str,
        member: StaffMember,
    ) -> None:
        team = self.get_team(team_id)

        if not any(existing.id == member.id for existing in team.staff):
            raise ValueError(
                "El miembro del cuerpo técnico no existe en ese equipo."
            )

        updated_staff = [
            member if existing.id == member.id else existing
            for existing in team.staff
        ]

        updated_team = replace(
            team,
            staff=updated_staff,
        )

        self.update_team(updated_team)

    def remove_staff_member(
        self,
        team_id: str,
        staff_id: str,
    ) -> StaffMember:
        team = self.get_team(team_id)

        member_to_remove = next(
            (
                member
                for member in team.staff
                if member.id == staff_id
            ),
            None,
        )

        if member_to_remove is None:
            raise ValueError(
                "El miembro del cuerpo técnico no existe en ese equipo."
            )

        updated_team = replace(
            team,
            staff=[
                member
                for member in team.staff
                if member.id != staff_id
            ],
        )

        self.update_team(updated_team)

        return member_to_remove

     # GESTIÓN DEL ENTRENADOR PRINCIPAL

    def set_coach(self, team_id: str, coach: str | None) -> None:
        team = self.get_team(team_id)

        if coach is not None:
            coach = coach.strip() or None

        updated_team = replace(
            team,
            coach=coach,
        )

        self.update_team(updated_team)
        
    # GESTIÓN DE EQUIPOS

    def set_primary_team(self, team_id: str) -> None:
        if team_id not in self._teams:
            raise ValueError("El equipo no existe en la biblioteca.")

        previous_primary = self._primary_team_id
        self._primary_team_id = team_id

        try:
            self._save()
        except Exception:
            self._primary_team_id = previous_primary
            raise

    def get_primary_team(self) -> Team | None:
        if self._primary_team_id is None:
            return None

        return self._teams[self._primary_team_id]

    def get_secondary_teams(self) -> list[Team]:
        return sorted(
            [
                team
                for team in self._teams.values()
                if team.id != self._primary_team_id
            ],
            key=lambda team: team.name.casefold(),
        )

    def get_all_teams(self) -> list[Team]:
        return sorted(
            self._teams.values(),
            key=lambda team: team.name.casefold(),
        )

    def get_team(self, team_id: str) -> Team:
        if team_id not in self._teams:
            raise ValueError("El equipo no existe en la biblioteca.")

        return self._teams[team_id]

    def remove_team(self, team_id: str) -> Team:
        if team_id not in self._teams:
            raise ValueError("El equipo no existe en la biblioteca.")

        removed = self._teams.pop(team_id)
        previous_primary = self._primary_team_id

        if self._primary_team_id == team_id:
            self._primary_team_id = None

        try:
            self._save()
        except Exception:
            self._teams[team_id] = removed
            self._primary_team_id = previous_primary
            raise

        return removed
