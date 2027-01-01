from uuid import uuid4

from fastapi.testclient import TestClient


def _create_member(
    client: TestClient, full_name: str = "Cauã Hammes", role_name: str = "Presidente"
) -> str:
    roles = client.get("/roles/").json()
    role_id = next(role["id"] for role in roles if role["name"] == role_name)
    resp = client.post(
        "/members/",
        json={"full_name": full_name, "grade": "3_em", "role_id": role_id},
    )
    assert resp.status_code == 201
    return resp.json()["id"]


def test_create_meeting_minimal_defaults_to_scheduled(client: TestClient) -> None:
    response = client.post(
        "/meetings/",
        json={
            "title": "Reunião Ordinária",
            "scheduled_at": "2027-02-10T14:00:00Z",
        },
    )

    assert response.status_code == 201
    data = response.json()
    assert data["title"] == "Reunião Ordinária"
    assert data["status"] == "scheduled"
    assert data["location"] is None
    assert data["agenda"] is None
    assert data["minutes"] is None
    assert data["created_by"] is None
    assert data["created_at"] is not None
    assert data["updated_at"] is not None


def test_create_meeting_full_with_creator_and_normalization(
    client: TestClient,
) -> None:
    member_id = _create_member(client)

    response = client.post(
        "/meetings/",
        json={
            "title": "  Reunião   Interclasse  ",
            "scheduled_at": "2027-02-15T15:30:00Z",
            "location": "  Sala do Grêmio  ",
            "agenda": "  Definir regras e datas.  ",
            "minutes": "   ",
            "created_by_id": member_id,
        },
    )

    assert response.status_code == 201
    data = response.json()
    assert data["title"] == "Reunião Interclasse"
    assert data["location"] == "Sala do Grêmio"
    assert data["agenda"] == "Definir regras e datas."
    assert data["minutes"] is None
    assert data["created_by"] == {"id": member_id, "full_name": "Cauã Hammes"}


def test_create_meeting_nonexistent_creator_returns_404(client: TestClient) -> None:
    response = client.post(
        "/meetings/",
        json={
            "title": "Reunião Teste",
            "scheduled_at": "2027-02-10T14:00:00Z",
            "created_by_id": str(uuid4()),
        },
    )

    assert response.status_code == 404


def test_create_meeting_inactive_creator_returns_400(client: TestClient) -> None:
    member_id = _create_member(client)
    assert client.delete(f"/members/{member_id}").status_code == 204

    response = client.post(
        "/meetings/",
        json={
            "title": "Reunião Teste",
            "scheduled_at": "2027-02-10T14:00:00Z",
            "created_by_id": member_id,
        },
    )

    assert response.status_code == 400


def test_create_meeting_blank_title_returns_422(client: TestClient) -> None:
    response = client.post(
        "/meetings/",
        json={"title": "   ", "scheduled_at": "2027-02-10T14:00:00Z"},
    )

    assert response.status_code == 422


def test_list_meetings_orders_by_scheduled_at_desc_and_filters(
    client: TestClient,
) -> None:
    m1 = client.post(
        "/meetings/",
        json={
            "title": "Planejamento Fevereiro",
            "scheduled_at": "2027-02-05T14:00:00Z",
            "status": "completed",
        },
    ).json()["id"]
    m2 = client.post(
        "/meetings/",
        json={
            "title": "Organização Interclasse",
            "scheduled_at": "2027-02-20T14:00:00Z",
        },
    ).json()["id"]
    m3 = client.post(
        "/meetings/",
        json={
            "title": "Reunião Cancelada",
            "scheduled_at": "2027-02-25T14:00:00Z",
        },
    ).json()["id"]
    assert client.delete(f"/meetings/{m3}").status_code == 204

    # Padrão esconde canceladas e ordena da mais recente para a mais antiga
    default_list = client.get("/meetings/").json()
    assert [m["id"] for m in default_list] == [m2, m1]

    # include_cancelled mostra todas
    with_cancelled = client.get("/meetings/?include_cancelled=true").json()
    assert [m["id"] for m in with_cancelled] == [m3, m2, m1]

    # Filtro por status (alias na URL)
    completed = client.get("/meetings/?status=completed").json()
    assert [m["id"] for m in completed] == [m1]

    cancelled = client.get("/meetings/?status=cancelled").json()
    assert [m["id"] for m in cancelled] == [m3]

    # Filtro por intervalo de datas
    in_range = client.get(
        "/meetings/?from_date=2027-02-10T00:00:00Z&to_date=2027-02-22T00:00:00Z"
    ).json()
    assert [m["id"] for m in in_range] == [m2]

    # Busca por título
    searched = client.get("/meetings/?search=interclasse").json()
    assert [m["id"] for m in searched] == [m2]


