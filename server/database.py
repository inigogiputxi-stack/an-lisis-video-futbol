
"""Base de datos PostgreSQL de PitchReplay con SQLite para pruebas."""

import json
import os
import sqlite3
from contextlib import closing
from pathlib import Path


def is_postgres() -> bool:
    return bool(os.environ.get("DATABASE_URL"))


def get_database_path() -> Path:
    """Ubicación de SQLite para pruebas locales."""

    data_dir = Path(
        os.environ.get(
            "PITCHREPLAY_DATA_DIR",
            Path(__file__).parent / "data",
        )
    )
    data_dir.mkdir(parents=True, exist_ok=True)
    return data_dir / "pitchreplay.db"


def get_connection():
    """Abre PostgreSQL en producción o SQLite en pruebas."""

    database_url = os.environ.get("DATABASE_URL")

    if database_url:
        import psycopg
        from psycopg.rows import dict_row

        return psycopg.connect(
            database_url,
            row_factory=dict_row,
            connect_timeout=15,
        )

    connection = sqlite3.connect(get_database_path())
    connection.row_factory = sqlite3.Row
    return connection


def execute(connection, query: str, params=()):
    """Ejecuta consultas compatibles con PostgreSQL y SQLite."""

    if is_postgres():
        from psycopg.types.json import Jsonb

        query = query.replace("?", "%s")
        values = list(params)
        normalized = query.lstrip().upper()

        if "project_json" in query and normalized.startswith("INSERT"):
            values[5] = Jsonb(json.loads(values[5]))

        elif "project_json" in query and normalized.startswith("UPDATE"):
            values[3] = Jsonb(json.loads(values[3]))

        return connection.execute(query, values)

    return connection.execute(query, params)


def initialize_database() -> None:
    """Crea las tablas necesarias si no existen."""

    with closing(get_connection()) as connection:

        if is_postgres():
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS projects (
                    id TEXT PRIMARY KEY,
                    user_id TEXT NOT NULL,
                    name TEXT NOT NULL,
                    revision INTEGER NOT NULL DEFAULT 1,
                    updated_at TIMESTAMPTZ NOT NULL,
                    project_json JSONB NOT NULL
                )
                """
            )
        else:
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
