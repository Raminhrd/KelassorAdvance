from django.shortcuts import render, get_object_or_404
from product.serializers import *
from product.models import *
from rest_framework.response import Response
from rest_framework.generics import ListAPIView, ListCreateAPIView, RetrieveUpdateDestroyAPIView, ListAPIView, RetrieveAPIView
from rest_framework.views import APIView
from rest_framework import permissions
from user.models import BasketItem
from rest_framework import filters
from django_filters.rest_framework import DjangoFilterBackend, FilterSet, NumberFilter, BooleanFilter



# ----------------- CATEGORY LIST & CREATE -----------------
class CategoryListCreateAPIView(ListCreateAPIView):
    """
    Public: List categories
    Admin: Create new category
    Supports: search, filter, ordering
    """
    queryset = Category.objects.all()
    serializer_class = CategorySerializer

    # Enable filtering features
    filter_backends = [
        DjangoFilterBackend,
        filters.SearchFilter,
        filters.OrderingFilter
    ]

    search_fields = ['title']          # Search by title
    filterset_fields = ['is_active']    # Filter by active/inactive
    ordering_fields = ['rating', 'title']  # Allowed ordering fields
    ordering = ['title']                # Default ordering

    def get_permissions(self):
        # Only admins can POST (create)
        if self.request.method == 'POST':
            return [permissions.IsAdminUser()]
        return [permissions.AllowAny()]


# ----------------- CATEGORY RETRIEVE / UPDATE / DELETE -----------------
class CategoryRetrieveUpdateDestroyAPIView(RetrieveUpdateDestroyAPIView):
    """
    Admin-only:
    Retrieve / Update / Delete category by slug
    """
    queryset = Category.objects.all()
    serializer_class = CategorySerializer
    permission_classes = [permissions.IsAdminUser]
    lookup_field = 'slug'


# ----------------- COURSE FILTERS -----------------
class CourseFilter(FilterSet):
    """
    Advanced filtering for Course List API:
    - min_price / max_price
    - is_online
    - is_recorded
    - category / teachers / is_active
    """
    min_price = NumberFilter(field_name="price", lookup_expr="gte")
    max_price = NumberFilter(field_name="price", lookup_expr="lte")
    is_online = BooleanFilter(method="filter_is_online")
    is_recorded = BooleanFilter(field_name="is_recorded")

    class Meta:
        model = Course
        fields = ["category", "teachers", "is_active"]

    def filter_is_online(self, queryset, name, value):
        """
        Custom filter:
        is_online = True  → recorded = False
        is_online = False → recorded = True
        """
        if value:
            return queryset.filter(is_recorded=False)
        return queryset.filter(is_recorded=True)


# ----------------- COURSE LIST API -----------------
class CourseListAPIView(ListAPIView):
    """
    Public:
    List all active courses with:
    - filtering
    - searching
    - ordering
    """
    queryset = Course.objects.filter(is_active=True).select_related("category")
    serializer_class = CourseListSerializer
    permission_classes = [permissions.AllowAny]

    filter_backends = [
        DjangoFilterBackend,
        filters.SearchFilter,
        filters.OrderingFilter
    ]

    filterset_class = CourseFilter
    search_fields = ["title", "description"]   # Search by title/description
    ordering_fields = ["price", "created_at", "rating", "title"]
    ordering = ["-created_at"]  # Default ordering: newest first


# ----------------- COURSE DETAIL -----------------
class CourseRetrieveAPIView(RetrieveAPIView):
    """
    Public:
    Retrieve single course by slug with related teachers, sections, videos & attachments
    """
    queryset = Course.objects.filter(is_active=True).prefetch_related(
        'teachers',
        'sections__videos',
        'attachments',
        'category'
    )
    serializer_class = CourseDetailSerializer
    permission_classes = [permissions.AllowAny]
    lookup_field = 'slug'


# ----------------- COURSE REVIEW (CREATE / UPDATE) -----------------
class CourseReviewAPIView(APIView):
    """
    Create or update a review for a course.
    Only users who purchased the course can submit a review.
    """
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, slug):
        course = get_object_or_404(Course, slug=slug)
        rating_value = request.data.get('rating')
        comment_value = request.data.get('comment')

        # Check purchase (user must own the course)
        has_purchased = BasketItem.objects.filter(
            basket__owner=request.user,
            basket__is_paid=True,
            product=course
        ).exists()

        if not has_purchased:
            return Response({"error": "Only course members can submit a review"})

        # Create or update review
        review_obj, created = CourseReview.objects.update_or_create(
            user=request.user,
            course=course,
            defaults={'rating': rating_value, 'comment': comment_value}
        )

        serializer = CourseReviewSerializer(review_obj)

        return Response({
            "message": (
                "Thank you for your feedback!"
                if created else
                "Your review has been updated"
            ),
            "data": serializer.data
        })


# ----------------- COURSE ADMIN CRUD -----------------
class CourseAdminAPIView(RetrieveUpdateDestroyAPIView):
    """
    Admin-only:
    Retrieve / Update / Delete a course by slug
    """
    queryset = Course.objects.all()
    serializer_class = CourseDetailSerializer
    permission_classes = [permissions.IsAdminUser]
    lookup_field = 'slug'
