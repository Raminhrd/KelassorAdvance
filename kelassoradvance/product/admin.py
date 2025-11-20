from django.contrib import admin
from product.models import Category, Course, Section, Video, Attachment, CourseReview


# ---------- Video Inline ----------
class VideoInline(admin.TabularInline):
    model = Video
    extra = 0
    ordering = ("order",)
    readonly_fields = ("duration",)


# ---------- Attachment Inline ----------
class AttachmentInline(admin.TabularInline):
    model = Attachment
    extra = 0
    readonly_fields = ("uploaded_at",)


# ---------- Section Inline ----------
class SectionInline(admin.TabularInline):
    model = Section
    extra = 0
    ordering = ("order",)


# ---------- Category ----------
@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("id", "title", "slug", "is_active", "rating")
    list_filter = ("is_active",)
    search_fields = ("title", "slug")
    ordering = ("title",)


# ---------- Course ----------
@admin.register(Course)
class CourseAdmin(admin.ModelAdmin):
    list_display = (
        "id", "title", "category", "price",
        "is_online", "is_recorded", "is_active",
        "created_at", "rating",
        "students_count", "videos_count",
    )
    list_filter = ("is_active", "is_recorded", "category", "created_at")
    search_fields = ("title", "description")
    ordering = ("-created_at",)
    readonly_fields = ("created_at", "updated_at")
    prepopulated_fields = {"slug": ("title",)}

    #  فقط Section
    inlines = [SectionInline, AttachmentInline]

    def students_count(self, obj):
        return obj.students.count()

    def videos_count(self, obj):
        return Video.objects.filter(section__course=obj).count()


# ---------- Section ----------
@admin.register(Section)
class SectionAdmin(admin.ModelAdmin):
    list_display = ("id", "title", "course", "order")
    list_filter = ("course",)
    ordering = ("course", "order")
    search_fields = ("title",)

    # ✔ فقط Video
    inlines = [VideoInline]


# ---------- Video ----------
@admin.register(Video)
class VideoAdmin(admin.ModelAdmin):
    list_display = ("id", "title", "section", "order", "is_preview")
    list_filter = ("is_preview", "section__course")
    search_fields = ("title",)
    ordering = ("section", "order")


# ---------- Review ----------
@admin.register(CourseReview)
class CourseReviewAdmin(admin.ModelAdmin):
    list_display = ("id", "user", "course", "rating", "created_at")
    list_filter = ("rating", "created_at")
    search_fields = ("user__username", "course__title", "comment")
    ordering = ("-created_at",)

