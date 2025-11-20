from django.db import models
from user.models import User
from product.models import Course



class Department(models.TextChoices):
    GENERAL = "GENERAL", "عمومی"
    FINANCE = "FINANCE", "مالی"
    TECHNICAL = "TECHNICAL", "فنی"
    EDUCATION = "EDUCATION", "آموزشی"


class Ticket(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="tickets")
    subject = models.CharField(max_length=150)
    course = models.ForeignKey(
        Course, null=True, blank=True,
        on_delete=models.SET_NULL,
        related_name="tickets"
    )
    department = models.CharField(max_length=20,choices=Department.choices,default=Department.GENERAL)
    status = models.CharField(max_length=20,choices=[('open', 'Open'),('answered', 'Answered'),('closed', 'Closed')],default='open')
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.subject} ({self.user.username})"


class TicketMessage(models.Model):
    ticket = models.ForeignKey(Ticket, on_delete=models.CASCADE, related_name="messages")
    sender = models.ForeignKey(User, on_delete=models.CASCADE)
    body = models.TextField()
    is_seen = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at"]

    def __str__(self):
        return f"{self.ticket.subject} - {self.sender.username}"
    

class TicketFeedback(models.Model):
    ticket = models.OneToOneField(Ticket, on_delete=models.CASCADE, related_name="feedback")
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    rating = models.PositiveSmallIntegerField(choices=[(1, 'bad'), (2, 'not good'), (3, 'good'), (4, 'nice')])
    comment = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Feedback by {self.user.username} for Ticket #{self.ticket.id}"
