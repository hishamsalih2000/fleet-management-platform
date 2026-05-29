"""
Create the first admin user.
Usage: docker compose exec backend python -m app.scripts.create_admin
"""
import sys
from getpass import getpass

from app.database import SessionLocal
from app.models.user import User
from app.security import hash_password


def main():
    print("=== Create first admin user ===")
    username = input("Username: ").strip()
    email = input("Email: ").strip()
    password = getpass("Password (min 8 chars): ")
    confirm = getpass("Confirm password: ")

    if password != confirm:
        print("Passwords do not match.")
        sys.exit(1)
    if len(password) < 8:
        print("Password must be at least 8 characters.")
        sys.exit(1)

    db = SessionLocal()
    try:
        existing = db.query(User).filter(
            (User.username == username) | (User.email == email)
        ).first()
        if existing:
            print("A user with that username or email already exists.")
            sys.exit(1)

        user = User(
            username=username,
            email=email,
            password_hash=hash_password(password),
            role="admin",
            is_active=True,
        )
        db.add(user)
        db.commit()
        db.refresh(user)
        print(f"Created admin user '{user.username}' (id={user.id})")
    finally:
        db.close()


if __name__ == "__main__":
    main()