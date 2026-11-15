"""
LOT 1.D/E/F — Verrouillage de connexion, exposition HTTP et configuration.

Chaque test correspond à une faille de l'énoncé :
  D. 25 échecs de connexion verrouillent le compte ; la réponse est identique que
     le compte existe ou non ; chaque échec et chaque verrouillage sont journalisés ;
     seuil, fenêtre et durée sont configurables ;
  E. la documentation est fermée en production et CORS est lu depuis
     l'environnement ;
  F. .env.example est complet, sans valeur réelle, et le démarrage refuse les
     secrets faibles ou repris d'un exemple.
"""
import logging
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from conftest import PASSWORD

BACKEND_DIR = Path(__file__).resolve().parents[1]
ENV_EXAMPLE = BACKEND_DIR / ".env.example"

STRONG_JWT = "Hk8Qw2Lm9Rt4Vx7Zb3Nc6Pa1Sd5Fg0JrT"
STRONG_DB_URL = "postgresql+psycopg2://creditrisk_app:Q7mVb2Lx9Rt4Kd8Z@localhost:5432/creditrisk_ai"


def _make_account(test_session_factory, role="analyst", agency="AG-L"):
    from app.auth.security import hash_password
    from app.models import User

    email = f"lot1-{uuid.uuid4().hex[:10]}@test.local"
    with test_session_factory() as db:
        db.add(User(
            email=email,
            password_hash=hash_password(PASSWORD),
            full_name="Compte LOT 1",
            role=role,
            agency=agency,
        ))
        db.commit()
    return email


def _login(client, email, password=PASSWORD):
    return client.post("/auth/login", data={"username": email, "password": password})


# ---------------------------------------------------------------------------
# D — Verrouillage de connexion
# ---------------------------------------------------------------------------
class TestVerrouillageConnexion:
    def test_25_echecs_verrouillent_le_compte(self, client, test_session_factory):
        email = _make_account(test_session_factory)
        statuses = []
        for _ in range(25):
            statuses.append(_login(client, email, "MauvaisMotDePasse").status_code)

        assert statuses[:5] == [401] * 5, statuses[:5]
        assert set(statuses[5:]) == {429}, statuses[5:]
        locked = _login(client, email)
        assert locked.status_code == 429
        assert "Retry-After" in locked.headers

    def test_reponse_identique_compte_existant_ou_non(self, client, test_session_factory):
        known = _make_account(test_session_factory)
        unknown = f"absent-{uuid.uuid4().hex[:10]}@test.local"
        for _ in range(5):
            _login(client, known, "MauvaisMotDePasse")
            _login(client, unknown, "MauvaisMotDePasse")

        known_response = _login(client, known, "MauvaisMotDePasse")
        unknown_response = _login(client, unknown, "MauvaisMotDePasse")
        assert known_response.status_code == unknown_response.status_code == 429
        assert known_response.json()["detail"] == unknown_response.json()["detail"]

    def test_echecs_et_verrouillage_sont_journalises(self, client, test_session_factory, caplog):
        email = _make_account(test_session_factory)
        caplog.clear()
        with caplog.at_level(logging.WARNING, logger="creditrisk.auth"):
            for _ in range(5):
                _login(client, email, "MauvaisMotDePasse")
        assert "LOGIN_FAILURE" in caplog.text
        assert "LOGIN_LOCKOUT" in caplog.text

    def test_le_seuil_est_configurable(self, client, test_session_factory, monkeypatch):
        from app.config import settings

        monkeypatch.setattr(settings, "login_max_failed_attempts", 3)
        email = _make_account(test_session_factory)
        for _ in range(3):
            assert _login(client, email, "MauvaisMotDePasse").status_code == 401
        assert _login(client, email).status_code == 429

    def test_les_echecs_hors_fenetre_ne_comptent_pas(self, client, test_session_factory):
        from app.models import LoginAttempt

        email = _make_account(test_session_factory)
        old = datetime.now(timezone.utc) - timedelta(minutes=30)
        with test_session_factory() as db:
            for _ in range(5):
                db.add(LoginAttempt(email=email, ip_address="127.0.0.1", success=False, attempted_at=old))
            db.commit()

        assert _login(client, email).status_code == 200, "Des échecs hors fenêtre ont verrouillé le compte"

    def test_une_connexion_reussie_reinitialise_le_compteur(self, client, test_session_factory):
        email = _make_account(test_session_factory)
        for _ in range(4):
            assert _login(client, email, "MauvaisMotDePasse").status_code == 401
        assert _login(client, email).status_code == 200
        assert _login(client, email, "MauvaisMotDePasse").status_code == 401
        assert _login(client, email).status_code == 200


