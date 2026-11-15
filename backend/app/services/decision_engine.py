"""
Decision Engine (Partie 27.2) — orchestre les 9 étapes dans l'ordre, en
journalisant chacune dans decision_engine_steps. Chaque moteur (KYC, Fraude,
BIC, Affordability, Credit Risk, Policy) reste indépendant (Partie 36) ;
cet orchestrateur ne fait qu'appeler chacun et agréger le résultat final.
"""
from datetime import datetime, timezone, date
from decimal import Decimal
from types import SimpleNamespace
from uuid import UUID

from sqlalchemy.orm import Session

from app.models import (
    Customer, CustomerIdentification, CustomerHousehold, CustomerEmployment,
    CustomerIncome, CustomerExpenses, CustomerLiability, LoanApplication, LoanType,
    AffordabilityAssessment, AffordabilityStressScenario, PdPrediction, LgdPrediction,
    EadPrediction, ExpectedLoss, CreditScore, CreditRatingScale, Collateral,
    DecisionEngineStep, CreditDecision, DecisionReason, CreditPricing, Loan, KycCheck,
)
from app.services import affordability as affordability_svc
from app.services import risk_models
from app.services import fraud as fraud_svc
from app.services import bic as bic_svc
from app.services import policy as policy_svc
from app.services import pricing as pricing_svc
from app.services.rule_referential import load_rule_referential
from app.services.business_referential import load_referential
from app.services.eligibility import evaluate_individual_eligibility
from app.services.rule_registry import rule_version_ids_for_codes

STEP_NAMES = [
    (1, "kyc"), (2, "fraude"), (3, "bic"), (4, "revenus_charges"),
    (5, "capacite_remboursement"), (6, "credit_scoring"), (7, "garanties"),
    (8, "politique_credit"), (9, "decision"),
]

# LOT 2B — profils de revenu. Les codes correspondent aux clés du référentiel.
SALARIED_STATUSES = frozenset({"salarie_prive", "fonctionnaire", "retraite"})
INDEPENDENT_STATUSES = frozenset({"independant", "entrepreneur", "travailleur_informel"})


def affordability_profile(employment) -> str | None:
    """Traduit l'emploi déclaré en profil de capacité de remboursement.

    La convention employeur prime : c'est elle qui ouvre le seuil à 0,45.
    Un statut inconnu ne produit aucun profil : le dossier sera incomplet.
    """
    if employment is None:
        return None
    if bool(getattr(employment, "convention_employeur", False)):
        return "convention_employeur"
    status = str(getattr(employment, "employment_status", "") or "").strip().lower()
    if status in SALARIED_STATUSES:
        return "salarie"
    if status in INDEPENDENT_STATUSES:
        return "indépendant"
    return None


def _log_step(db: Session, application_id: UUID, customer_id: UUID, step_number: int,
              status: str, detail: dict | None = None):
    step_name = dict(STEP_NAMES)[step_number]
    now = datetime.now(timezone.utc)
    db.add(DecisionEngineStep(
        loan_application_id=application_id, customer_id=customer_id, step_number=step_number,
        step_name=step_name, status=status, detail=detail, started_at=now, completed_at=now,
    ))


