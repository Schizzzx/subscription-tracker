from django.contrib import admin

from .models import (
    AgentRun,
    CandidateSubscription,
    Category,
    ExtractedTransaction,
    FriendRequest,
    ImportedDocument,
    NotificationSettings,
    Subscription,
)


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "slug", "color")
    search_fields = ("name", "slug")


@admin.register(Subscription)
class SubscriptionAdmin(admin.ModelAdmin):
    list_display = ("user", "name", "price", "currency", "billing_period", "next_payment_date", "is_active")
    list_filter = ("billing_period", "currency", "is_active", "auto_renews")
    search_fields = ("name", "user__username")


@admin.register(NotificationSettings)
class NotificationSettingsAdmin(admin.ModelAdmin):
    list_display = ("user", "days_before", "email_enabled", "push_enabled")


@admin.register(FriendRequest)
class FriendRequestAdmin(admin.ModelAdmin):
    list_display = ("from_user", "to_user", "status", "created_at")
    list_filter = ("status",)


@admin.register(ImportedDocument)
class ImportedDocumentAdmin(admin.ModelAdmin):
    list_display = ("user", "original_filename", "document_type", "status", "created_at", "processed_at")
    list_filter = ("status", "document_type", "created_at")
    search_fields = ("original_filename", "extracted_text", "user__username")
    readonly_fields = ("extracted_text", "ai_summary", "extraction_json", "error_message", "created_at", "processed_at")


@admin.register(ExtractedTransaction)
class ExtractedTransactionAdmin(admin.ModelAdmin):
    list_display = ("user", "merchant", "amount", "currency", "transaction_date", "confidence")
    list_filter = ("currency", "category")
    search_fields = ("merchant", "description", "user__username")


@admin.register(CandidateSubscription)
class CandidateSubscriptionAdmin(admin.ModelAdmin):
    list_display = ("user", "service_name", "price", "currency", "billing_period", "status", "confidence")
    list_filter = ("status", "billing_period", "currency")
    search_fields = ("service_name", "evidence", "user__username")


@admin.register(AgentRun)
class AgentRunAdmin(admin.ModelAdmin):
    list_display = ("user", "agent_name", "status", "created_at")
    list_filter = ("agent_name", "status", "created_at")
    search_fields = ("agent_name", "input_summary", "output_summary", "user__username")
