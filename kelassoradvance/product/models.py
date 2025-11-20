from django.db import models
from django.utils.text import slugify
from django.utils import timezone
from django.core.validators import MinValueValidator, MaxValueValidator
from user.models import TeacherProfile
from user.models import User



class Category(models.Model):
    title = models.CharField(max_length=50)
    slug = models.SlugField(unique=True, blank=True)
    description = models.TextField(blank=True, null=True)
    is_active = models.BooleanField(default=True)
    rating = models.DecimalField(max_digits=2, decimal_places=1, default=0)

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.title)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.title


class Course(models.Model):
    students = models.ManyToManyField('user.StudentProfile',blank=True)
    title = models.CharField(max_length=100)
    slug = models.SlugField(unique=True, blank=True)
    description = models.TextField()
    category = models.ForeignKey(Category, on_delete=models.CASCADE, related_name='courses')
    teachers = models.ManyToManyField(TeacherProfile, related_name='courses')
    price = models.PositiveBigIntegerField()
    image = models.ImageField(upload_to='courses/images/', null=True, blank=True)
    start_date = models.DateField(null=True, blank=True)
    end_date = models.DateField(null=True, blank=True)
    access_duration_days = models.PositiveIntegerField(null=True, blank=True)
    is_recorded = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    rating = models.DecimalField(max_digits=2, decimal_places=1, default=0)

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.title)
        super().save(*args, **kwargs)

    @property
    def is_online(self):
        if self.is_recorded:
            return False
        if self.end_date:
            return self.end_date >= timezone.now().date()
        return True

    @property
    def is_offline(self):
        return not self.is_online

    def __str__(self):
        return self.title


class Section(models.Model):
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name='sections')
    title = models.CharField(max_length=100)
    order = models.PositiveIntegerField(default=1)

    class Meta:
        ordering = ['order']

    def __str__(self):
        return f"{self.course.title} - {self.title}"


class Video(models.Model):
    section = models.ForeignKey(Section, on_delete=models.CASCADE, related_name='videos')
    title = models.CharField(max_length=100)
    video_file = models.FileField(upload_to='courses/videos/')
    duration = models.DurationField(null=True, blank=True)
    order = models.PositiveIntegerField(default=1)
    is_preview = models.BooleanField(default=False)

    class Meta:
        ordering = ['order']

    def __str__(self):
        return f"{self.section.title} - {self.title}"


class Attachment(models.Model):
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name='attachments')
    title = models.CharField(max_length=100)
    file = models.FileField(upload_to='courses/attachments/')
    uploaded_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.course.title} - {self.title}"
    

class CourseReview(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='reviews')
    course = models.ForeignKey('Course', on_delete=models.CASCADE, related_name='reviews')
    rating = models.DecimalField(max_digits=2,decimal_places=1,validators=[MinValueValidator(0.5), MaxValueValidator(5.0)])
    comment = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('user', 'course')
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.user} → {self.course.title} ({self.rating})"

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)

        #avrage rate for course
        avg = self.course.reviews.aggregate(models.Avg('rating'))['rating__avg'] or 0
        self.course.rating = round(avg, 1)
        self.course.save(update_fields=['rating'])

        #avrage rate for cateory(course avrages)
        category_avg = self.course.category.courses.aggregate(models.Avg('rating'))['rating__avg'] or 0
        self.course.category.rating = round(category_avg, 1)
        self.course.category.save(update_fields=['rating'])


class Enrollment(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    course = models.ForeignKey(Course, on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)
    expire_at = models.DateTimeField(null=True, blank=True)

    def remaining_days(self):
        from django.utils import timezone
        if not self.expire_at:
            return None
        delta = self.expire_at.date() - timezone.now().date()
        return max(delta.days, 0)

    def is_expired(self):
        from django.utils import timezone
        if not self.expire_at:
            return False
        return timezone.now() > self.expire_at

    def __str__(self):
        return f"{self.user} → {self.course}"
