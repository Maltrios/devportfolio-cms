from getpass import getpass

from database import SessionLocal
from models.admin import AdminUser
from services.security import hash_password


def create_admin():
    db = SessionLocal()

    try:
        print("=== Tworzenie administratora ===")

        username = input("Nazwa użytkownika: ").strip()
        email = input("Adres e-mail: ").strip().lower()

        if not username or not email:
            print("Nazwa użytkownika i e-mail są wymagane.")
            return

        existing_admin = db.query(AdminUser).filter(
            (AdminUser.username == username) |
            (AdminUser.email == email)
        ).first()

        if existing_admin:
            print("Administrator o podanych danych już istnieje.")
            return

        password = getpass("Hasło: ")
        password_confirm = getpass("Powtórz hasło: ")

        if len(password) < 12:
            print("Hasło musi mieć co najmniej 12 znaków.")
            return

        if password != password_confirm:
            print("Hasła nie są identyczne.")
            return

        admin = AdminUser(
            username=username,
            email=email,
            password_hash=hash_password(password)
        )

        db.add(admin)
        db.commit()

        print("Administrator został utworzony.")

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


if __name__ == "__main__":
    create_admin()
