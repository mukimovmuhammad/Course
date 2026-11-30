from urllib.parse import urlsplit

from django.core import mail
from django.core.cache import cache
from django.test import override_settings
from rest_framework.test import APITestCase


@override_settings(
    MAILERS={'default': {'BACKEND': 'django.core.mail.backends.locmem.EmailBackend'}},
    EMAIL_DELIVERY_ENABLED=True,
    SECURE_SSL_REDIRECT=False,
)
class AccountTests(APITestCase):
    def test_confirmation_password_reset_and_change(self):
        cache.clear()
        username = 'student'
        email = 'student@example.com'
        initial_password = 'Frost-paper-723!'
        reset_password = 'Ivory-cloud-845!'
        changed_password = 'Cedar-forest-163!'
        registered = self.client.post('/profile/register/', {
            'username': username, 'email': email, 'password': initial_password, 'password2': initial_password,
        }, format='json')
        self.assertEqual(registered.status_code, 201, registered.data)
        self.assertNotIn('access', registered.data)

        def login(password):
            return self.client.post('/profile/login/', {'username': username, 'password': password}, format='json')

        activation = urlsplit(mail.outbox[0].body.splitlines()[1]).path
        self.assertEqual(login(initial_password).status_code, 401)
        self.assertEqual(self.client.get(activation).status_code, 405)
        self.assertEqual(self.client.post(activation).status_code, 204)
        self.assertEqual(self.client.post(activation).status_code, 400)
        first_login = login(initial_password)
        self.assertEqual(first_login.status_code, 200)

        self.assertEqual(self.client.post('/profile/password-reset/', {'email': email}, format='json').status_code, 204)
        reset = urlsplit(mail.outbox[1].body.splitlines()[1]).path
        self.assertEqual(self.client.post(reset, {'new_password': reset_password}, format='json').status_code, 204)
        self.assertEqual(self.client.post(reset, {'new_password': reset_password}, format='json').status_code, 400)
        self.client.credentials(HTTP_AUTHORIZATION='Bearer ' + first_login.data['access'])
        self.assertEqual(self.client.get('/profile/').status_code, 401)

        second_login = login(reset_password)
        self.assertEqual(second_login.status_code, 200)
        self.client.credentials(HTTP_AUTHORIZATION='Bearer ' + second_login.data['access'])
        self.assertEqual(self.client.get('/profile/').data['balance'], 100)
        change = self.client.post('/profile/change-password/', {
            'old_password': reset_password, 'new_password': changed_password,
        }, format='json')
        self.assertEqual(change.status_code, 204, change.data)
        self.assertEqual(login(reset_password).status_code, 401)
        self.assertEqual(login(changed_password).status_code, 200)
