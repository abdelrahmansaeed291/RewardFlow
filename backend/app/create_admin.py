import getpass

from sqlalchemy import select

from app.database import SessionLocal
from app.models import User, UserRole, Wallet
from app.security import hash_password


def main() -> None:
    email = input("Admin email: ").strip().lower()
    password = getpass.getpass("Admin password (12+ characters): ")
    if len(password) < 12:
        raise SystemExit("Password must contain at least 12 characters")
    with SessionLocal() as db:
        user = db.scalar(select(User).where(User.email == email))
        if user:
            user.role = UserRole.ADMIN
            user.password_hash = hash_password(password)
        else:
            user = User(email=email, password_hash=hash_password(password), role=UserRole.ADMIN)
            db.add(user)
            db.flush()
            db.add(Wallet(user_id=user.id, balance=0))
        db.commit()
    print(f"Admin {email} is ready.")


if __name__ == "__main__":
    main()
