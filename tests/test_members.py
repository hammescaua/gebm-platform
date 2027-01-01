from uuid import uuid4

from fastapi.testclient import TestClient


def _get_role_id_by_name(client: TestClient, name: str) -> str:
    roles = client.get("/roles/").json()
    return next(role["id"] for role in roles if role["name"] == name)


def _create_inactive_role(client: TestClient, name: str = "Cargo Antigo") -> str:
    role_id = client.post("/roles/", json={"name": name}).json()["id"]
    assert client.delete(f"/roles/{role_id}").status_code == 204
    return role_id


def test_create_member_normalizes_name_and_class_group(client: TestClient) -> None:
    vp_id = _get_role_id_by_name(client, "Vice-Presidente")

    response = client.post(
        "/members/",
        json={
            "full_name": "  Cauã   Hammes  ",
            "grade": "3_em",
            "class_group": " a ",
            "role_id": vp_id,
        },
    )

    assert response.status_code == 201
    data = response.json()
    assert data["full_name"] == "Cauã Hammes"
    assert data["grade"] == "3_em"
    assert data["class_group"] == "A"
    assert data["role_id"] == vp_id
    assert data["role"] == {"id": vp_id, "name": "Vice-Presidente"}
    assert data["is_active"] is True


def test_create_member_without_class_group(client: TestClient) -> None:
    helper_id = _get_role_id_by_name(client, "Ajudante")

    response = client.post(
        "/members/",
        json={
            "full_name": "Lucas Pereira",
            "grade": "9_ef",
            "role_id": helper_id,
        },
    )

    assert response.status_code == 201
    assert response.json()["class_group"] is None


def test_create_member_nonexistent_role_returns_404(client: TestClient) -> None:
    response = client.post(
        "/members/",
        json={
            "full_name": "Maria Lima",
            "grade": "1_em",
            "role_id": str(uuid4()),
        },
    )

    assert response.status_code == 404


def test_create_member_inactive_role_returns_400(client: TestClient) -> None:
    inactive_role_id = _create_inactive_role(client)

    response = client.post(
        "/members/",
        json={
            "full_name": "Maria Lima",
            "grade": "1_em",
            "role_id": inactive_role_id,
        },
    )

    assert response.status_code == 400


def test_create_member_invalid_grade_returns_422(client: TestClient) -> None:
    helper_id = _get_role_id_by_name(client, "Ajudante")

    response = client.post(
        "/members/",
        json={
            "full_name": "Joãozinho",
            "grade": "5_ef",
            "role_id": helper_id,
        },
    )

    assert response.status_code == 422


def test_list_members_filters_by_grade_role_and_search(client: TestClient) -> None:
    pres_id = _get_role_id_by_name(client, "Presidente")
    helper_id = _get_role_id_by_name(client, "Ajudante")

    client.post(
        "/members/",
        json={
            "full_name": "Cauã Hammes",
            "grade": "3_em",
            "class_group": "A",
            "role_id": pres_id,
        },
    )
    client.post(
        "/members/",
        json={
            "full_name": "Pedro Alves",
            "grade": "8_ef",
            "class_group": "B",
            "role_id": helper_id,
        },
    )

    by_grade = client.get("/members/?grade=3_em").json()
    assert len(by_grade) == 1
    assert by_grade[0]["full_name"] == "Cauã Hammes"

    by_role = client.get(f"/members/?role_id={helper_id}").json()
    assert len(by_role) == 1
    assert by_role[0]["full_name"] == "Pedro Alves"

    by_search = client.get("/members/?search=hammes").json()
    assert len(by_search) == 1
    assert by_search[0]["full_name"] == "Cauã Hammes"

    empty = client.get("/members/?grade=6_ef").json()
    assert empty == []


def test_get_member_not_found_returns_404(client: TestClient) -> None:
    response = client.get(f"/members/{uuid4()}")

    assert response.status_code == 404


def test_update_member_can_clear_class_group_to_null(client: TestClient) -> None:
    vp_id = _get_role_id_by_name(client, "Vice-Presidente")
    member_id = client.post(
        "/members/",
        json={
            "full_name": "Cauã Hammes",
            "grade": "3_em",
            "class_group": "A",
            "role_id": vp_id,
        },
    ).json()["id"]

    response = client.patch(f"/members/{member_id}", json={"class_group": None})

    assert response.status_code == 200
    assert response.json()["class_group"] is None


def test_update_member_rejects_null_on_required_fields(client: TestClient) -> None:
    vp_id = _get_role_id_by_name(client, "Vice-Presidente")
    member_id = client.post(
        "/members/",
        json={"full_name": "Cauã Hammes", "grade": "3_em", "role_id": vp_id},
    ).json()["id"]

    for field in ("full_name", "grade", "role_id", "is_active"):
        response = client.patch(f"/members/{member_id}", json={field: None})
        assert response.status_code == 422, f"Expected 422 for {field}=None"


def test_update_member_change_role_updates_nested_role(client: TestClient) -> None:
    vp_id = _get_role_id_by_name(client, "Vice-Presidente")
    pres_id = _get_role_id_by_name(client, "Presidente")
    member_id = client.post(
        "/members/",
        json={"full_name": "Cauã Hammes", "grade": "3_em", "role_id": vp_id},
    ).json()["id"]

    response = client.patch(f"/members/{member_id}", json={"role_id": pres_id})

    assert response.status_code == 200
    data = response.json()
    assert data["role_id"] == pres_id
    assert data["role"] == {"id": pres_id, "name": "Presidente"}


def test_update_member_rejects_inactive_role(client: TestClient) -> None:
    vp_id = _get_role_id_by_name(client, "Vice-Presidente")
    inactive_role_id = _create_inactive_role(client)
    member_id = client.post(
        "/members/",
        json={"full_name": "Cauã Hammes", "grade": "3_em", "role_id": vp_id},
    ).json()["id"]

    response = client.patch(
        f"/members/{member_id}",
        json={"role_id": inactive_role_id},
    )

    assert response.status_code == 400


def test_deactivate_member_soft_delete_and_include_inactive(
    client: TestClient,
) -> None:
    vp_id = _get_role_id_by_name(client, "Vice-Presidente")
    member_id = client.post(
        "/members/",
        json={"full_name": "Cauã Hammes", "grade": "3_em", "role_id": vp_id},
    ).json()["id"]

    assert client.delete(f"/members/{member_id}").status_code == 204
    assert client.get("/members/").json() == []

    all_members = client.get("/members/?include_inactive=true").json()
    assert len(all_members) == 1
    assert all_members[0]["id"] == member_id
    assert all_members[0]["is_active"] is False


def test_reactivate_member_blocked_if_role_became_inactive(
    client: TestClient,
) -> None:
    role_id = client.post("/roles/", json={"name": "Cargo Provisório"}).json()["id"]
    member_id = client.post(
        "/members/",
        json={"full_name": "Cauã Hammes", "grade": "3_em", "role_id": role_id},
    ).json()["id"]

    assert client.delete(f"/members/{member_id}").status_code == 204
    assert client.delete(f"/roles/{role_id}").status_code == 204

    reactivate = client.patch(f"/members/{member_id}", json={"is_active": True})
    assert reactivate.status_code == 400
