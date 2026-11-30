from django.urls import path
from .views import (
    ChangePasswordView, ConfirmEmailView, LoginView, LogoutView, PasswordResetView,
    PasswordResetConfirmView, ProfileView, RegisterView,
)

urlpatterns = [
    path('', ProfileView.as_view(), name='profile'),
    path('register/',RegisterView.as_view(),name='register'),
    path('login/',LoginView.as_view(), name='login'),
    path('logout/',LogoutView.as_view(), name='logout'),
    path('confirm-email/<int:pk>/<str:token>/', ConfirmEmailView.as_view(), name='confirm-email'),
    path('password-reset/', PasswordResetView.as_view(), name='password_reset'),
    path('password-reset/<str:uidb64>/<str:token>/', PasswordResetConfirmView.as_view(), name='password_reset_confirm'),
    path('change-password/', ChangePasswordView.as_view(), name='change-password'),
]
