from django.db import transaction
from django.db.models import F, Q
from drf_spectacular.utils import extend_schema, extend_schema_view
from rest_framework.exceptions import ValidationError
from rest_framework.filters import OrderingFilter, SearchFilter
from rest_framework.generics import ListAPIView, RetrieveAPIView, DestroyAPIView, CreateAPIView, GenericAPIView, UpdateAPIView
from rest_framework.pagination import PageNumberPagination
from rest_framework.permissions import AllowAny, BasePermission, IsAdminUser, IsAuthenticated
from rest_framework.response import Response

from accounts.models import UserProfile
from .models import Courses
from .serializers import CourseFilterSerializer, CourceSerializer, ModerateCourceSerializer, PurchaseCourceSerializer


class IsCourseOwnerOrAdmin(BasePermission):
    def has_object_permission(self, request, view, obj):
        return request.user.is_staff or obj.author_id == request.user.pk


class CoursePagination(PageNumberPagination):
    page_size = 10


class CourseOrdering(OrderingFilter):
    def get_ordering(self, request, queryset, view):
        ordering = super().get_ordering(request, queryset, view) or []
        if 'id' in ordering or '-id' in ordering:
            return ordering
        return [*ordering, 'id']


@extend_schema_view(get=extend_schema(parameters=[CourseFilterSerializer]))
class ListCource(ListAPIView):
    queryset = Courses.objects.filter(is_active=True).annotate(price=F('ptice'))
    serializer_class = CourceSerializer
    permission_classes = [AllowAny]
    authentication_classes = []
    pagination_class = CoursePagination
    filter_backends = [SearchFilter, CourseOrdering]
    search_fields = ['name', 'category']
    ordering_fields = ['name', 'price', 'created_at', 'id']
    ordering = ['id']

    def filter_queryset(self, queryset):
        filters = CourseFilterSerializer(data=self.request.query_params)
        filters.is_valid(raise_exception=True)
        lookups = {'category': 'category__iexact', 'price_min': 'ptice__gte', 'price_max': 'ptice__lte'}
        return super().filter_queryset(queryset.filter(**{
            lookups[field]: value for field, value in filters.validated_data.items()
        }))


class VisibleCoursesMixin:
    def get_queryset(self):
        queryset = super().get_queryset()
        user = self.request.user
        if user.is_staff:
            return queryset
        return queryset.filter(Q(is_active=True) | Q(author_id=user.pk))


class DetailCource(VisibleCoursesMixin, RetrieveAPIView):
    queryset = Courses.objects.all()
    serializer_class = CourceSerializer
    permission_classes = [IsAuthenticated]


class CreateCource(CreateAPIView):
    serializer_class = CourceSerializer
    permission_classes = [IsAuthenticated]

    def perform_create(self, serializer):
        serializer.save(author=self.request.user)

class UpdateCource(VisibleCoursesMixin, UpdateAPIView):
    queryset = Courses.objects.all()
    serializer_class = CourceSerializer
    permission_classes = [IsAuthenticated, IsCourseOwnerOrAdmin]

    def perform_update(self, serializer):
        if self.request.user.is_staff:
            serializer.save()
        else:
            serializer.save(is_active=False, is_rejected=False)

class DeleteCource(VisibleCoursesMixin, DestroyAPIView):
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

        with transaction.atomic():
            charged = UserProfile.objects.filter(pk=user.pk, balance__gte=course.ptice).update(
                balance=F('balance') - course.ptice,
            )
            if user.purchased_courses.filter(pk=course.pk).exists():
                raise ValidationError('Этот курс уже куплен.')
            if not charged:
                raise ValidationError('Недостаточно средств!')
            if not self.get_queryset().select_for_update().filter(pk=course.pk, ptice=course.ptice).exists():
                raise ValidationError('Доступность или цена курса изменились.')
            user.purchased_courses.add(course)
            user.refresh_from_db(fields=['balance'])

        return Response(self.get_serializer(user).data)
