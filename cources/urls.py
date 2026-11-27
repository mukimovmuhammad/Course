from django.urls import path

from .views import (
    CreateCource, DeleteCource, DetailCource, ListCource, ModerateCource,
    PendingCourceList, PurchaseCource, UpdateCource,
)

urlpatterns = [
    path('', ListCource.as_view(), name='course-list'),
    path('create/', CreateCource.as_view(), name='course-create'),
    path('pending/', PendingCourceList.as_view(), name='course-pending'),
    path('<int:pk>/', DetailCource.as_view(), name='course-detail'),
    path('<int:pk>/update/', UpdateCource.as_view(), name='course-update'),
    path('<int:pk>/delete/', DeleteCource.as_view(), name='course-delete'),
    path('<int:pk>/moderate/', ModerateCource.as_view(), name='course-moderate'),
    path('<int:pk>/purchase/', PurchaseCource.as_view(), name='course-purchase'),
]
