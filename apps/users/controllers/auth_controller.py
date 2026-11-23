"""HTTP layer: accept request, validate with DTO, call the service, return response."""

from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.users.dto import LoginDTO, LogoutDTO, RegisterDTO, TokenPairDTO, UserDTO
from apps.users.services import AuthService


class RegisterController(APIView):
    permission_classes = [AllowAny]
    service = AuthService()

    @extend_schema(request=RegisterDTO, responses={201: UserDTO})
    def post(self, request):
        dto = RegisterDTO(data=request.data)
        dto.is_valid(raise_exception=True)
        user = self.service.register(**dto.validated_data)
        return Response(UserDTO(user).data, status=status.HTTP_201_CREATED)


class LoginController(APIView):
    permission_classes = [AllowAny]
    service = AuthService()

    @extend_schema(request=LoginDTO, responses={200: TokenPairDTO})
    def post(self, request):
        dto = LoginDTO(data=request.data)
        dto.is_valid(raise_exception=True)
        tokens = self.service.login(**dto.validated_data)
        return Response(tokens, status=status.HTTP_200_OK)


class LogoutController(APIView):
    permission_classes = [IsAuthenticated]
    service = AuthService()

    @extend_schema(request=LogoutDTO, responses={205: None})
    def post(self, request):
        dto = LogoutDTO(data=request.data)
        dto.is_valid(raise_exception=True)
        self.service.logout(refresh_token=dto.validated_data['refresh'])
        return Response(status=status.HTTP_205_RESET_CONTENT)


class MeController(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(responses={200: UserDTO})
    def get(self, request):
        return Response(UserDTO(request.user).data)
