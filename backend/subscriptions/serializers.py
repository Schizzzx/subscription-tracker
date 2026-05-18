import csv
import io
import re

from rest_framework import serializers

from .category_rules import classify_subscription_name, monthly_price
from .models import (
    AgentRun,
    CandidateSubscription,
    ExtractedTransaction,
    FriendRequest,
    ImportedDocument,
    NotificationSettings,
    Subscription,
)


class SubscriptionSerializer(serializers.ModelSerializer):
    category_guess = serializers.SerializerMethodField()
    monthly_price = serializers.SerializerMethodField()

    class Meta:
        model = Subscription
        fields = [
            "id",
            "user",
            "category",
            "category_guess",
            "name",
            "price",
            "currency",
            "billing_period",
            "next_payment_date",
            "is_active",
            "has_trial",
            "trial_end_date",
            "auto_renews",
            "monthly_price",
        ]
        read_only_fields = ["user", "category_guess", "monthly_price"]

    def get_category_guess(self, obj):
        if obj.category_id and obj.category:
            return obj.category.name
        return classify_subscription_name(obj.name)

    def get_monthly_price(self, obj):
        return round(float(monthly_price(obj)), 2)

    def validate(self, attrs):
        request = self.context.get("request")
        user = getattr(request, "user", None)

        if not user or not user.is_authenticated:
            return attrs

        name = attrs.get("name") or getattr(self.instance, "name", None)
        if not name:
            return attrs

        qs = Subscription.objects.filter(user=user, name__iexact=name.strip())
        if self.instance is not None:
            qs = qs.exclude(pk=self.instance.pk)

        if qs.exists():
            raise serializers.ValidationError({"name": "You already have a subscription with this name."})

        return attrs


class NotificationSettingsSerializer(serializers.ModelSerializer):
    class Meta:
        model = NotificationSettings
        fields = "__all__"
        read_only_fields = ["user"]


class FriendRequestSerializer(serializers.ModelSerializer):
    class Meta:
        model = FriendRequest
        fields = "__all__"
        read_only_fields = ["from_user"]


class ExtractedTransactionSerializer(serializers.ModelSerializer):
    raw_preview = serializers.SerializerMethodField()

    class Meta:
        model = ExtractedTransaction
        fields = [
            "id",
            "merchant",
            "description",
            "amount",
            "currency",
            "transaction_date",
            "category",
            "confidence",
            "raw_preview",
            "created_at",
        ]
        read_only_fields = fields

    def get_raw_preview(self, obj):
        raw_line = ""
        if isinstance(obj.raw_data, dict):
            raw_line = obj.raw_data.get("raw_line") or ""
        return build_safe_preview(raw_line or obj.description)


class CandidateSubscriptionSerializer(serializers.ModelSerializer):
    evidence_preview = serializers.SerializerMethodField()

    class Meta:
        model = CandidateSubscription
        fields = [
            "id",
            "service_name",
            "price",
            "currency",
            "billing_period",
            "next_payment_date",
            "evidence_preview",
            "confidence",
            "status",
            "created_at",
            "document",
            "created_subscription",
        ]
        read_only_fields = ["user", "document", "created_subscription", "evidence_preview"]

    def get_evidence_preview(self, obj):
        return build_safe_preview(obj.evidence)


class ImportedDocumentSerializer(serializers.ModelSerializer):
    transactions = ExtractedTransactionSerializer(many=True, read_only=True)
    candidate_subscriptions = CandidateSubscriptionSerializer(many=True, read_only=True)
    extracted_text_preview = serializers.SerializerMethodField()

    class Meta:
        model = ImportedDocument
        fields = [
            "id",
            "original_filename",
            "document_type",
            "status",
            "ai_summary",
            "extracted_text_preview",
            "transactions",
            "candidate_subscriptions",
            "created_at",
            "processed_at",
        ]
        read_only_fields = fields

    def get_extracted_text_preview(self, obj):
        return build_safe_preview(obj.extracted_text, limit=2500)


class AgentRunSerializer(serializers.ModelSerializer):
    class Meta:
        model = AgentRun
        fields = ["id", "agent_name", "input_summary", "output_summary", "status", "created_at"]
        read_only_fields = ["user"]


def build_safe_preview(value, limit=350):
    if not value:
        return ""

    text = str(value).replace("\r", " ").replace("\n", " ").strip()
    csv_preview = _csv_preview(text)
    if csv_preview:
        return csv_preview[:limit]

    text = _mask_sensitive_data(text)
    text = re.sub(r"\s+", " ", text).strip()
    return text[:limit]


def _csv_preview(text):
    if ";" not in text:
        return ""
    try:
        row = next(csv.reader(io.StringIO(text), delimiter=";"))
    except Exception:
        return ""
    row = [cell.strip() for cell in row if cell and cell.strip()]
    if len(row) < 4:
        return ""

    date_value = next((cell for cell in row if re.search(r"\b\d{2}[./-]\d{2}[./-]\d{4}\b", cell)), "")
    currency = next((cell for cell in row if cell.upper() in {"EUR", "USD", "GBP"}), "EUR")
    amount = ""
    for cell in reversed(row):
        if re.fullmatch(r"[-+]?\d+[,.]\d{2}", cell.strip()):
            amount = cell.strip()
            break

    merchant = ""
    for cell in row:
        lower = cell.lower()
        if len(cell) < 3:
            continue
        if _looks_sensitive(cell):
            continue
        if re.fullmatch(r"[-+]?\d+[,.]\d{2}", cell):
            continue
        if cell.upper() in {"EUR", "USD", "GBP", "D", "C", "CTX"}:
            continue
        if "pirkums" in lower or "payment" in lower:
            continue
        if any(char.isalpha() for char in cell) and not re.search(r"\d{10,}", cell):
            merchant = cell
            break

    parts = [part for part in [date_value, merchant, f"{amount} {currency}".strip()] if part]
    return " | ".join(parts)


def _mask_sensitive_data(text):
    text = re.sub(r"\b[A-Z]{2}\d{2}[A-Z0-9]{10,30}\b", "[account]", text)
    text = re.sub(r"\b\d{4,6}\*{3,}\d{2,6}\b", "[card]", text)
    text = re.sub(r"\b\d{12,}\b", "[number]", text)
    text = re.sub(r"\b\d{8,}\b", "[number]", text)
    return text


def _looks_sensitive(value):
    upper = value.upper()
    return bool(
        re.search(r"\b[A-Z]{2}\d{2}[A-Z0-9]{10,30}\b", upper)
        or re.search(r"\d{4,6}\*{3,}\d{2,6}", value)
        or re.fullmatch(r"\d{8,}", value)
    )
