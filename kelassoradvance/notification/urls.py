from django.urls import path
from .views import NotificationListAPIView, NotificationReadAPIView

urlpatterns = [
    path('', NotificationListAPIView.as_view()),
    path('<int:pk>/read/', NotificationReadAPIView.as_view()),
]