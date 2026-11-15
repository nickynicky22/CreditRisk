"""LOT 2C — la base refuse deux versions identiques, même en concurrence."""
import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from threading import Barrier

from fastapi import HTTPException

from app.auth.security import hash_password
from app.models import RuleVersion, User
from app.services.rule_versioning import create_version


def _create_risk_user(factory, email: str):
    with factory() as db:
        user = User(
            email=email,
            password_hash=hash_password("TestPassword123!"),
            full_name="Risques Concurrence",
            role="risques",
            date_effet=date.today(),
            auteur="test-unique",
            version="1.0",
            is_modifiable=False,
            is_active=True,
            mfa_enabled=False,
        )
        db.add(user)
        db.commit()
        db.refresh(user)
        return user.id


def test_contrainte_unique_presente_dans_le_schema():
    names = {constraint.name for constraint in RuleVersion.__table__.constraints}
    assert "uq_rule_versions_code_version" in names


def test_deux_creations_concurrentes_une_seule_version_persistee(test_session_factory):
    rule_code = f"CONCURRENT_{uuid.uuid4().hex[:8].upper()}"
    email = f"concours.{uuid.uuid4().hex[:8]}@test.local"
    user_id = _create_risk_user(test_session_factory, email)
    barrier = Barrier(2)

    def worker(_: int) -> str:
        db = test_session_factory()
        try:
            user = db.query(User).filter(User.id == user_id).one()
            # Les deux appels contrôlent l'absence de version au même moment.
            barrier.wait(timeout=15)
            try:
                create_version(
                    db,
                    rule_code=rule_code,
                    version="1.0",
                    threshold_value="42",
                    effective_date=date.today(),
                    user=user,
                    label="Règle de test concurrence",
                )
                return "created"
            except HTTPException as exc:
                db.rollback()
                return f"http_{exc.status_code}"
        finally:
            db.close()

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(worker, range(2)))

    assert sorted(results) == ["created", "http_409"]

    with test_session_factory() as check:
        rows = check.query(RuleVersion).filter(RuleVersion.rule_code == rule_code).all()
        assert len(rows) == 1
        assert rows[0].version == "1.0"
        # L'utilisateur de test reste : le journal d'audit le référence (FK).
        check.query(RuleVersion).filter(RuleVersion.rule_code == rule_code).delete()
        check.commit()
