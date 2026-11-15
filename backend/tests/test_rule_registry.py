"""Source unique : le JSON aligne decision_rules et crée les versions de référence."""
from decimal import Decimal

from app.models import DecisionRule, RuleVersion
from app.services.business_referential import load_referential
from app.services.rule_registry import sync_decision_rules


def test_sync_alignes_seuils_et_cree_les_versions(db_session):
    referential = load_referential()
    summary = sync_decision_rules(db_session)
    db_session.expire_all()

    numeric_rules = [r for r in referential.rules if isinstance(r.threshold, Decimal)]
    assert numeric_rules
    for rule in numeric_rules:
        row = (
            db_session.query(DecisionRule)
            .filter(DecisionRule.rule_code == rule.code)
            .one()
        )
        assert Decimal(row.threshold_value) == rule.threshold
        assert row.comparison_operator == ("=" if rule.operator == "==" else rule.operator)
        assert row.is_blocking == rule.blocking
        assert row.is_active == rule.active
        assert row.version == referential.code
        assert row.rule_version_id is not None

        version = db_session.get(RuleVersion, row.rule_version_id)
        assert version is not None
        assert version.version == referential.code
        assert version.status == "approuvee"
        assert version.rule_code == rule.code

    assert summary["skipped_text_rules"] >= 1


def test_sync_corrige_une_derive_sans_toucher_aux_versions(db_session):
    referential = load_referential()
    sync_decision_rules(db_session)
    row = db_session.query(DecisionRule).filter(DecisionRule.rule_code == "AGE_MIN").one()
    baseline_id = row.rule_version_id
    row.threshold_value = Decimal("99")
    db_session.commit()

    sync_decision_rules(db_session)
    db_session.expire_all()
    row = db_session.query(DecisionRule).filter(DecisionRule.rule_code == "AGE_MIN").one()
    expected = referential.rule("AGE_MIN").threshold
    assert Decimal(row.threshold_value) == expected
    assert row.rule_version_id == baseline_id
