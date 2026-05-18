from django.contrib.auth.models import User
from django.db import models
from django.utils import timezone


class Category(models.Model):
    name = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(max_length=100, unique=True)
    icon = models.CharField(
        max_length=255,
        blank=True,
        help_text="Icon name or path used on frontend (optional).",
    )
    color = models.CharField(
        max_length=20,
        blank=True,
        help_text="Optional color code for UI, e.g. #FF0000 or red.",
    )

    def __str__(self):
        return self.name


class Subscription(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    category = models.ForeignKey(
        Category,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="subscriptions",
    )
    name = models.CharField(max_length=100)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    currency = models.CharField(max_length=10, default="EUR")
    billing_period = models.CharField(
        max_length=20,
        choices=[
            ("monthly", "Monthly"),
            ("yearly", "Yearly"),
            ("weekly", "Weekly"),
        ],
    )
    next_payment_date = models.DateField()
    is_active = models.BooleanField(default=True)
    has_trial = models.BooleanField(default=False)
    trial_end_date = models.DateField(null=True, blank=True)
    auto_renews = models.BooleanField(default=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["user", "name"],
                name="unique_subscription_per_user_and_name",
            )
        ]

    def __str__(self):
        return f"{self.user.username} -> {self.name}"


class NotificationSettings(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    days_before = models.IntegerField(default=3)
    email_enabled = models.BooleanField(default=True)
    push_enabled = models.BooleanField(default=False)

    def __str__(self):
        return f"Settings for {self.user.username}"


class FriendRequest(models.Model):
    from_user = models.ForeignKey(
        User,
        related_name="sent_requests",
        on_delete=models.CASCADE,
    )
    to_user = models.ForeignKey(
        User,
        related_name="received_requests",
        on_delete=models.CASCADE,
    )
    status = models.CharField(
        max_length=20,
        choices=[
            ("pending", "Pending"),
            ("accepted", "Accepted"),
            ("rejected", "Rejected"),
        ],
        default="pending",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("from_user", "to_user")

    def __str__(self):
        return f"{self.from_user.username} -> {self.to_user.username} ({self.status})"


class ImportedDocument(models.Model):
    DOCUMENT_TYPES = [
        ("receipt", "Receipt"),
        ("bank_statement", "Bank statement"),
        ("invoice", "Invoice"),
        ("screenshot", "Screenshot"),
        ("other", "Other"),
    ]

    STATUS = [
        ("uploaded", "Uploaded"),
        ("processed", "Processed"),
        ("failed", "Failed"),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="imported_documents")
    file = models.FileField(upload_to="documents/")
    original_filename = models.CharField(max_length=255, blank=True)
    document_type = models.CharField(max_length=30, choices=DOCUMENT_TYPES, default="other")
    status = models.CharField(max_length=20, choices=STATUS, default="uploaded")

    extracted_text = models.TextField(blank=True)
    ai_summary = models.TextField(blank=True)
    extraction_json = models.JSONField(default=dict, blank=True)
    error_message = models.TextField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    processed_at = models.DateTimeField(null=True, blank=True)

    def mark_processed(self):
        self.status = "processed"
        self.processed_at = timezone.now()
        self.save(update_fields=["status", "processed_at"])

    def mark_failed(self, message):
        self.status = "failed"
        self.error_message = str(message)
        self.processed_at = timezone.now()
        self.save(update_fields=["status", "error_message", "processed_at"])

    def __str__(self):
        return f"{self.user.username}: {self.original_filename or self.file.name}"


class ExtractedTransaction(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="extracted_transactions")
    document = models.ForeignKey(
        ImportedDocument,
        on_delete=models.CASCADE,
        related_name="transactions",
    )
    merchant = models.CharField(max_length=200, blank=True)
    description = models.CharField(max_length=255, blank=True)
    amount = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    currency = models.CharField(max_length=10, default="EUR")
    transaction_date = models.DateField(null=True, blank=True)
    category = models.CharField(max_length=100, blank=True)
    confidence = models.FloatField(default=0.0)
    raw_data = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        value = f"{self.amount} {self.currency}" if self.amount is not None else "unknown amount"
        return f"{self.merchant or self.description}: {value}"


class CandidateSubscription(models.Model):
    STATUS = [
        ("pending", "Pending"),
        ("accepted", "Accepted"),
        ("rejected", "Rejected"),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="candidate_subscriptions")
    document = models.ForeignKey(
        ImportedDocument,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="candidate_subscriptions",
    )
    service_name = models.CharField(max_length=150)
    price = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    currency = models.CharField(max_length=10, default="EUR")
    billing_period = models.CharField(
        max_length=20,
        choices=[
            ("monthly", "Monthly"),
            ("yearly", "Yearly"),
            ("weekly", "Weekly"),
            ("unknown", "Unknown"),
        ],
        default="monthly",
    )
    next_payment_date = models.DateField(null=True, blank=True)
    evidence = models.TextField(blank=True)
    confidence = models.FloatField(default=0.0)
    status = models.CharField(max_length=20, choices=STATUS, default="pending")
    created_subscription = models.ForeignKey(
        Subscription,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="source_candidates",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [
            models.Index(fields=["user", "status"]),
            models.Index(fields=["user", "service_name"]),
        ]

    def __str__(self):
        return f"Candidate: {self.service_name} ({self.status})"


class AgentRun(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="agent_runs")
    agent_name = models.CharField(max_length=100)
    input_summary = models.TextField(blank=True)
    output_summary = models.TextField(blank=True)
    status = models.CharField(max_length=20, default="ok")
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.agent_name}: {self.status}"
