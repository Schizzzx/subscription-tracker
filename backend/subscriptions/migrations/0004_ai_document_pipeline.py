import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ("subscriptions", "0003_subscription_unique_subscription_per_user_and_name"),
    ]

    operations = [
        migrations.CreateModel(
            name="ImportedDocument",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("file", models.FileField(upload_to="documents/")),
                ("original_filename", models.CharField(blank=True, max_length=255)),
                ("document_type", models.CharField(choices=[("receipt", "Receipt"), ("bank_statement", "Bank statement"), ("invoice", "Invoice"), ("screenshot", "Screenshot"), ("other", "Other")], default="other", max_length=30)),
                ("status", models.CharField(choices=[("uploaded", "Uploaded"), ("processed", "Processed"), ("failed", "Failed")], default="uploaded", max_length=20)),
                ("extracted_text", models.TextField(blank=True)),
                ("ai_summary", models.TextField(blank=True)),
                ("extraction_json", models.JSONField(blank=True, default=dict)),
                ("error_message", models.TextField(blank=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("processed_at", models.DateTimeField(blank=True, null=True)),
                ("user", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="imported_documents", to=settings.AUTH_USER_MODEL)),
            ],
        ),
        migrations.CreateModel(
            name="AgentRun",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("agent_name", models.CharField(max_length=100)),
                ("input_summary", models.TextField(blank=True)),
                ("output_summary", models.TextField(blank=True)),
                ("status", models.CharField(default="ok", max_length=20)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("user", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="agent_runs", to=settings.AUTH_USER_MODEL)),
            ],
        ),
        migrations.CreateModel(
            name="ExtractedTransaction",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("merchant", models.CharField(blank=True, max_length=200)),
                ("description", models.CharField(blank=True, max_length=255)),
                ("amount", models.DecimalField(blank=True, decimal_places=2, max_digits=10, null=True)),
                ("currency", models.CharField(default="EUR", max_length=10)),
                ("transaction_date", models.DateField(blank=True, null=True)),
                ("category", models.CharField(blank=True, max_length=100)),
                ("confidence", models.FloatField(default=0.0)),
                ("raw_data", models.JSONField(blank=True, default=dict)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("document", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="transactions", to="subscriptions.importeddocument")),
                ("user", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="extracted_transactions", to=settings.AUTH_USER_MODEL)),
            ],
        ),
        migrations.CreateModel(
            name="CandidateSubscription",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("service_name", models.CharField(max_length=150)),
                ("price", models.DecimalField(blank=True, decimal_places=2, max_digits=10, null=True)),
                ("currency", models.CharField(default="EUR", max_length=10)),
                ("billing_period", models.CharField(choices=[("monthly", "Monthly"), ("yearly", "Yearly"), ("weekly", "Weekly"), ("unknown", "Unknown")], default="monthly", max_length=20)),
                ("next_payment_date", models.DateField(blank=True, null=True)),
                ("evidence", models.TextField(blank=True)),
                ("confidence", models.FloatField(default=0.0)),
                ("status", models.CharField(choices=[("pending", "Pending"), ("accepted", "Accepted"), ("rejected", "Rejected")], default="pending", max_length=20)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("created_subscription", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="source_candidates", to="subscriptions.subscription")),
                ("document", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="candidate_subscriptions", to="subscriptions.importeddocument")),
                ("user", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="candidate_subscriptions", to=settings.AUTH_USER_MODEL)),
            ],
        ),
        migrations.AddIndex(
            model_name="candidatesubscription",
            index=models.Index(fields=["user", "status"], name="subscriptio_user_id_6e9f7a_idx"),
        ),
        migrations.AddIndex(
            model_name="candidatesubscription",
            index=models.Index(fields=["user", "service_name"], name="subscriptio_user_id_2f841b_idx"),
        ),
    ]
