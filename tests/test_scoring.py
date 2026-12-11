import pytest

from app.services.scoring import compute_level, compute_score


def test_score_and_level():
    assert compute_score(2, 3) == 6
    assert compute_level(6) == "ALTO"
    assert compute_level(2) == "BAIXO"
    assert compute_level(4) == "MEDIO"


def test_score_invalid():
    with pytest.raises(ValueError):
        compute_score(0, 3)
    with pytest.raises(ValueError):
        compute_score(4, 3)


def test_priority_alto_before_medio(client, auditor):
    r = client.get("/risks", headers=auditor)
    assert r.status_code == 200
    levels = [x["level"] for x in r.json()]
    assert levels[0] == "ALTO"


def test_evidence_transition_rules():
    from app.services.scoring import validate_evidence_transition
    ok, _, code = validate_evidence_transition("A_PRODUZIR", "PRODUZIDO", {})
    assert not ok
    assert code == 422
    ok, _, code = validate_evidence_transition("PRODUZIDO", "VALIDADO", {"validated_by_role": "AUDITOR"})
    assert ok
