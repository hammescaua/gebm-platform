from datetime import UTC, datetime, timedelta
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


def _create_meeting(
    client: TestClient, title: str = "Reunião Interclasse"
) -> str:
    resp = client.post(
        "/meetings/",
        json={"title": title, "scheduled_at": "2027-02-15T14:00:00Z"},
    )
    assert resp.status_code == 201
    return resp.json()["id"]


def test_create_task_unassigned_minimal_defaults(client: TestClient) -> None:
    response = client.post("/tasks/", json={"title": "Reservar quadra"})

    assert response.status_code == 201
    data = response.json()
    assert data["title"] == "Reservar quadra"
    assert data["status"] == "todo"
    assert data["priority"] == "medium"
    assert data["due_date"] is None
    assert data["assignee_id"] is None
    assert data["assignee"] is None
    assert data["meeting_id"] is None
    assert data["meeting"] is None
    assert data["completed_at"] is None


def test_create_task_full_with_assignee_meeting_and_normalization(
    client: TestClient,
) -> None:
    member_id = _create_member(client)
    meeting_id = _create_meeting(client)

    response = client.post(
        "/tasks/",
        json={
            "title": "  Comprar   troféus  ",
            "description": "  Troféus de ouro e prata.  ",
            "priority": "high",
            "due_date": "2027-03-10",
            "assignee_id": member_id,
            "meeting_id": meeting_id,
        },
    )

    assert response.status_code == 201
    data = response.json()
    assert data["title"] == "Comprar troféus"
    assert data["description"] == "Troféus de ouro e prata."
    assert data["priority"] == "high"
    assert data["due_date"] == "2027-03-10"
    assert data["assignee"] == {"id": member_id, "full_name": "Cauã Hammes"}
    assert data["meeting"] == {"id": meeting_id, "title": "Reunião Interclasse"}


def test_create_task_nonexistent_assignee_returns_404(client: TestClient) -> None:
    response = client.post(
        "/tasks/",
        json={"title": "Tarefa teste", "assignee_id": str(uuid4())},
    )

    assert response.status_code == 404


def test_create_task_inactive_assignee_returns_400(client: TestClient) -> None:
    member_id = _create_member(client)
    assert client.delete(f"/members/{member_id}").status_code == 204

    response = client.post(
        "/tasks/",
        json={"title": "Tarefa teste", "assignee_id": member_id},
    )

    assert response.status_code == 400


def test_create_task_nonexistent_meeting_returns_404(client: TestClient) -> None:
    response = client.post(
        "/tasks/",
        json={"title": "Tarefa teste", "meeting_id": str(uuid4())},
    )

    assert response.status_code == 404


def test_create_task_cancelled_meeting_returns_400(client: TestClient) -> None:
    meeting_id = _create_meeting(client)
    assert client.delete(f"/meetings/{meeting_id}").status_code == 204

    response = client.post(
        "/tasks/",
        json={"title": "Tarefa teste", "meeting_id": meeting_id},
    )

    assert response.status_code == 400


def test_create_task_blank_title_returns_422(client: TestClient) -> None:
    response = client.post("/tasks/", json={"title": "   "})

    assert response.status_code == 422


def test_list_tasks_orders_by_due_date_nulls_last_and_hides_cancelled(
    client: TestClient,
) -> None:
    t_no_date = client.post("/tasks/", json={"title": "Sem prazo"}).json()["id"]
    t_later = client.post(
        "/tasks/", json={"title": "Prazo depois", "due_date": "2027-04-01"}
    ).json()["id"]
    t_sooner = client.post(
        "/tasks/", json={"title": "Prazo urgente", "due_date": "2027-02-01"}
    ).json()["id"]
    t_cancelled = client.post(
        "/tasks/", json={"title": "Cancelada", "due_date": "2027-01-15"}
    ).json()["id"]
    assert client.delete(f"/tasks/{t_cancelled}").status_code == 204

    default_list = client.get("/tasks/").json()
    assert [t["id"] for t in default_list] == [t_sooner, t_later, t_no_date]

    with_cancelled = client.get("/tasks/?include_cancelled=true").json()
    assert [t["id"] for t in with_cancelled] == [
        t_cancelled,
        t_sooner,
        t_later,
        t_no_date,
    ]


