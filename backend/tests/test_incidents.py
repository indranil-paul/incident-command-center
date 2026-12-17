


def test_create_incident(client):
    payload = {
        "title": "Payment service high latency",
        "description": "Payment API response time increased significantly.",
        "severity": "critical",
        "source": "simulator",
    }

    response = client.post("/api/v1/incidents", json=payload)

    assert response.status_code == 201

    data = response.json()

    assert data["title"] == payload["title"]
    assert data["severity"] == "critical"
    assert data["status"] == "open"
    assert data["source"] == "simulator"
    assert "id" in data


def test_list_incidents(client):
    payload = {
        "title": "Database connection pool exhausted",
        "description": "Database connections are exhausted.",
        "severity": "high",
    }

    client.post("/api/v1/incidents", json=payload)

    response = client.get("/api/v1/incidents")

    assert response.status_code == 200
    assert len(response.json()) == 1


def test_get_incident(client):
    payload = {
        "title": "Inventory service unavailable",
        "description": "Inventory service is not responding.",
        "severity": "high",
    }

    create_response = client.post("/api/v1/incidents", json=payload)
    incident_id = create_response.json()["id"]

    response = client.get(f"/api/v1/incidents/{incident_id}")

    assert response.status_code == 200
    assert response.json()["id"] == incident_id


def test_update_incident(client):
    payload = {
        "title": "Payment service high latency",
        "description": "Payment API response time increased.",
        "severity": "critical",
    }

    create_response = client.post("/api/v1/incidents", json=payload)
    incident_id = create_response.json()["id"]

    response = client.patch(
        f"/api/v1/incidents/{incident_id}",
        json={"status": "investigating"},
    )

    assert response.status_code == 200
    assert response.json()["status"] == "investigating"


def test_delete_incident(client):
    payload = {
        "title": "Database connection issue",
        "description": "Database connection failures detected.",
    }

    create_response = client.post("/api/v1/incidents", json=payload)
    incident_id = create_response.json()["id"]

    response = client.delete(f"/api/v1/incidents/{incident_id}")

    assert response.status_code == 204

    get_response = client.get(f"/api/v1/incidents/{incident_id}")

    assert get_response.status_code == 404


def test_create_incident_with_invalid_severity(client):
    payload = {
        "title": "Payment service issue",
        "description": "Payment service is unavailable.",
        "severity": "unknown",
    }

    response = client.post("/api/v1/incidents", json=payload)

    assert response.status_code == 422


def test_get_nonexistent_incident(client):
    response = client.get(
        "/api/v1/incidents/00000000-0000-0000-0000-000000000001"
    )

    assert response.status_code == 404


def test_list_incidents_with_filters(client):
    client.post(
        "/api/v1/incidents",
        json={
            "title": "Payment service outage",
            "description": "Payment service is unavailable.",
            "severity": "critical",
            "source": "test",
        },
    )

    response = client.get(
        "/api/v1/incidents?status=open&severity=critical"
    )

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["severity"] == "critical"


def test_list_incidents_pagination(client):
    for index in range(3):
        client.post(
            "/api/v1/incidents",
            json={
                "title": f"Test incident {index}",
                "description": "Testing incident pagination.",
                "severity": "medium",
                "source": "test",
            },
        )

    response = client.get("/api/v1/incidents?skip=0&limit=2")
    assert response.status_code == 200
    assert len(response.json()) == 2


def test_incident_detail_includes_alerts(client):
    incident_response = client.post(
        "/api/v1/incidents",
        json={
            "title": "Payment service outage",
            "description": "Payment service is unavailable.",
            "severity": "critical",
            "source": "test",
        },
    )
    incident_id = incident_response.json()["id"]

    alert_response = client.post(
        "/api/v1/alerts",
        json={
            "external_id": "TEST-DETAIL-001",
            "source": "test",
            "service": "payment",
            "name": "Payment latency",
            "description": "Payment latency is too high.",
            "severity": "critical",
            "status": "firing",
            "labels": {},
            "metadata": {},
            "occurred_at": "2026-12-10T00:00:00Z",
        },
    )

    assert alert_response.status_code == 201

    # The alert correlator creates or finds an incident by service.
    # Attach it explicitly to the incident created in this test.
    # This keeps the test focused on the detail endpoint.
    from uuid import UUID
    from app.database.connection import get_db
    from app.main import app

    db_override = app.dependency_overrides[get_db]
    db = next(db_override())
    try:
        from app.database.models import Alert

        alert = db.get(Alert, UUID(alert_response.json()["id"]))
        alert.incident_id = UUID(incident_id)
        db.commit()
    finally:
        db.close()

    response = client.get(f"/api/v1/incidents/{incident_id}")

    assert response.status_code == 200
    assert isinstance(response.json()["alerts"], list)
    assert len(response.json()["alerts"]) == 1
    assert response.json()["alerts"][0]["name"] == "Payment latency"
    