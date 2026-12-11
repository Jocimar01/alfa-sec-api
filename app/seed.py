"""Seed idempotente — reflete a base fechada do projeto."""
from sqlalchemy.orm import Session

from app import models, security
from app.services.scoring import compute_level, compute_score


def _mk_user(username: str, password: str, role: str) -> models.User:
    return models.User(username=username, password_hash=security.hash_password(password), role=role)


def seed_all(db: Session) -> None:
    if db.get(models.TrackingRecord, "O01"):
        return  # já semeado

    # ---------- Users ----------
    db.add_all([
        _mk_user("contab", "contab123", "CONTABILIDADE"),
        _mk_user("financeiro", "fin123", "DIRECAO_FINANCEIRA"),
        _mk_user("ti", "ti123", "TI"),
        _mk_user("auditor", "auditor123", "AUDITOR"),
    ])

    # ---------- Assets ----------
    db.add_all([
        models.Asset(
            id="A01", name="Dados bancários dos fornecedores",
            description="IBAN e titular de conta dos fornecedores.",
            usage="Processar pagamentos a fornecedores.",
            support="Ficha do fornecedor no ERP [H — armazenamento específico por confirmar; uso do ERP é facto].",
            owner_role="DIRECAO_FINANCEIRA", technical_support_role="TI",
            classification="CONFIDENCIAL",
            confidentiality="ALTA", integrity="CRITICA", availability="MEDIA",
            justification="A alteração não autorizada desvia pagamentos. A consulta indevida é relevante mas não desvia, por si só.",
            doubts="Responsável formal [NC]; processo de confirmação [NC]; localização exata no ERP [H].",
        ),
        models.Asset(
            id="A02", name="Faturas de fornecedores",
            description="PDF e digitalizações de faturas.",
            usage="Validar valores e suportar auditoria.",
            support="ERP e, possivelmente, M365 [H].",
            owner_role="CONTABILIDADE", technical_support_role="TI",
            classification="INTERNA",
            confidentiality="MEDIA", integrity="ALTA", availability="ALTA",
            justification="Classificação assenta no conteúdo (preços, condições, intervenientes) e no impacto da divulgação.",
            doubts="Suporte em M365 [H]; retenção [NC].",
        ),
        models.Asset(
            id="A03", name="Histórico de pagamentos",
            description="Registos de pagamentos efetuados.",
            usage="Conciliação bancária e auditoria.",
            support="ERP e homebanking [H quanto à localização exata].",
            owner_role="DIRECAO_FINANCEIRA", technical_support_role="TI",
            classification="CONFIDENCIAL",
            confidentiality="ALTA", integrity="ALTA", availability="MEDIA",
            justification="A alteração do histórico pode esconder pagamentos indevidos já ocorridos.",
            doubts="Localização exata [H]; retenção [NC].",
        ),
        models.Asset(
            id="A04", name="Contratos e condições comerciais",
            description="Preços, prazos, condições.",
            usage="Validar faturas.",
            support="ERP ou pasta partilhada M365 [H].",
            owner_role="COMPRAS", technical_support_role="TI",
            classification="CONFIDENCIAL",
            confidentiality="ALTA", integrity="ALTA", availability="MEDIA",
            justification="Informação comercialmente sensível; exposição a concorrentes = perda de poder negocial.",
            doubts="Suporte exato [H]; responsável único [NC].",
        ),
        models.Asset(
            id="A05", name="Credenciais ERP e homebanking",
            description="Credenciais de acesso ao ERP e portal de homebanking.",
            usage="Operar os sistemas financeiros.",
            support="Gestão de identidades, possivelmente AD/M365 [H].",
            owner_role="DIRECAO_FINANCEIRA", technical_support_role="TI",
            classification="CONFIDENCIAL",
            confidentiality="CRITICA", integrity="CRITICA", availability="ALTA",
            justification="Compromisso pode permitir acesso não autorizado; não se afirma execução automática de pagamentos — depende de permissões, MFA, segregação e aprovações.",
            doubts="MFA [NC]; permissões reais [NC]; segregação [H].",
        ),
    ])

    # ---------- Risks ----------
    r01_score = compute_score(2, 3)
    r02_score = compute_score(2, 3)
    db.add_all([
        models.Risk(
            id="R01", asset_id="A01",
            threat="Fraude de alteração de IBAN via email comprometido (BEC).",
            vulnerability="Falta de confirmação por canal independente [H].",
            consequence="Pagamento desviado; perda financeira; dano com fornecedor real.",
            probability=2, impact=3, score=r01_score, level=compute_level(r01_score),
            known_controls="Firewall/acesso remoto geridos [F] não mitigam (eng. social). Sem evidência de dupla confirmação [H].",
            residual_risk="Número do fornecedor comprometido/falsificado; conluio interno. Previsão não verificada.",
            priority=1, status="EM_TRATAMENTO",
        ),
        models.Risk(
            id="R02", asset_id="A05",
            threat="Acesso não autorizado por credenciais comprometidas.",
            vulnerability="Ausência de MFA nas aplicações financeiras [H].",
            consequence="Acesso direto ao sistema; criação/alteração de pagamentos sujeita a permissões e aprovações [NC].",
            probability=2, impact=3, score=r02_score, level=compute_level(r02_score),
            known_controls="M365 suporta MFA [F]; não confirmado ativo para a equipa financeira [H].",
            residual_risk="Depende de permissões e segregação; MFA não elimina phishing de sessão/cookies.",
            priority=2, status="EM_TRATAMENTO",
        ),
    ])

    # ---------- Controls ----------
    db.add_all([
        models.Control(
            id="C01", risk_id="R01", type="REGRA",
            description="Confirmação telefónica para número já registado (nunca o do pedido) + 2ª aprovação escrita antes de atualizar o ERP.",
            procedure_steps=[
                "Contabilidade recebe o pedido e registra data/canal.",
                "Telefona para o número já registado na ficha do fornecedor (não o do pedido).",
                "Registra resultado (pessoa, data/hora, confirmação/recusa).",
                "Responsável financeiro aprova/rejeita por escrito.",
                "Só depois atualiza o IBAN no ERP e liberta o pagamento seguinte.",
            ],
            exception_handling="Se não confirmar por telefone, alteração suspensa e pagamento em espera; decisão do responsável financeiro.",
            executes_role="CONTABILIDADE", approves_role="DIRECAO_FINANCEIRA",
            requires_second_approval=True, status="DEFINIDO",
        ),
        models.Control(
            id="C02", risk_id="R02", type="PROPOSTA",
            description="Ativação de MFA nas contas financeiras (M365).",
            procedure_steps=[],
            exception_handling="",
            executes_role="TI", approves_role="DIRECAO_FINANCEIRA",
            requires_second_approval=False, status="PENDENTE_VALIDACAO",
        ),
        models.Control(
            id="M01", risk_id="R01", type="MEDIDA_TECNICA",
            description="Cifra de ficheiro/formulário fictício de confirmação de alteração de IBAN; segredo em gestor dedicado.",
            procedure_steps=[],
            exception_handling="",
            executes_role="TI", approves_role="DIRECAO_FINANCEIRA",
            requires_second_approval=False, status="PROPOSTO",
        ),
    ])

    # ---------- Evidences ----------
    db.add_all([
        models.Evidence(
            id="E01", control_id="C01",
            description="Registo da confirmação telefónica (data, hora, contacto, resultado) + aprovação escrita.",
            status="A_PRODUZIR", limitation="",
        ),
        models.Evidence(
            id="E02", control_id="M01",
            description="Capturas do ensaio de cifra e recuperação, sem segredos.",
            status="NAO_EXECUTADO",
            limitation="Não executado — depende da demonstração de 17/11.",
        ),
        models.Evidence(
            id="E03", control_id="C02",
            description="Configuração que comprova MFA ativa nas contas financeiras.",
            status="A_PRODUZIR", limitation="Proposta pendente; evidência por produzir.",
        ),
    ])

    # ---------- Tracking O01 ----------
    db.add(models.TrackingRecord(
        id="O01", status="ABERTO",
        next_actions=[
            "Confirmar com responsável financeiro se existe processo de validação de IBAN.",
            "Confirmar com TI se a MFA está ativa nas contas financeiras.",
            "Executar/registar o ensaio de cifra e anexar E02.",
            "Produzir E01 e E03.",
        ],
        responsible="Jocimar Pedro, com Direção Financeira e TI.",
        closure_condition="E01 associado a cada alteração de IBAN; E02 legível e datado; E03 a comprovar MFA; revisão aprovada pelo formador.",
        limitation="Ensaio M01 não executado até à data de entrega.",
        evidence_ids=["E01", "E02", "E03"],
    ))

    db.commit()
