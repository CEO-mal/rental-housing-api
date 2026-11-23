"""Registration, login and logout logic."""

from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.tokens import RefreshToken

from apps.users.errors import (
    EmailAlreadyExistsError,
    InactiveUserError,
    InvalidCredentialsError,
    InvalidTokenError,
)
from apps.users.models import User
from apps.users.repositories import UserRepository


class AuthService:
    def __init__(self, repository: UserRepository | None = None):
        self.repository = repository or UserRepository()

    def register(self, *, email: str, password: str, name: str, role: str) -> User:
        if self.repository.exists_by_email(email):
            raise EmailAlreadyExistsError()
        return self.repository.create(email=email, password=password, name=name, role=role)

    def login(self, *, email: str, password: str) -> dict:
        user = self.repository.get_by_email(email)
        if user is None or not user.check_password(password):
            raise InvalidCredentialsError()
        if not user.is_active:
            raise InactiveUserError()
        return self.issue_tokens(user)

    @staticmethod
    def logout(*, refresh_token: str) -> None:
        try:
            RefreshToken(refresh_token).blacklist()
        except TokenError as exc:
            raise InvalidTokenError() from exc

    @staticmethod
    def issue_tokens(user: User) -> dict:
        refresh = RefreshToken.for_user(user)
        refresh['role'] = user.role
        return {'access': str(refresh.access_token), 'refresh': str(refresh)}
