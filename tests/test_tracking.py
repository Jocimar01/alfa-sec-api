def test_close_blocked_while_e02_not_validated(client, auditor):
    r = client.post("/tracking/O01/close", headers=auditor)
    assert r.status_code == 409
    assert "E02" in r.json()["detail"]["pending_evidences"]


def test_close_after_all_validated(client, auditor):
    # E01: A_PRODUZIR -> PRODUZIDO -> VALIDADO
    client.post(
        "/evidences/E01/transition",
        json={"to_status": "PRODUZIDO", "executed_at": "2026-11-17T10:00:00", "file_ref": "attachments/E01.pdf"},
        headers=auditor,
    )
    client.post(
        "/evidences/E01/transition",
        json={"to_status": "VALIDADO", "validated_by_role": "AUDITOR"},
        headers=auditor,
    )
    # E02: NAO_EXECUTADO -> PRODUZIDO -> VALIDADO
    client.post(
        "/evidences/E02/transition",
        json={"to_status": "PRODUZIDO", "executed_at": "2026-11-17T11:00:00", "file_ref": "attachments/E02.png"},
        headers=auditor,
    )
    client.post(
        "/evidences/E02/transition",
        json={"to_status": "VALIDADO", "validated_by_role": "AUDITOR"},
        headers=auditor,
    )
    # E03: A_PRODUZIR -> PRODUZIDO -> VALIDADO
    client.post(
        "/evidences/E03/transition",
        json={"to_status": "PRODUZIDO", "executed_at": "2026-11-17T12:00:00", "file_ref": "attachments/E03.pdf"},
        headers=auditor,
    )
    client.post(
        "/evidences/E03/transition",
        json={"to_status": "VALIDADO", "validated_by_role": "AUDITOR"},
        headers=auditor,
    )
    r = client.post("/tracking/O01/close", headers=auditor)
    assert r.status_code == 200, r.text
    assert r.json()["status"] == "ENCERRADO"
