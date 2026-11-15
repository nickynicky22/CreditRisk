"""
Crée le tout premier compte administrateur, directement en base.
Usage : venv/bin/python3 scripts/create_admin.py
"""
import sys, getpass, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.database import SessionLocal
from app.models import User
from app.auth.security import hash_password


def main():
    print("=== Création du premier compte administrateur CreditRisk AI ===")
    email = input("Email admin : ").strip()
    full_name = input("Nom complet : ").strip()
    password = getpass.getpass("Mot de passe (min 8 caractères) : ")
    if len(password) < 8:
        print("Erreur : le mot de passe doit faire au moins 8 caractères.")
        sys.exit(1)
    db = SessionLocal()
    try:
        if db.query(User).filter(User.email == email).first():
            print(f"Erreur : un utilisateur avec l'email {email} existe déjà.")
            sys.exit(1)
        db.add(User(email=email, password_hash=hash_password(password), full_name=full_name, role="admin"))
        db.commit()
        print(f"Compte admin créé avec succès : {email}")
    finally:
        db.close()


if __name__ == "__main__":
    main()
