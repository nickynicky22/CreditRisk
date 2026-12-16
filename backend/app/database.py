from fastapi import Request
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

from app.config import settings

# LOT 5 — un délai de connexion court évite qu'une sonde de disponibilité
# reste bloquée sur un serveur de base injoignable.
engine = create_engine(
    settings.database_url,
    pool_pre_ping=True,
    pool_recycle=1800,
    connect_args={"connect_timeout": 3},
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def get_db(request: Request):
    """Session de base liée à la requête.

    Mode démonstration : si le middleware a validé une session de démo, la
    session SQLAlchemy pointe sur le schéma isolé du visiteur. Les routes
    d'authentification réelle (login, register, MFA, SSO) forcent au contraire
    ``force_real_db`` pour ne jamais lire le schéma de démo.
    """
    demo = getattr(request.state, "demo_session", None)
    if demo is not None and not getattr(request.state, "force_real_db", False):
        from app.demo.service import open_demo_db

        db = open_demo_db(demo.schema_name)
    else:
        db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
