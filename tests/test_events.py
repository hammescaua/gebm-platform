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


def test_create_announcement_minimal_defaults(client: TestClient) -> None:
    response = client.post(
        "/events/",
        json={"title": "Comunicado: Recreio estendido", "kind": "announcement"},
    )

    assert response.status_code == 201
    data = response.json()
    assert data["title"] == "Comunicado: Recreio estendido"
    assert data["kind"] == "announcement"
    assert data["status"] == "draft"
    assert data["starts_at"] is None
    assert data["ends_at"] is None
    assert data["location"] is None
    assert data["organizer"] is None
    assert data["published_at"] is None


def test_create_published_event_with_organizer_and_normalization(
    client: TestClient,
) -> None:
    member_id = _create_member(client)

    response = client.post(
        "/events/",
        json={
            "title": "  Interclasse   2027  ",
            "kind": "event",
            "description": "  Campeonato anual da escola.  ",
            "starts_at": "2027-04-10T13:00:00Z",
            "ends_at": "2027-04-10T17:00:00Z",
            "location": "  Quadra Poliesportiva  ",
            "status": "published",
            "organizer_id": member_id,
        },
    )

    assert response.status_code == 201
    data = response.json()
    assert data["title"] == "Interclasse 2027"
    assert data["description"] == "Campeonato anual da escola."
    assert data["location"] == "Quadra Poliesportiva"
    assert data["status"] == "published"
    assert data["published_at"] is not None
    assert data["organizer"] == {"id": member_id, "full_name": "Cauã Hammes"}


def test_create_event_ends_at_without_starts_at_returns_422(
    client: TestClient,
) -> None:
    response = client.post(
        "/events/",
        json={"title": "Evento sem início", "ends_at": "2027-04-10T17:00:00Z"},
    )

    assert response.status_code == 422


def test_create_event_ends_before_starts_returns_422(client: TestClient) -> None:
    response = client.post(
        "/events/",
        json={
            "title": "Evento invertido",
            "starts_at": "2027-04-10T17:00:00Z",
            "ends_at": "2027-04-10T13:00:00Z",
        },
    )

    assert response.status_code == 422


def test_create_event_nonexistent_organizer_returns_404(client: TestClient) -> None:
    response = client.post(
        "/events/",
        json={"title": "Evento teste", "organizer_id": str(uuid4())},
    )

    assert response.status_code == 404


def test_create_event_inactive_organizer_returns_400(client: TestClient) -> None:
    member_id = _create_member(client)
    assert client.delete(f"/members/{member_id}").status_code == 204

    response = client.post(
        "/events/",
        json={"title": "Evento teste", "organizer_id": member_id},
    )

    assert response.status_code == 400


def test_create_event_blank_title_returns_422(client: TestClient) -> None:
    response = client.post("/events/", json={"title": "   "})

    assert response.status_code == 422


def test_list_events_orders_starts_at_nulls_last_and_hides_cancelled(
    client: TestClient,
) -> None:
    e_no_date = client.post(
        "/events/", json={"title": "Aviso geral", "kind": "announcement"}
    ).json()["id"]
    e_later = client.post(
        "/events/",
        json={"title": "Festa Junina", "starts_at": "2027-06-20T18:00:00Z"},
    ).json()["id"]
    e_sooner = client.post(
        "/events/",
        json={"title": "Interclasse", "starts_at": "2027-04-10T13:00:00Z"},
    ).json()["id"]
    e_cancelled = client.post(
        "/events/",
        json={"title": "Cancelado", "starts_at": "2027-03-01T13:00:00Z"},
    ).json()["id"]
    assert client.delete(f"/events/{e_cancelled}").status_code == 204

    default_list = client.get("/events/").json()
    assert [e["id"] for e in default_list] == [e_sooner, e_later, e_no_date]

    with_cancelled = client.get("/events/?include_cancelled=true").json()
    assert [e["id"] for e in with_cancelled] == [
        e_cancelled,
        e_sooner,
        e_later,
        e_no_date,
    ]


