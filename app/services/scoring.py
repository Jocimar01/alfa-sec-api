"""Cálculo de score e nível; regras de transição de evidências."""

LEVEL_BOUNDARIES = [
    (2, "BAIXO"),
    (4, "MEDIO"),
    (9, "ALTO"),
]


def compute_score(probability: int, impact: int) -> int:
    if not 1 <= probability <= 3:
        raise ValueError("probability deve estar entre 1 e 3")
    if not 1 <= impact <= 3:
        raise ValueError("impact deve estar entre 1 e 3")
    return probability * impact


def compute_level(score: int) -> str:
    for upper, name in LEVEL_BOUNDARIES:
        if score <= upper:
            return name
    raise ValueError(f"score inválido: {score}")


def validate_evidence_transition(
    current: str,
    to_status: str,
    payload: dict,
) -> tuple[bool, str, int]:
    """Devolve (ok, mensagem_de_erro, status_code_sugerido).

    status_code: 409 para transição de estado inválida (ordem errada),
    422 para dados em falta/invalidos para uma transição que, em si, é permitida.
    """
    if to_status not in ("A_PRODUZIR", "NAO_EXECUTADO", "PRODUZIDO", "VALIDADO"):
        return False, f"estado desconhecido: {to_status}", 422

    if current == to_status:
        return False, "estado igual ao atual", 409

    if to_status == "NAO_EXECUTADO":
        if current not in ("A_PRODUZIR",):
            return False, f"transição {current}->NAO_EXECUTADO não permitida", 409
        if not payload.get("limitation"):
            return False, "limitation é obrigatória em NAO_EXECUTADO", 422
        return True, "", 200

    if to_status == "PRODUZIDO":
        if current not in ("A_PRODUZIR", "NAO_EXECUTADO"):
            return False, f"transição {current}->PRODUZIDO não permitida", 409
        if not payload.get("executed_at"):
            return False, "executed_at obrigatório em PRODUZIDO", 422
        if not payload.get("file_ref"):
            return False, "file_ref obrigatório em PRODUZIDO", 422
        return True, "", 200

    if to_status == "VALIDADO":
        if current != "PRODUZIDO":
            return False, "só PRODUZIDO pode transitar para VALIDADO", 409
        if not payload.get("validated_by_role"):
            return False, "validated_by_role obrigatório em VALIDADO", 422
        return True, "", 200

    if to_status == "A_PRODUZIR":
        return False, f"transição {current}->A_PRODUZIR não permitida", 409

    return False, f"estado desconhecido: {to_status}", 422


def can_close_tracking(evidence_ids: list[str], evidences_by_id: dict) -> tuple[bool, list[str]]:
    pending = [eid for eid in evidence_ids if evidences_by_id.get(eid, {}).get("status") != "VALIDADO"]
    return len(pending) == 0, pending
