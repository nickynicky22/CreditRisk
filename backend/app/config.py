from pydantic import AliasChoices, Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    database_url: str = "postgresql+psycopg2://creditrisk_app:devpassword_change_me@localhost:5432/creditrisk_ai"

    jwt_secret_key: str = "CHANGE_ME_IN_PRODUCTION"
    jwt_algorithm: str = "HS256"
    # LOT 1 — expiration absolue de la session (le cookie porte le jeton).
    jwt_access_token_expire_minutes: int = 30

    # LOT 1 — session portée par un cookie HttpOnly : plus aucun jeton dans le
    # stockage du navigateur. `Secure` est forcé en production (voir app.main).
    session_cookie_name: str = "creditrisk_session"
    session_cookie_secure: bool = False

    # IA hors décision. Désactivée par défaut : le socle de décision est un moteur
    # de règles déterministe. Trois modes : disabled | local | gemini.
    # `ai_mode` vide conserve l'ancien commutateur `ai_enabled` (compatibilité).
    ai_mode: str = ""
    ai_enabled: bool = False
    # Un mode cloud n'est autorisé que sur des données explicitement synthétiques.
    # La valeur par défaut est volontairement « real » : il faut déclarer
    # `synthetic` pour activer Gemini.
    ai_data_classification: str = "real"
    ai_timeout_seconds: float = 8.0
    ai_rate_limit_per_minute: int = 6
    ai_rate_limit_per_day: int = 100
    ai_local_base_url: str = "http://127.0.0.1:11434/v1"
    ai_local_model: str = "qwen2.5:7b"
    ai_local_api_key: str = ""
    ai_provider: str = "gemini"
    # "free" | "paid" — conservé pour le garde-fou de production.
    ai_provider_tier: str = "free"
    gemini_api_key: str = ""
    gemini_model: str = "gemini-flash-latest"
    # Ancien transport Respan : conservé uniquement pour ne pas casser une
    # configuration existante. Les nouveaux déploiements utilisent AI_MODE.
    respan_api_key: str = ""
    respan_base_url: str = "https://api.respan.ai/api"
    respan_model: str = "gpt-5.5"

    cors_origins: str = "http://localhost:5173"
    # "development" | "recette" | "production". ENVIRONMENT est accepté comme
    # synonyme (vocabulaire d'exploitation) ; APP_ENV reste le nom historique.
    app_env: str = Field(
        default="development",
        validation_alias=AliasChoices("APP_ENV", "ENVIRONMENT"),
    )
    # Documentation OpenAPI (/docs, /redoc, /openapi.json) : à n'activer QUE hors production.
    api_docs_enabled: bool = False

    # LOT 1 — verrouillage de connexion face au force brute.
    # Seuil : N échecs dans une fenêtre de W minutes verrouillent le compte L minutes.
    login_max_failed_attempts: int = 5
    login_attempt_window_minutes: int = 15
    login_lockout_minutes: int = 15

    # LOT 1.A/B — périmètres et séparation des tâches (règle provisoire à
    # valider par la banque) : rôles qui prononcent la décision finale, exigence
    # d'appartenance à la même agence, application de la séparation saisie/décision.
    decision_roles: str = "supervisor,credit_committee"
    decision_require_same_agency: bool = True
    separation_of_duties_enabled: bool = True

    # LOT 1.C — rôles habilités à mettre à jour le suivi de remboursement.
    repayment_update_roles: str = "back_office,supervisor"

    # LOT 2E — personnes liées : seuls ces rôles consultent une fiche marquée
    # « personne liée ». Hypothèse de conception à valider par la banque.
    related_party_access_roles: str = "compliance_officer,auditor,controle_interne,credit_committee"
    # LOT 2E — export complet pour une demande d'accès (droits de la personne).
    dsar_export_roles: str = "compliance_officer,auditor"

    # -------------------------------------------------------------------------
    # LOT 5B — authentification d'entreprise
    # -------------------------------------------------------------------------
    # Connexion locale (email/mot de passe) : désactivable pour imposer le SSO.
    local_login_enabled: bool = True
    # Longueur minimale d'un mot de passe (LOT 5B : 12 caractères).
    password_min_length: int = 12

    # Double authentification (TOTP) obligatoire pour ces rôles.
    mfa_required_roles: str = "admin,supervisor,pme_director,credit_committee,compliance_officer"
    mfa_issuer_name: str = "CreditRisk AI"
    # Jeton intermédiaire de défi MFA (courte durée).
    mfa_challenge_minutes: int = 5

    # Session : expiration après N minutes d'inactivité (LOT 5B : 15).
    session_inactivity_minutes: int = 15
    # Durée de vie maximale absolue d'une session (borne haute).
    session_absolute_minutes: int = 480

    # SSO — fournisseur d'identité standard (OIDC). Une implémentation de
    # démonstration est fournie (endpoints /auth/sso/demo/*) lorsque
    # sso_demo_enabled est actif ; un fournisseur réel se configure via les
    # variables OIDC ci-dessous.
    sso_enabled: bool = False
    sso_protocol: str = "oidc"  # oidc | saml (démonstration OIDC fournie)
    sso_demo_enabled: bool = True
    oidc_issuer: str = ""
    oidc_client_id: str = ""
    oidc_client_secret: str = ""
    oidc_redirect_uri: str = "http://localhost:8000/auth/sso/callback"
    oidc_scopes: str = "openid profile email groups"
    oidc_group_claim: str = "groups"
    # Correspondance groupe d'annuaire -> rôle applicatif, au format
    # "groupe_admin:admin,groupe_superviseurs:supervisor,..."
    sso_group_role_mapping: str = (
        "dir_admin:admin,dir_superviseurs:supervisor,dir_pme:pme_director,"
        "dir_comite:credit_committee,dir_bo:back_office,dir_conformite:compliance_officer,"
        "dir_audit:auditor,dir_analystes:analyst"
    )
    sso_default_role: str = "analyst"

    # Journal d'audit (LOT 5B) : rétention et export vers supervision (SIEM).
    audit_retention_years: int = 5
    # Export SIEM : "none" | "json" | "syslog"
    audit_export_mode: str = "json"
    audit_export_json_path: str = "logs/audit_export.jsonl"
    audit_syslog_host: str = "127.0.0.1"
    audit_syslog_port: int = 514

    # Lot 5C — reporting / exports
    synthetic_data_mode: bool = True
    production_mode: bool = False

    # -------------------------------------------------------------------------
    # Étape 3.3.8 — envoi des notifications client par email (SMTP)
    # -------------------------------------------------------------------------
    # Désactivé par défaut : sans configuration, seule la trace d'audit est
    # écrite et aucun appel réseau n'est fait. Compatible avec tout fournisseur
    # qui expose un accès SMTP (Brevo, Mailjet, Amazon SES, serveur interne).
    notifications_enabled: bool = False
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_username: str = ""
    smtp_password: str = ""
    smtp_from: str = ""
    smtp_starttls: bool = True
    smtp_ssl: bool = False
    notification_timeout_seconds: float = 10.0

    # -------------------------------------------------------------------------
    # Mode démonstration sans authentification
    # -------------------------------------------------------------------------
    # Désactivable par DEMO_MODE_ENABLED=false (aucune route /demo/session).
    # Chaque visiteur reçoit un schéma PostgreSQL isolé creditrisk_demo_<hex>,
    # supprimé à la sortie ou à l'expiration. Aucun accès aux données réelles.
    demo_mode_enabled: bool = True
    demo_session_cookie_name: str = "creditrisk_demo_session"
    demo_session_inactivity_minutes: int = 30
    demo_session_absolute_minutes: int = 120
    demo_max_active_sessions: int = 20
    demo_max_sessions_per_ip: int = 3
    demo_rate_limit_per_minute: int = 10
    demo_schema_prefix: str = "creditrisk_demo_"
    demo_registry_schema: str = "creditrisk_demo"

    # Seuils par défaut de la politique de crédit (Partie 27), en repli si
    # aucune ligne active n'est trouvée dans decision_rules. Le seuil de DTI
    # n'est plus ici : il vient du référentiel de segment, source unique.
    default_pd_max: float = 0.20
    default_age_min: int = 18
    default_age_max: int = 70

    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", populate_by_name=True, extra="ignore"
    )


def csv_list(raw: str) -> frozenset[str]:
    return frozenset(part.strip().lower() for part in (raw or "").split(",") if part.strip())

settings = Settings()