def run_decision_engine(db: Session, application: LoanApplication, current_user_id: UUID) -> dict:
    customer = db.query(Customer).filter(Customer.id == application.customer_id).first()
    loan_type = db.query(LoanType).filter(LoanType.id == application.loan_type_id).first()
    # LOT 4 — l'instantané du référentiel est pris une seule fois pour ce dossier.
    # Tous les seuils affichés ou expliqués viennent de lui, jamais d'une
    # constante du prompt.
    referential = load_rule_referential(db)

    # --------------------------------------------------------------
    # Étape 1 — KYC
    # --------------------------------------------------------------
    docs = db.query(CustomerIdentification).filter(CustomerIdentification.customer_id == customer.id).all()
    verified_doc = next((d for d in docs if d.verified and not d.is_expired), None)
    kyc_complete = verified_doc is not None
    db.add(KycCheck(customer_id=customer.id, check_type="identite",
                     status="conforme" if kyc_complete else "non_conforme", checked_by=current_user_id,
                     checked_at=datetime.now(timezone.utc)))
    customer.compliance_status = "conforme" if kyc_complete else "en_attente"
    _log_step(db, application.id, customer.id, 1, "reussi" if kyc_complete else "echoue",
              {"kyc_complete": kyc_complete, "documents_count": len(docs)})

    # --------------------------------------------------------------
    # Étape 2 — Fraude
    # --------------------------------------------------------------
    fraud_result = fraud_svc.run_fraud_checks(db, customer, application.id)
    _log_step(db, application.id, customer.id, 2, "echoue" if fraud_result.has_critical_alert else "reussi",
              {"alerts": fraud_result.alerts_created, "fraud_score_impact": fraud_result.fraud_score_impact})

    # --------------------------------------------------------------
    # Étape 3 — BIC (simulé)
    # --------------------------------------------------------------
    bic_result = bic_svc.pull_bic_report(db, customer, current_user_id)
    _log_step(db, application.id, customer.id, 3, "reussi", {
        "bic_score": bic_result.bic_score, "is_simulated": True,
        "active_credits_count": bic_result.active_credits_count,
    })

    # --------------------------------------------------------------
    # Étape 4 — Revenus / Charges
    # --------------------------------------------------------------
    income = db.query(CustomerIncome).filter(CustomerIncome.customer_id == customer.id).first()
    expenses = db.query(CustomerExpenses).filter(CustomerExpenses.customer_id == customer.id).first()
    liabilities = db.query(CustomerLiability).filter(CustomerLiability.customer_id == customer.id).all()
    employment = db.query(CustomerEmployment).filter(CustomerEmployment.customer_id == customer.id).first()
    household = db.query(CustomerHousehold).filter(CustomerHousehold.customer_id == customer.id).first()

    # LOT 2B — un revenu absent ne lève plus : le dossier devient incomplet et
    # suit la revue humaine, au lieu d'être rejeté sans liste de manques.
    monthly_income = income.monthly_income_fcfa if income is not None else None
    fixed_charges = Decimal(0)
    if expenses:
        fixed_charges += sum([expenses.rent_fcfa, expenses.food_fcfa, expenses.transport_fcfa,
                               expenses.electricity_water_fcfa, expenses.telecom_internet_fcfa,
                               expenses.education_fcfa, expenses.health_fcfa, expenses.insurance_fcfa,
                               expenses.professional_charges_fcfa, expenses.other_regular_charges_fcfa])
    if household:
        fixed_charges += household.household_charges_fcfa + household.alimony_paid_fcfa

    existing_monthly_debt = sum((l.monthly_payment_fcfa for l in liabilities), Decimal(0))
    active_loans = db.query(Loan).filter(Loan.customer_id == customer.id, Loan.status == "actif").all()
    existing_monthly_debt += sum((l.installment_amount_fcfa for l in active_loans), Decimal(0))

    employment_stability_score = employment.employment_stability_score if employment and employment.employment_stability_score else Decimal(50)

    _log_step(db, application.id, customer.id, 4, "reussi" if income is not None else "echoue", {
        "monthly_income_fcfa": float(monthly_income) if monthly_income is not None else None,
        "fixed_charges_fcfa": float(fixed_charges),
        "existing_monthly_debt_fcfa": float(existing_monthly_debt),
        "income_missing": income is None,
    })

    # --------------------------------------------------------------
    # Étape 5 — Capacité de remboursement (Affordability Engine)
    # --------------------------------------------------------------
    # LOT 2B — seuils de capacité lus dans le référentiel versionné, jamais
    # dans une constante du moteur.
    business_referential = load_referential()
    profile = affordability_profile(employment)
    segment_rules = business_referential.segment(profile)
    dependents = household.dependents_count if household is not None else None

    variable_income = None
    fixed_income = None
    average_income_12m = None
    if income is not None:
        variable_income = income.variable_income_fcfa
        if variable_income is None:
            variable_income = (income.bonuses_commissions_fcfa or Decimal(0)) + (
                income.overtime_fcfa or Decimal(0)
            )
        fixed_income = income.fixed_income_fcfa
        average_income_12m = income.income_avg_12m_fcfa
    is_independent = profile == "indépendant"

    afford = affordability_svc.calculate_affordability(
        monthly_income_fcfa=monthly_income, fixed_charges_fcfa=fixed_charges,
        existing_monthly_debt_fcfa=existing_monthly_debt,
        requested_amount_fcfa=application.requested_amount_fcfa,
        proposed_rate_percent=application.proposed_rate_percent,
        duration_months=application.duration_months,
        # La mensualité retenue dans le DTI intègre l'assurance : c'est
        # l'échéance réelle du client, identique à celle de l'échéancier TEG.
        insurance_fcfa=application.insurance_fcfa,
        rules=segment_rules,
        dependents_count=dependents,
        variable_income_fcfa=variable_income,
        fixed_income_fcfa=fixed_income,
        is_independent=is_independent,
        average_income_12m_fcfa=average_income_12m,
    )
    afford_row = AffordabilityAssessment(
        loan_application_id=application.id, customer_id=customer.id,
        dti_ratio=afford.dti_ratio, pti_ratio=afford.pti_ratio, lti_ratio=afford.lti_ratio, foir_ratio=afford.foir_ratio,
        disposable_income_fcfa=afford.disposable_income_fcfa, repayment_capacity_fcfa=afford.repayment_capacity_fcfa,
        remaining_living_amount_fcfa=afford.remaining_living_amount_fcfa, new_installment_fcfa=afford.new_installment_fcfa,
        meets_affordability_condition=afford.meets_affordability_condition,
        total_debt_fcfa=existing_monthly_debt + afford.new_installment_fcfa, bank_debt_fcfa=existing_monthly_debt,
        active_credits_count=len(active_loans) + len(liabilities),
        creditor_institutions_count=bic_result.active_credits_count or 1,
        max_repayment_capacity_fcfa=afford.max_repayment_capacity_fcfa,
        max_acceptable_installment_fcfa=afford.max_acceptable_installment_fcfa,
        max_financeable_amount_fcfa=afford.max_financeable_amount_fcfa,
        max_financeable_duration_months=afford.max_financeable_duration_months,
        total_monthly_payments_fcfa=afford.total_monthly_payments_fcfa,
        safety_margin_fcfa=afford.safety_margin_fcfa,
        segment=afford.segment,
        retained_income_fcfa=afford.revenu_retenu_fcfa,
        minimum_living_fcfa=afford.reste_a_vivre_minimum_fcfa,
        dependents_count=afford.dependents_count,
        data_complete=afford.data_complete,
        missing_data=list(afford.missing_data),
        employment_stability_score=employment_stability_score,
    )
    db.add(afford_row)
    db.flush()

    stress_results = affordability_svc.run_stress_scenarios(
        afford.revenu_retenu_fcfa, fixed_charges, existing_monthly_debt,
        application.requested_amount_fcfa, application.proposed_rate_percent, application.duration_months,
        insurance_fcfa=application.insurance_fcfa,
        rules=segment_rules,
        dependents_count=dependents,
    )
    for s in stress_results:
        db.add(AffordabilityStressScenario(affordability_assessment_id=afford_row.id, **s))

    _log_step(db, application.id, customer.id, 5, "reussi" if afford.meets_affordability_condition else "echoue", {
        "dti_ratio": float(afford.dti_ratio),
        "meets_condition": afford.meets_affordability_condition,
        "segment": afford.segment,
        "data_complete": afford.data_complete,
        "missing_data": list(afford.missing_data),
        "reste_a_vivre_minimum_fcfa": (
            float(afford.reste_a_vivre_minimum_fcfa)
            if afford.reste_a_vivre_minimum_fcfa is not None else None
        ),
    })

    # --------------------------------------------------------------
    # Étape 6 — Credit Scoring (PD / LGD / EAD / Expected Loss / Score)
    # --------------------------------------------------------------
    from app.models import CustomerTemporalFeatures
    incidents_12m = 0  # nouveau client dans ce MVP -> pas d'historique d'incidents encore agrégé

    pd_result = risk_models.estimate_pd(
        dti_ratio=afford.dti_ratio, employment_stability_score=employment_stability_score,
        income_regularity_score=income.income_regularity_score if income is not None else None,
        incidents_12m=incidents_12m,
        bic_score=bic_result.bic_score, kyc_verified=kyc_complete,
        dti_threshold=segment_rules.dti_max if segment_rules is not None else None,
    )
    collateral_rows = db.query(Collateral).filter(Collateral.loan_application_id == application.id).all()
    available_collateral = sum((c.appraised_value_fcfa or c.declared_value_fcfa or Decimal(0)) for c in collateral_rows)
    lgd_result = risk_models.estimate_lgd(application.requested_amount_fcfa, available_collateral)
    ead_result = risk_models.estimate_ead(application.requested_amount_fcfa)
    expected_loss_fcfa = risk_models.compute_expected_loss(pd_result.pd_estimate, lgd_result.lgd_estimate, ead_result.ead_estimate_fcfa)
    risk_index = risk_models.compute_risk_index(
        pd_result.pd_estimate,
        score_min=referential.score_min,
        score_max=referential.score_max,
    )
    risk_level = risk_models.risk_level_from_pd(pd_result.pd_estimate)

    pd_row = PdPrediction(loan_application_id=application.id, customer_id=customer.id,
                           pd_estimate=pd_result.pd_estimate, rating_grade=pd_result.rating_grade)
    db.add(pd_row)
    lgd_row = LgdPrediction(loan_application_id=application.id, customer_id=customer.id,
                             exposed_amount_fcfa=application.requested_amount_fcfa,
                             available_collateral_fcfa=available_collateral, lgd_estimate=lgd_result.lgd_estimate)
    db.add(lgd_row)
    ead_row = EadPrediction(loan_application_id=application.id, customer_id=customer.id,
                             principal_fcfa=application.requested_amount_fcfa, ead_estimate_fcfa=ead_result.ead_estimate_fcfa)
    db.add(ead_row)
    db.flush()

    db.add(ExpectedLoss(loan_application_id=application.id, pd_prediction_id=pd_row.id,
                         lgd_prediction_id=lgd_row.id, ead_prediction_id=ead_row.id,
                         expected_loss_fcfa=expected_loss_fcfa))

    rating = db.query(CreditRatingScale).filter(CreditRatingScale.grade == pd_result.rating_grade).first()
    # LOT 2B — le seuil affiché est celui du segment, plus de repli constant.
    dti_threshold = segment_rules.dti_max if segment_rules is not None else None
    all_factors = pd_result.factors + lgd_result.factors
    # La PD interne n'est pas une fréquence de défaut observée : elle n'est ni citée
    # ici ni exposée à l'interface (cf. documentation/audit_2026/05_cadrage_IA.md).
    explanation = (
        f"Indice de risque {risk_index}/{referential.score_max} issu de règles "
        f"déterministes (rule_based_v1), sans probabilité de défaut calibrée. "
        f"Décision suggérée fondée sur le référentiel {referential.code}."
    )
    credit_score_row = CreditScore(
        loan_application_id=application.id, customer_id=customer.id,
        score_final=risk_index, rating_grade_id=rating.id if rating else None,
        pd_associated=pd_result.pd_estimate,
        repayment_capacity_label=(
            "Bonne" if dti_threshold is not None and afford.dti_ratio <= dti_threshold else "Faible"
        ),
        debt_level_label=(
            "Maîtrisé" if dti_threshold is not None and afford.dti_ratio <= dti_threshold else "Élevé"
        ),
        credit_history_label="Favorable" if bic_result.defaulted_credits_count == 0 else "Défavorable",
        income_stability_label="Stable" if employment_stability_score >= 60 else "Instable",
        bic_label=f"{bic_result.bic_score}/999",
        fraud_score_label="RAS" if fraud_result.fraud_score_impact == 0 else f"{fraud_result.fraud_score_impact} points d'alerte",
        collateral_coverage_percent=(available_collateral / application.requested_amount_fcfa * 100) if application.requested_amount_fcfa > 0 else Decimal(0),
        overall_risk_label=risk_level,
        explanation=explanation, ai_model_used="rule_based_v1",
    )
    db.add(credit_score_row)

    _log_step(db, application.id, customer.id, 6, "reussi", {
        "pd_estimate": float(pd_result.pd_estimate), "lgd_estimate": float(lgd_result.lgd_estimate),
        "ead_estimate_fcfa": float(ead_result.ead_estimate_fcfa), "expected_loss_fcfa": float(expected_loss_fcfa),
        "risk_index": risk_index, "score_final": risk_index, "risk_level": risk_level,
    })

    # --------------------------------------------------------------
    # Étape 7 — Garanties
    # --------------------------------------------------------------
    if collateral_rows:
        for c in collateral_rows:
            value = c.appraised_value_fcfa or c.declared_value_fcfa or Decimal(0)
            if value > 0:
                c.ltv_ratio = (application.requested_amount_fcfa / value).quantize(Decimal("0.0001"))
                c.coverage_ratio = (value / application.requested_amount_fcfa).quantize(Decimal("0.0001")) if application.requested_amount_fcfa > 0 else None
        _log_step(db, application.id, customer.id, 7, "reussi", {"collateral_count": len(collateral_rows)})
    else:
        _log_step(db, application.id, customer.id, 7, "ignore", {"raison": "Aucune garantie requise/fournie pour ce type de dossier"})

    # --------------------------------------------------------------
    # Étape 8 — Politique de crédit
    # --------------------------------------------------------------
    age_years = (date.today() - customer.date_of_birth).days / 365.25 if customer.date_of_birth else 30
    pricing_result = pricing_svc.compute_pricing(
        db, application.proposed_rate_percent, application.fees_fcfa, application.insurance_fcfa,
        application.requested_amount_fcfa, application.duration_months, risk_level,
        commission_fcfa=application.commission_fcfa, other_fees_fcfa=application.other_fees_fcfa,
    )
    application.usury_rate_checked = True
    application.proposed_taeg_percent = pricing_result.final_taeg_percent
    application.usury_rate_compliant = pricing_result.is_usury_compliant

    # P0-6 — Le plafond d'usure porte sur le TAEG (frais et assurance inclus). Un
    # dossier dont le TAEG dépasse le plafond n'est pas instruisible : on refuse à
    # l'entrée plutôt que de laisser un dossier non conforme entrer dans le circuit.
    if not pricing_result.is_usury_compliant:
        raise ValueError(
            f"TAEG de {pricing_result.final_taeg_percent} % supérieur au plafond d'usure de "
            f"{pricing_result.usury_threshold_percent} % applicable aux banques de l'UMOA : "
            f"le dossier ne peut pas être instruit (frais {pricing_result.fees_fcfa} FCFA et "
            f"assurance {pricing_result.insurance_fcfa} FCFA pris en compte dans le calcul)."
        )

    db.add(CreditPricing(
        loan_application_id=application.id, customer_id=customer.id,
        risk_based_rate_percent=application.proposed_rate_percent,
        final_taeg_percent=pricing_result.final_taeg_percent,
        usury_threshold_percent=pricing_result.usury_threshold_percent,
        is_usury_compliant=pricing_result.is_usury_compliant,
        pricing_tier=pricing_result.pricing_tier,
    ))

    # LOT 2B — critères d'éligibilité lus dans le référentiel versionné. Ils
    # sont évalués avant la politique de crédit et bloquent la recommandation.
    eligibility = evaluate_individual_eligibility(db, customer, application)
    eligibility_failures = [
        SimpleNamespace(
            rule_code=check.code, is_blocking=True, passed=False, threshold=None,
        )
        for check in eligibility.blocking_failures
    ]

    incidents_unresolved = 0
    rule_results = policy_svc.evaluate_policy(
        db, age_years=age_years, dti_ratio=afford.dti_ratio, pd_estimate=pd_result.pd_estimate,
        incidents_unresolved=incidents_unresolved, usury_compliant=pricing_result.is_usury_compliant,
    )
    blocking_failures = [r for r in rule_results if r.is_blocking and not r.passed]
    blocking_failures.extend(eligibility_failures)
    all_factors.extend(
        f"Éligibilité — {check.label} : {check.detail}"
        for check in eligibility.blocking_failures
    )
    _log_step(db, application.id, customer.id, 8, "echoue" if blocking_failures else "reussi", {
        "rules_evaluated": [{"rule_code": r.rule_code, "passed": r.passed} for r in rule_results],
        "blocking_failures": [r.rule_code for r in blocking_failures],
    })

    # --------------------------------------------------------------
    # Étape 9 — Recommandation du moteur (JAMAIS une décision finale)
    # Le moteur calcule et explique, mais ne change AUCUN statut : la transition
    # (en_analyse -> en_revue) est faite par le routeur via le service de
    # transition, seule voie autorisée et seule voie journalisée (LOT 2.E).
    # --------------------------------------------------------------
    if fraud_result.has_critical_alert:
        recommended_decision = "fraud_hold"
    elif not kyc_complete:
        recommended_decision = "kyc_incomplete"
    elif blocking_failures:
        recommended_decision = "declined" if any(r.rule_code in ("TAEG_USURY",) for r in blocking_failures) else "manual_review"
    elif not afford.data_complete:
        # LOT 2B — une donnée manquante interdit toute approbation, même si les
        # ratios calculés sur les données présentes paraissent favorables.
        recommended_decision = "manual_review"
    elif risk_level in ("Faible", "Modere") and afford.meets_affordability_condition:
        recommended_decision = "approved"
    elif risk_level == "Eleve":
        recommended_decision = "manual_review"
    else:
        recommended_decision = "declined"

    # LOT 2B — une éligibilité bloquante ne peut jamais produire une approbation.
    if eligibility.blocking_failures and recommended_decision not in ("fraud_hold", "kyc_incomplete"):
        recommended_decision = "declined" if any(
            check.refusal_code in ("R03", "R07", "R09", "R10", "R14")
            for check in eligibility.blocking_failures
        ) else "manual_review"
    if not eligibility.complete and recommended_decision == "approved":
        recommended_decision = "manual_review"

    applied_codes = sorted(
        {r.rule_code for r in rule_results}
        | {check.code for check in eligibility.checks}
    )
    applied_versions = rule_version_ids_for_codes(db, applied_codes)

    decision_row = CreditDecision(
        loan_application_id=application.id, customer_id=customer.id,
        decision_status=recommended_decision, is_automatic=True,
        justification=f"Recommandation automatique du moteur (rule_based_v1), à valider par un humain : {recommended_decision}. "
                       f"Indice de risque {risk_index}/{referential.score_max}, DTI {float(afford.dti_ratio)*100:.1f}%.",
        requires_human_review=True,  # toujours vrai désormais : aucune décision n'est jamais définitive sans validation humaine
        applied_rule_codes=applied_codes,
        applied_rule_versions=applied_versions,
        rules_snapshot={
            "referential": referential.as_dict(),
            "risk_index": risk_index,
            "eligibility": eligibility.as_dict(),
            "applied_rule_versions": applied_versions,
            "rules": {
                r.rule_code: {
                    "passed": r.passed,
                    "threshold": r.threshold,
                    "blocking": r.is_blocking,
                }
                for r in rule_results
            },
        },
    )
    db.add(decision_row)
    db.flush()

    for i, factor in enumerate(all_factors[:5], start=1):
        db.add(DecisionReason(credit_decision_id=decision_row.id, reason_rank=i, factor_label=factor,
                               factor_direction="negatif" if any(k in factor.lower() for k in ["au-delà", "faible", "irrégul", "incident", "non entière"]) else "positif"))

    _log_step(db, application.id, customer.id, 9, "reussi", {"recommended_decision": recommended_decision, "requires_human_validation": True})

    return {
        "decision_status": recommended_decision,
        "risk_index": risk_index,
        # Conservé pour les clients historiques ; l'interface utilise risk_index.
        "score_final": risk_index,
        "risk_level": risk_level,
        "referential": referential.as_dict(),
        "pd_estimate": float(pd_result.pd_estimate),
        "lgd_estimate": float(lgd_result.lgd_estimate),
        "expected_loss_fcfa": float(expected_loss_fcfa),
        "affordability": afford,
        "explanation": explanation,
        "factors": all_factors,
        "credit_decision_id": decision_row.id,
    }
