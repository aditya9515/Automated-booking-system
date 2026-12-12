from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import User


def create_user(
    session: Session, *, email: str, password_hash: str, role: str
) -> User:
    user = User(email=email, password_hash=password_hash, role=role)
    session.add(user)
    session.flush()
    return user


def get_user_by_email(session: Session, *, email: str) -> User | None:
    return session.scalar(select(User).where(User.email == email))


def get_user_by_id(session: Session, *, user_id: int) -> User | None:
    return session.get(User, user_id)
