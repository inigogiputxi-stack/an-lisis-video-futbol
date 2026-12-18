"""Gestión de proyectos de PitchReplay."""

import json
from datetime import datetime, timezone
from sqlite3 import IntegrityError
from contextlib import closing

from fastapi import APIRouter, Depends, HTTPException, Response, status

from database import get_connection
from models import ProjectModel
from security import get_current_user


router = APIRouter(
    prefix="/api/v1/projects",
    tags=["Projects"],
    dependencies=[Depends(get_current_user)],
)


def current_time() -> str:
    return datetime.now(timezone.utc).isoformat()


@router.get("")
def list_projects(user: dict = Depends(get_current_user)):
    """Devuelve los proyectos del usuario autenticado."""

    with closing(get_connection()) as connection:
        rows = connection.execute(
            """
            SELECT project_json
            FROM projects
            WHERE user_id = ?
            ORDER BY updated_at DESC
            """,
            (user["id"],),
        ).fetchall()

    return [json.loads(row["project_json"]) for row in rows]


@router.get("/{project_id}")
def get_project(
    project_id: str,
    user: dict = Depends(get_current_user),
):
    """Consulta un proyecto concreto."""

    with closing(get_connection()) as connection:
        row = connection.execute(
            """
            SELECT project_json
            FROM projects
            WHERE id = ? AND user_id = ?
            """,
            (project_id, user["id"]),
        ).fetchone()

    if row is None:
        raise HTTPException(
            status_code=404,
            detail="Project not found.",
        )

    return json.loads(row["project_json"])


@router.post("", status_code=status.HTTP_201_CREATED)
def create_project(
    project: ProjectModel,
    user: dict = Depends(get_current_user),
):
    """Crea un proyecto nuevo."""

    now = current_time()

    data = project.model_dump(mode="json")
    data["createdAt"] = data.get("createdAt") or now
    data["updatedAt"] = now
    data["sync"] = {
        **data.get("sync", {}),
        "status": "synced",
        "lastSyncedAt": now,
        "revision": 1,
    }

    with closing(get_connection()) as connection:
        try:
            connection.execute(
                """
                INSERT INTO projects (
                    id,
                    user_id,
                    name,
                    revision,
                    updated_at,
                    project_json
                )
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    data["id"],
                    user["id"],
                    data["name"],
                    1,
                    now,
                    json.dumps(data, ensure_ascii=False),
                ),
            )
            connection.commit()

        except IntegrityError:
            raise HTTPException(
                status_code=409,
                detail="Project already exists.",
            )

    return data


@router.put("/{project_id}")
def update_project(
    project_id: str,
    project: ProjectModel,
    user: dict = Depends(get_current_user),
):
    """Actualiza un proyecto existente."""

    if project.id != project_id:
        raise HTTPException(
            status_code=400,
            detail="Project ID mismatch.",
        )

    now = current_time()

    with closing(get_connection()) as connection:
        row = connection.execute(
            """
            SELECT revision
            FROM projects
            WHERE id = ? AND user_id = ?
            """,
            (project_id, user["id"]),
        ).fetchone()

        if row is None:
            raise HTTPException(
                status_code=404,
                detail="Project not found.",
            )

        revision = row["revision"] + 1

        data = project.model_dump(mode="json")
        data["updatedAt"] = now
        data["sync"] = {
            **data.get("sync", {}),
            "status": "synced",
            "lastSyncedAt": now,
            "revision": revision,
        }

        connection.execute(
            """
            UPDATE projects
            SET name = ?,
                revision = ?,
                updated_at = ?,
                project_json = ?
            WHERE id = ? AND user_id = ?
            """,
            (
                data["name"],
                revision,
                now,
                json.dumps(data, ensure_ascii=False),
                project_id,
                user["id"],
            ),
        )

        connection.commit()

    return data


@router.delete("/{project_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_project(
    project_id: str,
    user: dict = Depends(get_current_user),
):
    """Elimina un proyecto del usuario."""

    with closing(get_connection()) as connection:
        cursor = connection.execute(
            """
            DELETE FROM projects
            WHERE id = ? AND user_id = ?
            """,
            (project_id, user["id"]),
        )

        connection.commit()

    if cursor.rowcount == 0:
        raise HTTPException(
            status_code=404,
            detail="Project not found.",
        )

    return Response(status_code=status.HTTP_204_NO_CONTENT)
