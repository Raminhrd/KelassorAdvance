from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone



class TeacherProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    bio = models.TextField(blank=True, null=True)
    expertise = models.CharField(max_length=100, blank=True, null=True)
    linkedin = models.URLField(blank=True, null=True)
    github = models.URLField(blank=True, null=True)
    profile_image = models.ImageField(upload_to='teachers/', blank=True, null=True)
    is_verified = models.BooleanField(default=False)

    def __str__(self):
        return f"Teacher: {self.user.username}"


class StudentProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    birth_date = models.DateField(blank=True, null=True)
    gender = models.CharField(max_length=10, choices=[('male', 'Male'), ('female', 'Female')], blank=True, null=True)
    interests = models.TextField(blank=True, null=True)

    def __str__(self):
        return f"Student: {self.user.username}"


class Basket(models.Model):
    owner = models.ForeignKey(User, on_delete=models.CASCADE)
    discount_code = models.ForeignKey('user.DiscountCode', null=True, blank=True, on_delete=models.SET_NULL)
    total_price = models.PositiveBigIntegerField(default=0)
    delivery_price = models.PositiveBigIntegerField(default=0)
    discount = models.PositiveBigIntegerField(default=0)
    final_price = models.PositiveBigIntegerField(default=0)
    is_paid = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    @property
    def total_items(self):
        return sum(item.quantity for item in self.items.all())

    @property
    def total_products_price(self):
        return sum(item.total_price for item in self.items.all())

    @property
    def calculated_final_price(self):
        return self.total_products_price + self.delivery_price - self.discount

    def __str__(self):
        return f"Basket ({'Paid' if self.is_paid else 'Pending'}) - {self.owner.username}"


class BasketItem(models.Model):
    basket = models.ForeignKey('Basket', on_delete=models.CASCADE, related_name='items')
    product = models.ForeignKey('product.Course', on_delete=models.CASCADE)
    quantity = models.PositiveIntegerField(default=1)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('basket', 'product')

    @property
    def total_price(self):
        return self.quantity * self.product.price

    def __str__(self):
        return f"{self.product.title} × {self.quantity}"



class GroupParticipant(models.Model):
    basket_item = models.ForeignKey('BasketItem', on_delete=models.CASCADE, related_name='participants')
    name = models.CharField(max_length=100)
    phone_number = models.CharField(max_length=15)


class OTP(models.Model):
    otp = models.CharField(max_length=6)
    phone_number = models.CharField(max_length=15)
    expire_date = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f"OTP for {self.phone_number}"


class DiscountCode(models.Model):
    code = models.CharField(max_length=50, unique=True)
    amount = models.PositiveIntegerField()
    is_percent = models.BooleanField(default=False)
    valid_from = models.DateTimeField()
    valid_to = models.DateTimeField()
    usage_limit = models.PositiveIntegerField(default=1)
    used_count = models.PositiveIntegerField(default=0)
    courses = models.ManyToManyField('product.Course', blank=True)
    users = models.ManyToManyField(User, blank=True)
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return self.code

    def is_valid_for(self, user, course=None):
        now = timezone.now()
        if not(self.valid_from <= now <= self.valid_to):
            return False, "Coupon expired"

        if not self.is_active:
            return False, "Coupon is not active"

        if self.used_count >= self.usage_limit:
            return False, "Coupon usage limit exceeded"
        
        if self.users.exists() and user not in self.users.all():
            return False, "Coupon is not valid for this user"

        if course and self.courses.exists() and course not in self.courses.all():
            return False, "Coupon is not valid for this course"

        return True, "OK"