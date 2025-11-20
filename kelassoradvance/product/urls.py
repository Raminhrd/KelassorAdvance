from django.urls import path
from product.views import *



urlpatterns = [
    # Category
    path('categories/', CategoryListCreateAPIView.as_view()),
    path('categories/<slug:slug>/', CategoryRetrieveUpdateDestroyAPIView.as_view()),

    # Course (public)
    path('courses/', CourseListAPIView.as_view()),
    path('courses/<slug:slug>/', CourseRetrieveAPIView.as_view()),
    path('courses/<slug:slug>/review/', CourseReviewAPIView.as_view()),

    # Course (admin)
    path('admin/courses/<slug:slug>/', CourseAdminAPIView.as_view()),
]