def test_list_events_filters_by_domain_criteria(client: TestClient) -> None:
    member_id = _create_member(client)
    now = datetime.now(UTC)
    past = (now - timedelta(days=5)).isoformat()
    future = (now + timedelta(days=10)).isoformat()

    upcoming_event = client.post(
        "/events/",
        json={
            "title": "Semana Cultural",
            "kind": "event",
            "status": "published",
            "starts_at": future,
            "organizer_id": member_id,
        },
    ).json()["id"]
    draft_future = client.post(
        "/events/",
        json={
            "title": "Sarau em rascunho",
            "kind": "event",
            "status": "draft",
            "starts_at": future,
        },
    ).json()["id"]
    past_announcement = client.post(
        "/events/",
        json={
            "title": "Aviso antigo",
            "kind": "announcement",
            "status": "published",
            "starts_at": past,
        },
    ).json()["id"]

    assert [
        e["id"] for e in client.get("/events/?kind=announcement").json()
    ] == [past_announcement]
    assert [e["id"] for e in client.get("/events/?status=draft").json()] == [
        draft_future
    ]
    assert [
        e["id"] for e in client.get(f"/events/?organizer_id={member_id}").json()
    ] == [upcoming_event]
    assert [
        e["id"] for e in client.get("/events/?upcoming_only=true").json()
    ] == [upcoming_event]
    assert [
        e["id"] for e in client.get("/events/?search=cultural").json()
    ] == [upcoming_event]
    range_start = (now + timedelta(days=1)).strftime("%Y-%m-%dT%H:%M:%SZ")
    range_end = (now + timedelta(days=20)).strftime("%Y-%m-%dT%H:%M:%SZ")
    assert [
        e["id"]
        for e in client.get(
            f"/events/?from_date={range_start}&to_date={range_end}"
        ).json()
    ] == [draft_future, upcoming_event]


def test_get_event_not_found_returns_404(client: TestClient) -> None:
    response = client.get(f"/events/{uuid4()}")

    assert response.status_code == 404


def test_update_event_publish_and_unpublish_manages_published_at(
    client: TestClient,
) -> None:
    event_id = client.post("/events/", json={"title": "Feira de Ciências"}).json()["id"]

    published = client.patch(f"/events/{event_id}", json={"status": "published"})
    assert published.status_code == 200
    assert published.json()["published_at"] is not None

    unpublished = client.patch(f"/events/{event_id}", json={"status": "draft"})
    assert unpublished.status_code == 200
    assert unpublished.json()["published_at"] is None


def test_update_event_validates_cross_field_dates_against_existing_values(
    client: TestClient,
) -> None:
    event_id = client.post(
        "/events/",
        json={
            "title": "Gincana",
            "starts_at": "2027-05-10T14:00:00Z",
            "ends_at": "2027-05-10T18:00:00Z",
        },
    ).json()["id"]

    # Tentar colocar ends_at antes do starts_at salvo -> 400
    assert (
        client.patch(
            f"/events/{event_id}", json={"ends_at": "2027-05-10T10:00:00Z"}
        ).status_code
        == 400
    )
    # Tentar limpar starts_at mantendo ends_at -> 400
    assert (
        client.patch(f"/events/{event_id}", json={"starts_at": None}).status_code
        == 400
    )


def test_update_event_can_clear_optional_fields_and_rejects_null_required(
    client: TestClient,
) -> None:
    member_id = _create_member(client)
    event_id = client.post(
        "/events/",
        json={
            "title": "Evento Geral",
            "description": "Detalhes",
            "location": "Pátio",
            "organizer_id": member_id,
        },
    ).json()["id"]

    cleared = client.patch(
        f"/events/{event_id}",
        json={"description": None, "location": None, "organizer_id": None},
    )
    assert cleared.status_code == 200
    data = cleared.json()
    assert data["description"] is None
    assert data["location"] is None
    assert data["organizer"] is None

    for field in ("title", "kind", "status"):
        assert (
            client.patch(f"/events/{event_id}", json={field: None}).status_code == 422
        )


def test_cancel_published_event_succeeds_with_204(client: TestClient) -> None:
    event_id = client.post(
        "/events/",
        json={"title": "Show ao ar livre", "status": "published"},
    ).json()["id"]

    assert client.delete(f"/events/{event_id}").status_code == 204
    assert client.get(f"/events/{event_id}").json()["status"] == "cancelled"
