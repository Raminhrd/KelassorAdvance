from django.contrib import admin
from .models import Ticket, TicketMessage, TicketFeedback


# ---------- Inline برای پیام‌های هر تیکت ----------
class TicketMessageInline(admin.TabularInline):
    model = TicketMessage
    extra = 0
    readonly_fields = ("sender", "body", "created_at")
    can_delete = False
    ordering = ("created_at",)


# ---------- Ticket Admin ----------
@admin.register(Ticket)
class TicketAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "subject",
        "user",
        "department",
        "status",
        "is_active",
        "course",
        "created_at",
        "last_message_preview"
    )
    list_filter = ("department", "status", "is_active", "created_at")
    search_fields = ("subject", "user__username", "messages__body")
    readonly_fields = ("created_at", "updated_at")
    inlines = [TicketMessageInline]
    ordering = ("-created_at",)

    def last_message_preview(self, obj):
        last_msg = obj.messages.last()
        return last_msg.body[:40] + "..." if last_msg else "—"
    last_message_preview.short_description = "Last Message"


# ---------- TicketMessage Admin ----------
@admin.register(TicketMessage)
class TicketMessageAdmin(admin.ModelAdmin):
    list_display = ("id", "ticket", "sender", "is_seen", "created_at")
    list_filter = ("is_seen", "created_at")
    search_fields = ("body", "sender__username", "ticket__subject")
    readonly_fields = ("created_at",)
    ordering = ("-created_at",)


# ---------- TicketFeedback Admin ----------
@admin.register(TicketFeedback)
class TicketFeedbackAdmin(admin.ModelAdmin):
    list_display = ("id", "ticket", "user", "rating", "created_at")
    list_filter = ("rating", "created_at")
    search_fields = ("ticket__subject", "user__username")
    readonly_fields = ("created_at",)
    ordering = ("-created_at",)