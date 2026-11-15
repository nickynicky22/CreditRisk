"""
Réinitialise le mot de passe d'un compte existant, directement en base.
Usage : venv/bin/python3 scripts/reset_password.py
"""
import sys, getpass, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.database import SessionLocal
from app.models import User
from app.auth.security import hash_password


def main():
    print("=== Réinitialisation de mot de passe — CreditRisk AI ===")
    db = SessionLocal()
    try:
        users = db.query(User).order_by(User.email).all()
        if not users:
            print("Aucun compte trouvé. Utilise plutôt scripts/create_admin.py.")
            sys.exit(1)
        print("\nComptes existants :")
        for u in users:
            print(f"  - {u.email}  (rôle: {u.role}, actif: {u.is_active})")
        email = input("\nEmail du compte à réinitialiser : ").strip()
        user = db.query(User).filter(User.email == email).first()
        if not user:
            print(f"Erreur : aucun compte avec l'email '{email}'.")
            sys.exit(1)
        password = getpass.getpass("Nouveau mot de passe (min 8 caractères) : ")
        password_confirm = getpass.getpass("Confirme le mot de passe : ")
        if password != password_confirm:
            print("Erreur : les mots de passe ne correspondent pas. Rien n'a été changé.")
            sys.exit(1)
        if len(password) < 8:
            print("Erreur : mot de passe trop court. Rien n'a été changé.")
            sys.exit(1)
        user.password_hash = hash_password(password)
        db.commit()
        print(f"\nMot de passe mis à jour avec succès pour {email}.")
    finally:
        db.close()


if __name__ == "__main__":
    main()
