from django.db import transaction
from django.db.models import Exists, F, Q
from drf_spectacular.utils import extend_schema
from rest_framework.exceptions import ValidationError
from rest_framework.generics import ListAPIView, RetrieveAPIView, DestroyAPIView, CreateAPIView, GenericAPIView, UpdateAPIView
from rest_framework.permissions import AllowAny, BasePermission, IsAdminUser, IsAuthenticated
from rest_framework.response import Response

from accounts.models import UserProfile
from .models import Courses
from .serializers import CourceSerializer, ModerateCourceSerializer, PurchaseCourceSerializer


class IsCourseOwnerOrAdmin(BasePermission):
    def has_object_permission(self, request, view, obj):
        return request.user.is_staff or obj.author_id == request.user.pk


class ListCource(ListAPIView):
    queryset = Courses.objects.filter(is_active=True).order_by('id')
    serializer_class = CourceSerializer
    permission_classes = [AllowAny]

class DetailCource(RetrieveAPIView):
    queryset = Courses.objects.all()
    serializer_class = CourceSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        queryset = super().get_queryset()
        user = self.request.user
        if user.is_staff:
            return queryset
        return queryset.filter(Q(is_active=True) | Q(author_id=user.pk))

class CreateCource(CreateAPIView):
    serializer_class = CourceSerializer
    permission_classes = [IsAuthenticated]

    def perform_create(self, serializer):
        serializer.save(author=self.request.user)

class UpdateCource(UpdateAPIView):
    queryset = Courses.objects.all()
    serializer_class = CourceSerializer
    permission_classes = [IsAuthenticated, IsCourseOwnerOrAdmin]

    def perform_update(self, serializer):
        if self.request.user.is_staff:
            serializer.save()
        else:
            serializer.save(is_active=False, is_rejected=False)

class DeleteCource(DestroyAPIView):
    queryset = Courses.objects.all()
    serializer_class = CourceSerializer
    permission_classes = [IsAuthenticated, IsCourseOwnerOrAdmin]


class PendingCourceList(ListAPIView):
    queryset = Courses.objects.filter(is_active=False, is_rejected=False).order_by('id')
    serializer_class = CourceSerializer
    permission_classes = [IsAdminUser]


class ModerateCource(UpdateAPIView):
    queryset = Courses.objects.all()
    serializer_class = ModerateCourceSerializer
    permission_classes = [IsAdminUser]
    http_method_names = ['put', 'options']


class PurchaseCource(GenericAPIView):
    queryset = Courses.objects.filter(is_active=True)
    serializer_class = PurchaseCourceSerializer
    permission_classes = [IsAuthenticated]

    @extend_schema(request=None, responses=PurchaseCourceSerializer)
    def post(self, request, *args, **kwargs):
        course = self.get_object()
        user = request.user
        approved_at_price = self.get_queryset().filter(pk=course.pk, ptice=course.ptice)

        with transaction.atomic():
            # Guard the debit against concurrent purchases and price changes.
            charged = UserProfile.objects.filter(
                Exists(approved_at_price), pk=user.pk, balance__gte=course.ptice,
            ).exclude(purchased_courses=course).update(balance=F('balance') - course.ptice)

            if not charged:
                if user.purchased_courses.filter(pk=course.pk).exists():
                    raise ValidationError('You already purchased this course.')
                if not approved_at_price.exists():
                    raise ValidationError('The course price or availability changed.')
                raise ValidationError('Insufficient balance.')

            user.purchased_courses.add(course)
            user.refresh_from_db(fields=['balance'])

        return Response(self.get_serializer(user).data)
