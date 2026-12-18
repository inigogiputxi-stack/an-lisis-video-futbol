"""Pruebas automáticas de PitchReplay API."""

import pytest
import httpx
import security

from fastapi.testclient import TestClient

from main import app

@pytest.fixture
def client(tmp_path, monkeypatch):
    """Prepara un servidor de pruebas aislado."""

    monkeypatch.setenv(
        "SUPABASE_URL",
        "https://test.supabase.co",
    )
    monkeypatch.setenv(
        "SUPABASE_ANON_KEY",
        "test-anon-key",
    )
    monkeypatch.setenv(
        "PITCHREPLAY_DATA_DIR",
        str(tmp_path),
    )

    def fake_auth_get(*args, **kwargs):
        headers = kwargs.get("headers", {})
        token = headers.get("Authorization", "")

        if token == "Bearer test-token":
            return httpx.Response(
                200,
                json={"id": "test-user"},
                request=httpx.Request(
                    "GET",
                    "https://test.supabase.co/auth/v1/user",
                ),
            )

        return httpx.Response(
            401,
            json={"message": "Invalid token"},
            request=httpx.Request(
                "GET",
                "https://test.supabase.co/auth/v1/user",
            ),
        )

    monkeypatch.setattr(
        security.httpx,
        "get",
        fake_auth_get,
    )

    with TestClient(app) as test_client:
        yield test_client

def create_sample_project():
    """Genera un proyecto de prueba."""

    return {
        "id": "test-project-001",
        "name": "Partido de prueba",
        "team": "Equipo local",
        "opponent": "Equipo visitante",
        "date": "2026-12-18",
        "competition": "Liga",
        "notes": "Proyecto de prueba",
        "schemaVersion": 1,
        "match": {},
        "players": [],
        "video": {},
        "analysis": {},
        "sync": {},
    }

def auth_headers():
    return {
        "Authorization": "Bearer test-token"
    }

def test_server_health(client):
    response = client.get("/api/v1/health")

    assert response.status_code == 200
    assert response.json()["status"] == "ok"

def test_projects_require_authentication(client):
    response = client.get("/api/v1/projects")

    assert response.status_code == 401

def test_create_project(client):
    response = client.post(
        "/api/v1/projects",
        json=create_sample_project(),
        headers=auth_headers(),
    )

    assert response.status_code == 201
    assert response.json()["name"] == "Partido de prueba"

def test_list_projects(client):
    client.post(
        "/api/v1/projects",
        json=create_sample_project(),
        headers=auth_headers(),
    )

    response = client.get(
        "/api/v1/projects",
        headers=auth_headers(),
    )

    assert response.status_code == 200
    assert len(response.json()) == 1

def test_update_project(client):
    project = create_sample_project()

    client.post(
        "/api/v1/projects",
        json=project,
        headers=auth_headers(),
    )

    project["name"] = "Partido modificado"

    response = client.put(
        "/api/v1/projects/test-project-001",
        json=project,
        headers=auth_headers(),
    )

    assert response.status_code == 200
    assert response.json()["name"] == "Partido modificado"
    assert response.json()["sync"]["revision"] == 2

def test_delete_project(client):
    project = create_sample_project()

    client.post(
        "/api/v1/projects",
        json=project,
        headers=auth_headers(),
    )

    response = client.delete(
        "/api/v1/projects/test-project-001",
        headers=auth_headers(),
    )

    assert response.status_code == 204