def test_list_tasks_filters_by_domain_criteria(client: TestClient) -> None:
    member_id = _create_member(client)
    meeting_id = _create_meeting(client)
    today = datetime.now(UTC).date()
    yesterday = (today - timedelta(days=1)).isoformat()
    next_week = (today + timedelta(days=7)).isoformat()

    overdue_task = client.post(
        "/tasks/",
        json={
            "title": "Publicar edital interclasse",
            "priority": "high",
            "due_date": yesterday,
            "assignee_id": member_id,
            "meeting_id": meeting_id,
        },
    ).json()["id"]
    done_past_task = client.post(
        "/tasks/",
        json={
            "title": "Tarefa antiga concluída",
            "status": "done",
            "due_date": yesterday,
        },
    ).json()["id"]
    unassigned_task = client.post(
        "/tasks/",
        json={
            "title": "Comprar fita isolante",
            "priority": "low",
            "due_date": next_week,
        },
    ).json()["id"]

    assert [t["id"] for t in client.get("/tasks/?priority=high").json()] == [
        overdue_task
    ]
    assert [t["id"] for t in client.get("/tasks/?status=done").json()] == [
        done_past_task
    ]
    assert [
        t["id"] for t in client.get(f"/tasks/?assignee_id={member_id}").json()
    ] == [overdue_task]
    assert [
        t["id"] for t in client.get(f"/tasks/?meeting_id={meeting_id}").json()
    ] == [overdue_task]
    assert [
        t["id"] for t in client.get("/tasks/?unassigned_only=true").json()
    ] == [done_past_task, unassigned_task]
    assert [
        t["id"] for t in client.get("/tasks/?overdue_only=true").json()
    ] == [overdue_task]
    assert [
        t["id"] for t in client.get(f"/tasks/?due_before={yesterday}").json()
    ] == [done_past_task, overdue_task]
    assert [
        t["id"] for t in client.get("/tasks/?search=edital").json()
    ] == [overdue_task]


def test_get_task_not_found_returns_404(client: TestClient) -> None:
    response = client.get(f"/tasks/{uuid4()}")

    assert response.status_code == 404


def test_update_task_claim_complete_and_reopen_manages_completed_at(
    client: TestClient,
) -> None:
    member_id = _create_member(client)
    task_id = client.post("/tasks/", json={"title": "Organizar som"}).json()["id"]

    # Alguém assume a tarefa e coloca em andamento
    claimed = client.patch(
        f"/tasks/{task_id}",
        json={"assignee_id": member_id, "status": "in_progress"},
    )
    assert claimed.status_code == 200
    assert claimed.json()["assignee"]["id"] == member_id
    assert claimed.json()["completed_at"] is None

    # Conclui -> completed_at é preenchido automaticamente
    done = client.patch(f"/tasks/{task_id}", json={"status": "done"})
    assert done.status_code == 200
    assert done.json()["completed_at"] is not None

    # Reabre -> completed_at é limpo automaticamente
    reopened = client.patch(f"/tasks/{task_id}", json={"status": "todo"})
    assert reopened.status_code == 200
    assert reopened.json()["completed_at"] is None


def test_update_task_can_clear_optional_fields(client: TestClient) -> None:
    member_id = _create_member(client)
    meeting_id = _create_meeting(client)
    task_id = client.post(
        "/tasks/",
        json={
            "title": "Fazer cartazes",
            "description": "Cartazes coloridos",
            "due_date": "2027-03-01",
            "assignee_id": member_id,
            "meeting_id": meeting_id,
        },
    ).json()["id"]

    response = client.patch(
        f"/tasks/{task_id}",
        json={
            "description": None,
            "due_date": None,
            "assignee_id": None,
            "meeting_id": None,
        },
    )

    assert response.status_code == 200
    data = response.json()
    assert data["description"] is None
    assert data["due_date"] is None
    assert data["assignee_id"] is None
    assert data["assignee"] is None
    assert data["meeting_id"] is None
    assert data["meeting"] is None


def test_update_task_rejects_null_on_required_fields(client: TestClient) -> None:
    task_id = client.post("/tasks/", json={"title": "Fazer cartazes"}).json()["id"]

    for field in ("title", "status", "priority"):
        response = client.patch(f"/tasks/{task_id}", json={field: None})
        assert response.status_code == 422, f"Expected 422 for {field}=None"


def test_update_task_rejects_inactive_assignee_and_cancelled_meeting(
    client: TestClient,
) -> None:
    member_id = _create_member(client)
    meeting_id = _create_meeting(client)
    assert client.delete(f"/members/{member_id}").status_code == 204
    assert client.delete(f"/meetings/{meeting_id}").status_code == 204

    task_id = client.post("/tasks/", json={"title": "Fazer cartazes"}).json()["id"]

    assert (
        client.patch(f"/tasks/{task_id}", json={"assignee_id": member_id}).status_code
        == 400
    )
    assert (
        client.patch(f"/tasks/{task_id}", json={"meeting_id": meeting_id}).status_code
        == 400
    )


def test_cancel_task_and_block_cancelling_done_task(client: TestClient) -> None:
    t_open = client.post("/tasks/", json={"title": "Tarefa aberta"}).json()["id"]
    t_done = client.post(
        "/tasks/", json={"title": "Tarefa concluída", "status": "done"}
    ).json()["id"]

    assert client.delete(f"/tasks/{t_open}").status_code == 204
    assert client.get(f"/tasks/{t_open}").json()["status"] == "cancelled"
    assert client.delete(f"/tasks/{t_done}").status_code == 409
