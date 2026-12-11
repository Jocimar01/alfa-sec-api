def test_e02_starts_nao_executado(client, auditor):
    r = client.get("/evidences/E02", headers=auditor)
    assert r.status_code == 200
    assert r.json()["status"] == "NAO_EXECUTADO"
    assert "17/11" in r.json()["limitation"]


def test_transition_invalid_returns_409(client, auditor):
    r = client.post(
        "/evidences/E02/transition",
        json={"to_status": "VALIDADO", "validated_by_role": "AUDITOR"},
        headers=auditor,
    )
    assert r.status_code == 409


def test_only_auditor_validates(client, ti):
    r = client.post(
        "/evidences/E01/transition",
        json={"to_status": "VALIDADO", "validated_by_role": "AUDITOR"},
        headers=ti,
    )
    assert r.status_code == 403


def test_e02_needs_executed_at_and_file_ref(client, auditor):
    r = client.post(
        "/evidences/E02/transition",
        json={"to_status": "PRODUZIDO"},
        headers=auditor,
    )
    assert r.status_code == 422


def test_forbidden_field_rejected(client, ti):
    r = client.post(
        "/evidences",
        json={"id": "E04", "control_id": "C01", "description": "x", "password": "abc"},
        headers=ti,
    )
    assert r.status_code == 422


def test_private_key_content_rejected(client, ti):
    r = client.post(
        "/evidences",
        json={"id": "E05", "control_id": "C01", "description": "-----BEGIN RSA PRIVATE KEY-----"},
        headers=ti,
    )
    assert r.status_code == 422
