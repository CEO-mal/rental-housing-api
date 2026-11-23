"""Database queries for users. No business logic here."""

from apps.users.models import User


class UserRepository:
    @staticmethod
    def exists_by_email(email: str) -> bool:
        return User.objects.filter(email=email).exists()

    @staticmethod
    def get_by_email(email: str) -> User | None:
        return User.objects.filter(email=email).first()

    @staticmethod
    def create(*, email: str, password: str, name: str, role: str) -> User:
        return User.objects.create_user(email=email, password=password, name=name, role=role)
