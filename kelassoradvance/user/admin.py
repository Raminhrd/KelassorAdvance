from django.contrib import admin
from user.models import TeacherProfile, StudentProfile, Basket, BasketItem, OTP, DiscountCode


# ---------------- Teacher Profile ----------------
@admin.register(TeacherProfile)
class TeacherProfileAdmin(admin.ModelAdmin):
    list_display = ("id", "user", "expertise", "is_verified")
    list_filter = ("is_verified",)
    search_fields = ("user__username", "user__first_name", "user__last_name", "expertise")
    ordering = ("-id",)


# ---------------- Student Profile ----------------
@admin.register(StudentProfile)
class StudentProfileAdmin(admin.ModelAdmin):
    list_display = ("id", "user", "gender", "birth_date")
    list_filter = ("gender",)
    search_fields = ("user__username", "user__first_name", "user__last_name")
    ordering = ("-id",)


# ---------------- BasketItem Inline ----------------
class BasketItemInline(admin.TabularInline):
    model = BasketItem
    extra = 0
    readonly_fields = ("product", "quantity", "created_at")
    can_delete = False


# ---------------- Basket ----------------
@admin.register(Basket)
class BasketAdmin(admin.ModelAdmin):
    list_display = ("id", "owner", "total_price", "discount", "final_price", "is_paid", "created_at")
    list_filter = ("is_paid", "created_at")
    search_fields = ("owner__username",)
    readonly_fields = ("created_at", "total_price", "discount", "final_price")
    ordering = ("-created_at",)
    inlines = [BasketItemInline]


# ---------------- BasketItem ----------------
@admin.register(BasketItem)
class BasketItemAdmin(admin.ModelAdmin):
    list_display = ("id", "basket", "product", "quantity", "created_at")
    list_filter = ("created_at", "product")
    search_fields = ("product__title", "basket__owner__username")
    ordering = ("-created_at",)


# ---------------- OTP ----------------
@admin.register(OTP)
class OTPAdmin(admin.ModelAdmin):
    list_display = ("phone_number", "otp", "expire_date")
    list_filter = ("expire_date",)
    search_fields = ("phone_number",)
    ordering = ("-expire_date",)


# ---------------- Discount Code ----------------
@admin.register(DiscountCode)
class DiscountCodeAdmin(admin.ModelAdmin):
    list_display = ("code", "amount", "is_percent", "usage_limit", "used_count", "valid_from", "valid_to", "is_active")
    list_filter = ("is_percent", "is_active", "valid_from", "valid_to")
    search_fields = ("code",)
    filter_horizontal = ("courses", "users")
    ordering = ("-valid_from",)
