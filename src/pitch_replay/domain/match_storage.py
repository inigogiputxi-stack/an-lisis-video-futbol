
"""Almacenamiento y recuperación del histórico de partidos."""

import json
import re
from pathlib import Path

from pitch_replay.domain.identity import TrackIdentityAssignment
from pitch_replay.domain.models import (
    Lineup,
    LineupPosition,
    Match,
    MatchEvent,
    Player,
    StaffMember,
    Team,
)


FILE_VERSION = 1
VALID_MATCH_ID = re.compile(r"^[A-Za-z0-9_-]+$")


class MatchStorage:
    """Guarda, recupera y consulta partidos almacenados en disco."""

    def __init__(self, directory: str | Path):
        self.directory = Path(directory)

    def _validate_match_id(self, match_id: str) -> None:
        if not isinstance(match_id, str) or not VALID_MATCH_ID.fullmatch(
            match_id
        ):
            raise ValueError(
                "El identificador del partido solo puede contener "
                "letras, números, guiones y guiones bajos."
            )

    def _match_path(self, match_id: str) -> Path:
        self._validate_match_id(match_id)
        return self.directory / f"{match_id}.json"

    def save_match(self, match: Match) -> Path:
        """Guarda un partido completo en un archivo JSON."""

        path = self._match_path(match.id)
        self.directory.mkdir(parents=True, exist_ok=True)

        data = {
            "version": FILE_VERSION,
            "match": self._match_to_dict(match),
        }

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

        return path

    def load_match(self, match_id: str) -> Match:
        """Recupera un partido y reconstruye todos sus objetos."""

        path = self._match_path(match_id)

        if not path.exists():
            raise FileNotFoundError(
                f"No existe el partido con identificador {match_id}."
            )

        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, UnicodeDecodeError) as error:
            raise ValueError(
                "El archivo del partido no contiene datos válidos."
            ) from error

        if data.get("version") != FILE_VERSION:
            raise ValueError(
                "La versión del archivo del partido no es compatible."
            )

        try:
            match = self._match_from_dict(data["match"])
        except (KeyError, TypeError, ValueError) as error:
            raise ValueError(
                "El archivo contiene datos de partido incompletos "
                "o no válidos."
            ) from error

        if match.id != match_id:
            raise ValueError(
                "El identificador del archivo no coincide con el partido."
            )

        return match

    def list_matches(self) -> list[Match]:
        """Devuelve todos los partidos guardados."""

        if not self.directory.exists():
            return []

        matches = []

        for path in self.directory.glob("*.json"):
            match_id = path.stem
            matches.append(self.load_match(match_id))

        return sorted(
            matches,
            key=lambda match: (
                match.date or "",
                match.kickoff_time or "",
                match.id,
            ),
        )

    @staticmethod
    def _team_to_dict(team: Team) -> dict:
        return {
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

    @staticmethod
    def _team_from_dict(data: dict) -> Team:
        players = [
            Player(
                id=item["id"],
                name=item["name"],
                shirt_number=item["shirt_number"],
                position=item.get("position"),
                is_available=item.get("is_available", True),
                is_injured=item.get("is_injured", False),
                is_suspended=item.get("is_suspended", False),
            )
            for item in data.get("players", [])
        ]

        staff = [
            StaffMember(
                id=item["id"],
                name=item["name"],
                role=item["role"],
            )
            for item in data.get("staff", [])
        ]

        return Team(
            id=data["id"],
            name=data["name"],
            players=players,
            coach=data.get("coach"),
            colour=data.get("colour"),
            staff=staff,
        )

    @staticmethod
    def _lineup_to_dict(lineup: Lineup | None) -> dict | None:
        if lineup is None:
            return None

        return {
            "team_id": lineup.team_id,
            "formation": lineup.formation,
            "starters": [
                {
                    "player_id": position.player_id,
                    "x": position.x,
                    "y": position.y,
                }
                for position in lineup.starters
            ],
            "substitutes": list(lineup.substitutes),
        }

    @staticmethod
    def _lineup_from_dict(data: dict | None) -> Lineup | None:
        if data is None:
            return None

        starters = [
            LineupPosition(
                player_id=item["player_id"],
                x=item["x"],
                y=item["y"],
            )
            for item in data.get("starters", [])
        ]

        return Lineup(
            team_id=data["team_id"],
            formation=data["formation"],
            starters=starters,
            substitutes=list(data.get("substitutes", [])),
        )

    @staticmethod
    def _event_to_dict(event: MatchEvent) -> dict:
        return {
            "id": event.id,
            "event_type": event.event_type,
            "team_id": event.team_id,
            "video_time_s": event.video_time_s,
            "official_minute": event.official_minute,
            "player_id": event.player_id,
            "related_player_id": event.related_player_id,
            "goal_type": event.goal_type,
            "source": event.source,
            "confidence": event.confidence,
            "review_status": event.review_status,
            "notes": event.notes,
        }

    @staticmethod
    def _event_from_dict(data: dict) -> MatchEvent:
        return MatchEvent(
            id=data["id"],
            event_type=data["event_type"],
            team_id=data["team_id"],
            video_time_s=data["video_time_s"],
            official_minute=data["official_minute"],
            player_id=data.get("player_id"),
            related_player_id=data.get("related_player_id"),
            goal_type=data.get("goal_type"),
            source=data.get("source", "manual"),
            confidence=data.get("confidence"),
            review_status=data.get("review_status", "confirmed"),
            notes=data.get("notes"),
        )

    @staticmethod
    def _identity_to_dict(
        assignment: TrackIdentityAssignment,
    ) -> dict:
        return {
            "id": assignment.id,
            "track_id": assignment.track_id,
            "team_id": assignment.team_id,
            "player_id": assignment.player_id,
            "start_s": assignment.start_s,
            "end_s": assignment.end_s,
            "source": assignment.source,
            "confidence": assignment.confidence,
            "review_status": assignment.review_status,
        }

    @staticmethod
    def _identity_from_dict(data: dict) -> TrackIdentityAssignment:
        return TrackIdentityAssignment(
            id=data["id"],
            track_id=data["track_id"],
            team_id=data["team_id"],
            player_id=data["player_id"],
            start_s=data["start_s"],
            end_s=data.get("end_s"),
            source=data.get("source", "manual"),
            confidence=data.get("confidence"),
            review_status=data.get("review_status", "pending"),
        )

    @classmethod
    def _match_to_dict(cls, match: Match) -> dict:
        return {
            "id": match.id,
            "home_team": cls._team_to_dict(match.home_team),
            "away_team": cls._team_to_dict(match.away_team),
            "competition": match.competition,
            "matchday": match.matchday,
            "date": match.date,
            "kickoff_time": match.kickoff_time,
            "venue": match.venue,
            "referee": match.referee,
            "assistant_referees": list(match.assistant_referees),

            # Alineaciones actuales.
            "home_lineup": cls._lineup_to_dict(match.home_lineup),
            "away_lineup": cls._lineup_to_dict(match.away_lineup),

            # Fotografías de las alineaciones al inicio del partido.
            "home_initial_lineup": cls._lineup_to_dict(
                match.home_initial_lineup
            ),
            "away_initial_lineup": cls._lineup_to_dict(
                match.away_initial_lineup
            ),

            "home_squad": list(match.home_squad),
            "away_squad": list(match.away_squad),
            "home_score": match.home_score,
            "away_score": match.away_score,
            "events": [
                cls._event_to_dict(event)
                for event in match.events
            ],
            "identity_assignments": [
                cls._identity_to_dict(assignment)
                for assignment in match.identity_assignments
            ],
            "status": match.status,
        }

    @classmethod
    def _match_from_dict(cls, data: dict) -> Match:
        return Match(
            id=data["id"],
            home_team=cls._team_from_dict(data["home_team"]),
            away_team=cls._team_from_dict(data["away_team"]),
            competition=data.get("competition"),
            matchday=data.get("matchday"),
            date=data.get("date"),
            kickoff_time=data.get("kickoff_time"),
            venue=data.get("venue"),
            referee=data.get("referee"),
            assistant_referees=list(
                data.get("assistant_referees", [])
            ),
            home_lineup=cls._lineup_from_dict(
                data.get("home_lineup")
            ),
            away_lineup=cls._lineup_from_dict(
                data.get("away_lineup")
            ),
            home_initial_lineup=cls._lineup_from_dict(
                data.get("home_initial_lineup")
            ),
            away_initial_lineup=cls._lineup_from_dict(
                data.get("away_initial_lineup")
            ),
            home_squad=list(data.get("home_squad", [])),
            away_squad=list(data.get("away_squad", [])),
            home_score=data.get("home_score", 0),
            away_score=data.get("away_score", 0),
            events=[
                cls._event_from_dict(event)
                for event in data.get("events", [])
            ],
            identity_assignments=[
                cls._identity_from_dict(assignment)
                for assignment in data.get("identity_assignments", [])
            ],
            status=data.get("status", "created"),
        )
