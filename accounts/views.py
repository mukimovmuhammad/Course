import logging

from django.conf import settings
from django.contrib.auth.forms import PasswordResetForm
from django.contrib.auth.tokens import PasswordResetTokenGenerator, default_token_generator
from django.core.mail import send_mail
from django.db import transaction
from django.urls import reverse
from django.utils.http import urlsafe_base64_decode
from drf_spectacular.utils import extend_schema
from rest_framework import generics
from rest_framework.exceptions import APIException, ValidationError
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework_simplejwt.views import TokenObtainPairView, TokenBlacklistView

from .models import UserProfile
from .serializers import (
    ChangePasswordSerializer, NewPasswordSerializer, PasswordResetSerializer,
    ProfileSerializer, RegisterSerializer,
)

logger = logging.getLogger(__name__)


class EmailConfirmationToken(PasswordResetTokenGenerator):
    key_salt = 'accounts.EmailConfirmationToken'

    def _make_hash_value(self, user, timestamp):
        return super()._make_hash_value(user, timestamp) + str(user.email_confirmed)


email_confirmation_token = EmailConfirmationToken()


class EmailUnavailable(APIException):
    status_code = 503
    default_detail = 'Не удалось отправить письмо. Попробуйте позже.'


class RegisterView(generics.CreateAPIView):
    serializer_class = RegisterSerializer
    permission_classes = [AllowAny]
    authentication_classes = []
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = 'account_email'

    @transaction.atomic
    def perform_create(self, serializer):
        if not settings.EMAIL_DELIVERY_ENABLED:
            raise EmailUnavailable()
        user = serializer.save()
        path = reverse('confirm-email', args=[user.pk, email_confirmation_token.make_token(user)])
        link = self.request.build_absolute_uri(path)
        try:
            sent = send_mail('Подтверждение email', f'Отправьте POST-запрос по адресу:\n{link}', None, [user.email])
        except OSError as error:
            logger.exception('Registration email could not be sent')
            raise EmailUnavailable() from error
        if not sent:
            raise EmailUnavailable()


class ConfirmEmailView(generics.GenericAPIView):
    permission_classes = [AllowAny]
    authentication_classes = []
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = 'account_login'

    @extend_schema(request=None, responses={204: None})
    def post(self, request, pk, token):
        pending = UserProfile.objects.filter(pk=pk, is_active=False, email_confirmed=False)
        user = pending.first()
        confirmed = email_confirmation_token.check_token(user, token) and pending.update(
            is_active=True, email_confirmed=True,
        )
        if not confirmed:
            raise ValidationError({'detail': 'Ссылка недействительна.'})
        return Response(status=204)

class LoginView(TokenObtainPairView):
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = 'account_login'

class LogoutView(TokenBlacklistView):
    pass


class ProfileView(generics.RetrieveUpdateDestroyAPIView):
    queryset = UserProfile.objects.all()
    serializer_class = ProfileSerializer
    permission_classes = [IsAuthenticated]

    def get_object(self):
        return self.request.user


class PasswordResetView(generics.GenericAPIView):
    serializer_class = PasswordResetSerializer
    permission_classes = [AllowAny]
    authentication_classes = []
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = 'account_email'

    @extend_schema(responses={204: None})
    def post(self, request):
        if not settings.EMAIL_DELIVERY_ENABLED:
            raise EmailUnavailable()
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        form = PasswordResetForm(serializer.validated_data)
        if form.is_valid():
            form.save(request=request, use_https=request.is_secure(),
                      subject_template_name='accounts/password_reset_subject.txt',
                      email_template_name='accounts/password_reset_email.txt')
        return Response(status=204)


class PasswordResetConfirmView(generics.GenericAPIView):
    serializer_class = NewPasswordSerializer
    permission_classes = [AllowAny]
    authentication_classes = []
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = 'account_login'

    @extend_schema(operation_id='profile_password_reset_confirm', responses={204: None})
    def post(self, request, uidb64, token):
        try:
            pk = int(urlsafe_base64_decode(uidb64))
        except ValueError:
            pk = None
        users = UserProfile.objects.filter(pk=pk, is_active=True)
        user = users.first()
        if not default_token_generator.check_token(user, token):
            raise ValidationError({'detail': 'Ссылка недействительна.'})
        serializer = self.get_serializer(data=request.data, context={'user': user})
        serializer.is_valid(raise_exception=True)
        users = users.filter(password=user.password)
        user.set_password(serializer.validated_data['new_password'])
        if not users.update(password=user.password):
            raise ValidationError({'detail': 'Ссылка недействительна.'})
        return Response(status=204)


class ChangePasswordView(generics.GenericAPIView):
    serializer_class = ChangePasswordSerializer
    permission_classes = [IsAuthenticated]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = 'account_login'

    @extend_schema(responses={204: None})
    def post(self, request):
        user = request.user
        serializer = self.get_serializer(data=request.data, context={'user': user})
        serializer.is_valid(raise_exception=True)
        user.set_password(serializer.validated_data['new_password'])
        user.save(update_fields=['password'])
        return Response(status=204)
