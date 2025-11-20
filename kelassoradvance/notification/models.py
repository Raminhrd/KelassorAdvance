from django.db import models
from django.utils import timezone
from user.models import User
from django.core.mail import send_mail
from django.conf import settings



class Notification(models.Model):
    NOTIFICATION_TYPES = [
        ('purchase', 'Purchase'),
        ('offer', 'Offer'),
        ('support', 'Support'),
        ('reminder', 'Reminder'),
        ('system', 'System'),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="notifications")
    title = models.CharField(max_length=200)
    message = models.TextField()
    notification_type = models.CharField(max_length=50, choices=NOTIFICATION_TYPES, default='system')
    link = models.URLField(blank=True, null=True)
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.title} ({'Read' if self.is_read else 'Unread'})"

    @classmethod
    def send(cls, user, title, message, notif_type='system', link=None):
        notif = cls.objects.create(
            user=user,
            title=title,
            message=message,
            notification_type=notif_type,
            link=link
        )

        if user.email:
            try:
                send_mail(
                    subject=title,
                    message=f"{message}\n\nView more: {settings.SITE_URL}{link if link else '/'}",
                    from_email=settings.DEFAULT_FROM_EMAIL,
                    recipient_list=[user.email],
                    fail_silently=True
                )
            except Exception as e:
                print(f"Email send failed: {e}")

        return notif