"""Base de datos SQLite de PitchReplay."""

import os
import sqlite3
from pathlib import Path
from contextlib import closing


def get_database_path() -> Path:
    """Devuelve la ubicación de la base de datos."""

    data_dir = Path(
        os.environ.get(
            "PITCHREPLAY_DATA_DIR",
            Path(__file__).parent / "data",
        )
    )

    data_dir.mkdir(parents=True, exist_ok=True)

    return data_dir / "pitchreplay.db"


def get_connection() -> sqlite3.Connection:
    """Abre una conexión con la base de datos."""

    connection = sqlite3.connect(get_database_path())
    connection.row_factory = sqlite3.Row

    return connection


def initialize_database() -> None:
    """Crea las tablas necesarias si no existen."""

    with closing(get_connection()) as connection:

        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS projects (
                id TEXT PRIMARY KEY,
                user_id TEXT NOT NULL,
                name TEXT NOT NULL,
                revision INTEGER NOT NULL DEFAULT 1,
                updated_at TEXT NOT NULL,
                project_json TEXT NOT NULL
            )
            """
        )

        connection.execute(
            """
            CREATE INDEX IF NOT EXISTS idx_projects_user
            ON projects(user_id)
            """
        )

        connection.execute(
            """
            CREATE INDEX IF NOT EXISTS idx_projects_updated
            ON projects(updated_at)
            """
        )

        connection.commit()
