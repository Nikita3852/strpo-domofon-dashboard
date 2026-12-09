from seed import seed


def test_health(client):
    r = client.get("/api/health")
    assert r.status_code == 200
    assert r.json["ok"] is True


def test_openapi_and_docs(client):
    spec = client.get("/api/openapi.json")
    assert spec.status_code == 200
    assert spec.json["info"]["title"] == "Research Dashboard API"
    docs = client.get("/api/docs")
    assert docs.status_code == 200
    assert b"swagger" in docs.data.lower()


def test_validation_reject(client):
    r = client.post("/api/v1/events", json={"panel_code": "X", "event_type": "nope", "severity": "info", "message": "a"})
    assert r.status_code == 400
    assert "details" in r.json


def test_seed_panels_risk_and_aggregate(client):
    seed(force=True)
    panels = client.get("/api/v1/panels")
    assert panels.status_code == 200
    assert len(panels.json["items"]) == 12

    risk = client.get("/api/v1/risk")
    reasons = {row["code"]: row["reason"] for row in risk.json["items"]}
    assert reasons["SYN-P-012"] == "много SIP-ошибок"
    assert reasons["SYN-N-023"] == "серия перезагрузок"
    assert reasons["SYN-A-003"] == "панель давно молчит"
    assert reasons["SYN-A-001"] == "норма"

    agg = client.get("/api/v1/metrics/aggregate?interval=hour")
    assert agg.status_code == 200
    assert agg.json["items"]

    created = client.post(
        "/api/v1/events",
        json={
            "panel_code": "SYN-A-001",
            "event_type": "door_open",
            "severity": "info",
            "message": "тест приёма события",
        },
    )
    assert created.status_code == 201

    snap = client.post(
        "/api/v1/risk-assessments",
        json={"panel_code": "SYN-A-001", "reason": "норма", "score": 10, "details": "тест анализатора"},
    )
    assert snap.status_code == 201


def test_discovery_fallback(client):
    r = client.post(
        "/discovery/register",
        json={"id": "generator-test", "name": "generator", "address": "generator:8000", "tags": ["iot"]},
    )
    assert r.status_code == 200
    listed = client.get("/discovery/services?tag=iot")
    ids = [x["id"] for x in listed.json["items"]]
    assert "generator-test" in ids


def test_event_and_panel_crud(client):
    seed(force=True)
    created = client.post(
        "/api/v1/events",
        json={
            "panel_code": "SYN-A-001",
            "event_type": "key_ok",
            "severity": "info",
            "message": "черновик",
        },
    )
    assert created.status_code == 201
    event_id = created.json["id"]

    one = client.get(f"/api/v1/events/{event_id}")
    assert one.status_code == 200
    assert one.json["message"] == "черновик"

    updated = client.put(f"/api/v1/events/{event_id}", json={"message": "исправлено на стенде"})
    assert updated.status_code == 200
    assert updated.json["message"] == "исправлено на стенде"

    empty = client.put(f"/api/v1/events/{event_id}", json={})
    assert empty.status_code == 400

    deleted = client.delete(f"/api/v1/events/{event_id}")
    assert deleted.status_code == 200
    assert client.get(f"/api/v1/events/{event_id}").status_code == 404

    panel = client.put("/api/v1/panels/SYN-A-001", json={"firmware": "9.9.9"})
    assert panel.status_code == 200
    assert panel.json["firmware"] == "9.9.9"


def test_unknown_panel(client):
    seed(force=True)
    r = client.post(
        "/api/v1/events",
        json={"panel_code": "NO-SUCH", "event_type": "door_open", "severity": "info", "message": "x"},
    )
    assert r.status_code == 404