def test_get_meeting_not_found_returns_404(client: TestClient) -> None:
    response = client.get(f"/meetings/{uuid4()}")

    assert response.status_code == 404


def test_update_meeting_records_minutes_and_completes(client: TestClient) -> None:
    created = client.post(
        "/meetings/",
        json={
            "title": "Reunião da Diretoria",
            "scheduled_at": "2027-02-12T16:00:00Z",
        },
    ).json()

    response = client.patch(
        f"/meetings/{created['id']}",
        json={
            "minutes": "Presentes: diretoria completa. Aprovado o calendário.",
            "status": "completed",
        },
    )

    assert response.status_code == 200
    data = response.json()
    assert data["title"] == "Reunião da Diretoria"
    assert data["status"] == "completed"
    assert "calendário" in data["minutes"]


def test_update_meeting_can_clear_optional_fields(client: TestClient) -> None:
    member_id = _create_member(client)
    created = client.post(
        "/meetings/",
        json={
            "title": "Reunião Geral",
            "scheduled_at": "2027-02-12T16:00:00Z",
            "location": "Pátio",
            "agenda": "Pauta inicial",
            "created_by_id": member_id,
        },
    ).json()

    response = client.patch(
        f"/meetings/{created['id']}",
        json={"location": None, "agenda": None, "created_by_id": None},
    )

    assert response.status_code == 200
    data = response.json()
    assert data["location"] is None
    assert data["agenda"] is None
    assert data["created_by_id"] is None
    assert data["created_by"] is None


def test_update_meeting_rejects_null_on_required_fields(client: TestClient) -> None:
    created = client.post(
        "/meetings/",
        json={
            "title": "Reunião Geral",
            "scheduled_at": "2027-02-12T16:00:00Z",
        },
    ).json()

    for field in ("title", "scheduled_at", "status"):
        response = client.patch(f"/meetings/{created['id']}", json={field: None})
        assert response.status_code == 422, f"Expected 422 for {field}=None"


def test_update_meeting_rejects_inactive_creator(client: TestClient) -> None:
    member_id = _create_member(client)
    assert client.delete(f"/members/{member_id}").status_code == 204
    created = client.post(
        "/meetings/",
        json={
            "title": "Reunião Geral",
            "scheduled_at": "2027-02-12T16:00:00Z",
        },
    ).json()

    response = client.patch(
        f"/meetings/{created['id']}",
        json={"created_by_id": member_id},
    )

    assert response.status_code == 400


def test_cancel_meeting_transitions_status_to_cancelled(client: TestClient) -> None:
    created = client.post(
        "/meetings/",
        json={
            "title": "Reunião Extraordinária",
            "scheduled_at": "2027-02-18T14:00:00Z",
        },
    ).json()

    delete_resp = client.delete(f"/meetings/{created['id']}")
    assert delete_resp.status_code == 204

    fetched = client.get(f"/meetings/{created['id']}").json()
    assert fetched["status"] == "cancelled"


def test_cancel_completed_meeting_returns_409(client: TestClient) -> None:
    created = client.post(
        "/meetings/",
        json={
            "title": "Reunião Encerrada",
            "scheduled_at": "2027-02-01T14:00:00Z",
            "status": "completed",
        },
    ).json()

    response = client.delete(f"/meetings/{created['id']}")

    assert response.status_code == 409