# ---------------------------------------------------------------------------
# E — Documentation et CORS
# ---------------------------------------------------------------------------
class TestExpositionHttp:
    @staticmethod
    def _settings(**overrides):
        from app.config import Settings

        base = dict(
            app_env="production",
            jwt_secret_key=STRONG_JWT,
            database_url=STRONG_DB_URL,
            ai_enabled=False,
            api_docs_enabled=False,
        )
        base.update(overrides)
        return Settings(**base)

    def test_documentation_fermee_en_production(self):
        from app.main import api_documentation_urls

        urls = api_documentation_urls(self._settings())
        assert urls == {"docs_url": None, "redoc_url": None, "openapi_url": None}

    def test_documentation_ouverte_hors_production_si_activee(self):
        from app.main import api_documentation_urls

        urls = api_documentation_urls(
            self._settings(app_env="development", api_docs_enabled=True)
        )
        assert urls["docs_url"] == "/docs"
        assert urls["openapi_url"] == "/openapi.json"

    def test_documentation_activee_en_production_refusee(self):
        from app.main import validate_security_configuration

        with pytest.raises(RuntimeError) as exc:
            validate_security_configuration(self._settings(api_docs_enabled=True))
        assert "API_DOCS" in str(exc.value)

    def test_environment_est_un_synonyme_de_app_env(self):
        from app.config import Settings

        assert Settings(environment="production", **_extra()).app_env == "production"

    def test_cors_est_lu_depuis_la_variable(self):
        from app.config import Settings
        from app.main import parse_cors_origins

        config = Settings(cors_origins=" https://a.example , https://b.example ,")
        assert parse_cors_origins(config) == ["https://a.example", "https://b.example"]


def _extra():
    return dict(jwt_secret_key=STRONG_JWT, database_url=STRONG_DB_URL, ai_enabled=False)


# ---------------------------------------------------------------------------
# F — .env.example et garde-fous de démarrage
# ---------------------------------------------------------------------------
def _env_example_entries() -> dict[str, str]:
    entries: dict[str, str] = {}
    for raw in ENV_EXAMPLE.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        key, _, value = line.partition("=")
        entries[key.strip()] = value.strip()
    return entries


class TestConfigurationDemarrage:
    def test_env_example_couvre_toutes_les_variables(self):
        from app.config import Settings

        entries = _env_example_entries()
        missing = {name.upper() for name in Settings.model_fields} - set(entries)
        assert not missing, f"Variables absentes de .env.example : {sorted(missing)}"

    def test_env_example_ne_contient_aucune_valeur_reelle(self):
        from app.main import weak_secret_reason

        entries = _env_example_entries()
        assert weak_secret_reason(entries["JWT_SECRET_KEY"]), "Le secret d'exemple doit être refusé"
        assert "REMPLACER" in entries["DATABASE_URL"]
        assert entries["GEMINI_API_KEY"] == ""
        assert "devpassword_change_me" not in ENV_EXAMPLE.read_text(encoding="utf-8")

    def test_secret_identique_a_l_exemple_refuse_en_production(self):
        from app.config import Settings
        from app.main import validate_security_configuration

        entries = _env_example_entries()
        config = Settings(
            app_env="production",
            jwt_secret_key=entries["JWT_SECRET_KEY"],
            database_url=entries["DATABASE_URL"],
            ai_enabled=False,
            api_docs_enabled=False,
        )
        with pytest.raises(RuntimeError) as exc:
            validate_security_configuration(config)
        assert "JWT_SECRET_KEY" in str(exc.value) or "DATABASE_URL" in str(exc.value)

    def test_secret_trop_peu_varié_refuse_en_production(self):
        from app.config import Settings
        from app.main import validate_security_configuration

        config = Settings(
            app_env="production",
            jwt_secret_key="x" * 48,
            database_url=STRONG_DB_URL,
            ai_enabled=False,
            api_docs_enabled=False,
        )
        with pytest.raises(RuntimeError) as exc:
            validate_security_configuration(config)
        assert "distincts" in str(exc.value)

    def test_mot_de_passe_de_base_faible_refuse_en_production(self):
        from app.config import Settings
        from app.main import validate_security_configuration

        config = Settings(
            app_env="production",
            jwt_secret_key=STRONG_JWT,
            database_url="postgresql+psycopg2://u:p@localhost:5432/x",
            ai_enabled=False,
            api_docs_enabled=False,
        )
        with pytest.raises(RuntimeError) as exc:
            validate_security_configuration(config)
        assert "DATABASE_URL" in str(exc.value)

    def test_configuration_production_valide_acceptee(self):
        from app.config import Settings
        from app.main import validate_security_configuration

        validate_security_configuration(Settings(
            app_env="production",
            jwt_secret_key=STRONG_JWT,
            database_url=STRONG_DB_URL,
            ai_enabled=False,
            api_docs_enabled=False,
            jwt_access_token_expire_minutes=30,
        ))
