from django.db.models.signals import post_save
from django.dispatch import receiver
from django.contrib.auth.models import User
from user.models import StudentProfile


@receiver(post_save, sender=User)
def create_student_profile(sender, instance, created, **kwargs):

    if created:
        StudentProfile.objects.create(user=instance)
        print(f"StudentProfile created for {instance.username}")
