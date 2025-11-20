from django.db.models.signals import post_save
from django.dispatch import receiver
from user.models import Basket
from support.models import TicketMessage
from notification.models import Notification


@receiver(post_save, sender=Basket)
def send_purchase_notification(sender, instance, created, **kwargs):

    if instance.is_paid:
        Notification.send(
            user=instance.owner,
            title="Payment Successful 🎉",
            message="Your purchase has been completed successfully. The courses are now available in your dashboard.",
            notif_type="purchase",
            link="/user/dashboard/courses/"
        )


@receiver(post_save, sender=TicketMessage)
def send_support_reply_notification(sender, instance, created, **kwargs):

    if created and instance.sender.is_staff:
        Notification.send(
            user=instance.ticket.user,
            title=f"New reply to your ticket: {instance.ticket.subject}",
            message="Support has replied to your ticket. Please check your dashboard for details.",
            notif_type="support",
            link=f"/user/dashboard/support/{instance.ticket.id}/"
        )