from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from apps.users.models import User

STRONG_PASSWORD = 'S3cure-Pass-2026'


class RegisterTests(APITestCase):
    url = reverse('auth-register')

    def test_register_creates_user(self):
        response = self.client.post(self.url, {
            'name': 'Anna', 'email': 'Anna@Example.com',
            'password': STRONG_PASSWORD, 'role': 'landlord',
        })
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['email'], 'anna@example.com')
        self.assertEqual(response.data['role'], 'landlord')
        self.assertNotIn('password', response.data)

    def test_default_role_is_tenant(self):
        response = self.client.post(self.url, {
            'name': 'Ben', 'email': 'ben@example.com', 'password': STRONG_PASSWORD,
        })
        self.assertEqual(response.data['role'], 'tenant')

    def test_duplicate_email_returns_409(self):
        User.objects.create_user(email='a@example.com', password=STRONG_PASSWORD, name='A')
        response = self.client.post(self.url, {
            'name': 'A2', 'email': 'A@example.com', 'password': STRONG_PASSWORD,
        })
        self.assertEqual(response.status_code, status.HTTP_409_CONFLICT)
        self.assertEqual(response.data['error']['code'], 'email_exists')

    def test_weak_password_returns_400(self):
        response = self.client.post(self.url, {
            'name': 'C', 'email': 'c@example.com', 'password': '123',
        })
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)


class LoginLogoutTests(APITestCase):
    def setUp(self):
        User.objects.create_user(email='user@example.com', password=STRONG_PASSWORD, name='U')

    def login(self, password=STRONG_PASSWORD):
        return self.client.post(reverse('auth-login'), {
            'email': 'USER@example.com', 'password': password,
        })

    def test_login_returns_tokens(self):
        response = self.login()
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('access', response.data)
        self.assertIn('refresh', response.data)

    def test_wrong_password_returns_401(self):
        response = self.login(password='wrong-password')
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_me_requires_auth(self):
        response = self.client.get(reverse('auth-me'))
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_me_with_token(self):
        access = self.login().data['access']
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {access}')
        response = self.client.get(reverse('auth-me'))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['email'], 'user@example.com')

    def test_logout_blacklists_refresh_token(self):
        tokens = self.login().data
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {tokens["access"]}')
        response = self.client.post(reverse('auth-logout'), {'refresh': tokens['refresh']})
        self.assertEqual(response.status_code, status.HTTP_205_RESET_CONTENT)

        refresh_again = self.client.post(reverse('auth-refresh'), {'refresh': tokens['refresh']})
        self.assertEqual(refresh_again.status_code, status.HTTP_401_UNAUTHORIZED)
