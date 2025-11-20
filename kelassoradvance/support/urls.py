from django.urls import path
from .views import (TicketListCreateAPIView,TicketMessageListCreateAPIView,TicketMessageEditAPIView,TicketCloseAPIView,PurchasedCoursesAPIView, TicketFeedbackCreateAPIView)

urlpatterns = [
    path('tickets/', TicketListCreateAPIView.as_view()),
    path('tickets/<int:pk>/messages/', TicketMessageListCreateAPIView.as_view()),
    path('messages/<int:pk>/edit/', TicketMessageEditAPIView.as_view()),
    path('tickets/<int:pk>/close/', TicketCloseAPIView.as_view()),
    path('tickets/purchased-courses/', PurchasedCoursesAPIView.as_view()),
    path('tickets/feedback/', TicketFeedbackCreateAPIView.as_view()),
]
