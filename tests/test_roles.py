from uuid import uuid4

from fastapi.testclient import TestClient


def _get_role_id_by_name(client: TestClient, name: str) -> str:
    roles = client.get("/roles/").json()
    return next(role["id"] for role in roles if role["name"] == name)


def test_list_roles_returns_13_default_roles(client: TestClient) -> None:
    response = client.get("/roles/")

    assert response.status_code == 200
    roles = response.json()
    assert len(roles) == 13
    names = {role["name"] for role in roles}
    assert "Presidente" in names
    assert "Vice-Presidente" in names
    assert "Ajudante" in names


def test_get_role_by_id_success(client: TestClient) -> None:
    role_id = _get_role_id_by_name(client, "Presidente")

    response = client.get(f"/roles/{role_id}")

    assert response.status_code == 200
    assert response.json()["name"] == "Presidente"


def test_get_role_not_found_returns_404(client: TestClient) -> None:
    response = client.get(f"/roles/{uuid4()}")

    assert response.status_code == 404


def test_create_role_success_and_trims_whitespace(client: TestClient) -> None:
    payload = {
        "name": "  Diretor de Tecnologia  ",
        "description": "Cuida da plataforma do Grêmio.",
    }

    response = client.post("/roles/", json=payload)

    assert response.status_code == 201
    data = response.json()
    assert data["name"] == "Diretor de Tecnologia"
    assert data["description"] == "Cuida da plataforma do Grêmio."
    assert data["is_active"] is True


def test_create_role_duplicate_case_insensitive_returns_409(
    client: TestClient,
) -> None:
    response = client.post("/roles/", json={"name": "  presidente  "})

    assert response.status_code == 409


def test_create_role_blank_name_returns_422(client: TestClient) -> None:
    response = client.post("/roles/", json={"name": "   "})

    assert response.status_code == 422


def test_update_role_partial_patch_preserves_other_fields(
    client: TestClient,
) -> None:
    created = client.post(
        "/roles/",
        json={"name": "Diretor de Eventos", "description": "Descrição inicial."},
    ).json()

    response = client.patch(
        f"/roles/{created['id']}",
        json={"description": "Nova descrição."},
    )

    assert response.status_code == 200
    updated = response.json()
    assert updated["name"] == "Diretor de Eventos"
    assert updated["description"] == "Nova descrição."


def test_update_role_duplicate_name_returns_409(client: TestClient) -> None:
    created = client.post("/roles/", json={"name": "Diretor de Eventos"}).json()

    response = client.patch(
        f"/roles/{created['id']}",
        json={"name": "tesoureiro"},
    )

    assert response.status_code == 409


def test_deactivate_role_soft_delete_and_include_inactive(
    client: TestClient,
) -> None:
    created = client.post("/roles/", json={"name": "Cargo Temporário"}).json()
    role_id = created["id"]

    delete_response = client.delete(f"/roles/{role_id}")
    assert delete_response.status_code == 204

    active_roles = client.get("/roles/").json()
    assert all(role["id"] != role_id for role in active_roles)

    all_roles = client.get("/roles/?include_inactive=true").json()
    deactivated = next(role for role in all_roles if role["id"] == role_id)
    assert deactivated["is_active"] is False


def test_deactivate_role_blocked_when_active_member_assigned(
    client: TestClient,
) -> None:
    role_id = _get_role_id_by_name(client, "Tesoureiro")
    member_resp = client.post(
        "/members/",
        json={"full_name": "Ana Souza", "grade": "2_em", "role_id": role_id},
    )
    assert member_resp.status_code == 201

    delete_response = client.delete(f"/roles/{role_id}")
    assert delete_response.status_code == 409


def test_deactivate_role_allowed_after_member_deactivated(
    client: TestClient,
) -> None:
    role_id = _get_role_id_by_name(client, "Tesoureiro")
    member_id = client.post(
        "/members/",
        json={"full_name": "Ana Souza", "grade": "2_em", "role_id": role_id},
    ).json()["id"]

    assert client.delete(f"/members/{member_id}").status_code == 204
    assert client.delete(f"/roles/{role_id}").status_code == 204

    # Histórico do ex-membro permanece intacto apontando para o cargo antigo
    member_data = client.get(f"/members/{member_id}").json()
    assert member_data["is_active"] is False
    assert member_data["role_id"] == role_id
