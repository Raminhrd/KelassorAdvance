from django.urls import path
from user.views import *



urlpatterns = [
    # Signup
    path('otp/signup/send/', SignupSendOTP.as_view()),
    path('otp/signup/verify/', SignupVerifyOTP.as_view()),

    # Login
    path('otp/login/send/', LoginSendOTP.as_view()),
    path('otp/login/verify/', LoginVerifyOTP.as_view()),

    #Dashboard
    path('dashboard/', UserDashboardAPIView.as_view()),
    path('dashboard/courses/', UserCoursesAPIView.as_view()),
    path('dashboard/tickets/', UserTicketsAPIView.as_view()),
    path('dashboard/payments/', UserPaymentsAPIView.as_view()),
    path('dashboard/feedbacks/', UserFeedbacksAPIView.as_view()),
    path('dashboard/notifications/', UserNotificationsAPIView.as_view()),

    # Basket
    path('basket/add/', AddProductToBasketItem.as_view()),
    path('basket/list/', BasketItemList.as_view()),
    path('basket/delete/<int:pk>/', DeleteBasketItem.as_view()),
    path('basket/paid/', SetPaidStatus.as_view()),
]