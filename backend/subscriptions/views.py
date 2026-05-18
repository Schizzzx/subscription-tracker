from datetime import date, timedelta

from django.db.models import Q
from rest_framework import permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.response import Response
from rest_framework.views import APIView

from .agents.advisor_agent import SubscriptionAdvisorAgent
from .agents.orchestrator import DocumentProcessingPipeline
from .category_rules import classify_subscription_name, monthly_price
from .models import (
    AgentRun,
    CandidateSubscription,
    FriendRequest,
    ImportedDocument,
    NotificationSettings,
    Subscription,
)
from .serializers import (
    AgentRunSerializer,
    CandidateSubscriptionSerializer,
    FriendRequestSerializer,
    ImportedDocumentSerializer,
    NotificationSettingsSerializer,
    SubscriptionSerializer,
)




def truthy(value):
    return str(value).lower() in {"1", "true", "yes", "y", "on"}


def next_unique_subscription_name(user, name):
    base = (name or "Subscription").strip() or "Subscription"
    existing = set(Subscription.objects.filter(user=user, name__istartswith=base).values_list("name", flat=True))
    if base not in existing:
        return base
    index = 2
    while True:
        candidate = f"{base} ({index})"
        if candidate not in existing:
            return candidate
        index += 1


def duplicate_subscription_payload(user, name, exclude_id=None):
    qs = Subscription.objects.filter(user=user, name__iexact=(name or "").strip())
    if exclude_id:
        qs = qs.exclude(pk=exclude_id)
    qs = qs.filter(is_active=True)
    return [
        {
            "id": item.id,
            "name": item.name,
            "price": float(item.price),
            "currency": item.currency,
            "billing_period": item.billing_period,
        }
        for item in qs
    ]

class SubscriptionViewSet(viewsets.ModelViewSet):
    queryset = Subscription.objects.all()
    serializer_class = SubscriptionSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return Subscription.objects.filter(user=self.request.user).order_by("name")

    def create(self, request, *args, **kwargs):
        data = request.data.copy()
        name = (data.get("name") or "").strip()
        allow_duplicate = truthy(data.pop("allow_duplicate", False))
        duplicates = duplicate_subscription_payload(request.user, name)

        if duplicates and not allow_duplicate:
            return Response(
                {
                    "detail": "A similar active subscription already exists.",
                    "duplicates": duplicates,
                    "requires_confirmation": True,
                },
                status=status.HTTP_409_CONFLICT,
            )

        if duplicates:
            data["name"] = next_unique_subscription_name(request.user, name)

        serializer = self.get_serializer(data=data)
        serializer.is_valid(raise_exception=True)
        serializer.save(user=request.user)
        return Response(serializer.data, status=status.HTTP_201_CREATED)

    def update(self, request, *args, **kwargs):
        partial = kwargs.pop("partial", False)
        instance = self.get_object()
        data = request.data.copy()
        name = (data.get("name") or instance.name or "").strip()
        allow_duplicate = truthy(data.pop("allow_duplicate", False))
        duplicates = duplicate_subscription_payload(request.user, name, exclude_id=instance.id)

        if duplicates and not allow_duplicate:
            return Response(
                {
                    "detail": "A similar active subscription already exists.",
                    "duplicates": duplicates,
                    "requires_confirmation": True,
                },
                status=status.HTTP_409_CONFLICT,
            )

        if duplicates:
            data["name"] = next_unique_subscription_name(request.user, name)

        serializer = self.get_serializer(instance, data=data, partial=partial)
        serializer.is_valid(raise_exception=True)
        serializer.save(user=request.user)
        return Response(serializer.data)

    def partial_update(self, request, *args, **kwargs):
        kwargs["partial"] = True
        return self.update(request, *args, **kwargs)

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)

    def perform_update(self, serializer):
        serializer.save(user=self.request.user)


class SummaryView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        subs = list(Subscription.objects.filter(user=request.user, is_active=True))
        today = date.today()
        monthly_total = 0.0
        yearly_total = 0.0
        category_totals = {}
        upcoming = []

        for subscription in subs:
            if subscription.has_trial and subscription.trial_end_date and subscription.trial_end_date >= today:
                continue

            monthly = float(monthly_price(subscription))
            yearly = monthly * 12
            category = classify_subscription_name(subscription.name)

            monthly_total += monthly
            yearly_total += yearly

            if category not in category_totals:
                category_totals[category] = {"category": category, "monthly_total": 0.0, "yearly_total": 0.0, "count": 0}
            category_totals[category]["monthly_total"] += monthly
            category_totals[category]["yearly_total"] += yearly
            category_totals[category]["count"] += 1

            if subscription.next_payment_date:
                upcoming.append({
                    "name": subscription.name,
                    "next_payment_date": subscription.next_payment_date.isoformat(),
                    "monthly_price": round(monthly, 2),
                    "currency": subscription.currency,
                })

        category_breakdown = []
        for item in category_totals.values():
            item["monthly_total"] = round(item["monthly_total"], 2)
            item["yearly_total"] = round(item["yearly_total"], 2)
            category_breakdown.append(item)
        category_breakdown.sort(key=lambda item: item["monthly_total"], reverse=True)
        upcoming.sort(key=lambda item: item["next_payment_date"])

        return Response({
            "monthly_total": round(monthly_total, 2),
            "yearly_total": round(yearly_total, 2),
            "count": len(subs),
            "category_breakdown": category_breakdown,
            "upcoming_payments": upcoming[:8],
        })


class NotificationSettingsViewSet(viewsets.ModelViewSet):
    queryset = NotificationSettings.objects.all()
    serializer_class = NotificationSettingsSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return NotificationSettings.objects.filter(user=self.request.user)

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)

    def perform_update(self, serializer):
        serializer.save(user=self.request.user)

    def create(self, request, *args, **kwargs):
        instance = NotificationSettings.objects.filter(user=request.user).first()
        if instance is not None:
            serializer = self.get_serializer(instance, data=request.data, partial=False)
            serializer.is_valid(raise_exception=True)
            self.perform_update(serializer)
            return Response(serializer.data, status=status.HTTP_200_OK)
        return super().create(request, *args, **kwargs)


class FriendRequestViewSet(viewsets.ModelViewSet):
    queryset = FriendRequest.objects.all()
    serializer_class = FriendRequestSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return FriendRequest.objects.filter(
            Q(from_user=self.request.user) | Q(to_user=self.request.user)
        )

    def perform_create(self, serializer):
        serializer.save(from_user=self.request.user)


class CommonSubscriptionsView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        user = request.user
        accepted = FriendRequest.objects.filter(
            Q(from_user=user) | Q(to_user=user),
            status="accepted",
        )
        friend_users = [
            fr.to_user if fr.from_user == user else fr.from_user
            for fr in accepted
        ]

        results = []
        my_subs = Subscription.objects.filter(user=user, is_active=True)

        for friend in friend_users:
            f_subs = Subscription.objects.filter(user=friend, is_active=True)
            for s1 in my_subs:
                for s2 in f_subs:
                    if s1.name.strip().lower() == s2.name.strip().lower():
                        results.append({
                            "friend": friend.username,
                            "service": s1.name,
                            "you_pay": float(s1.price),
                            "friend_pays": float(s2.price),
                            "suggestion": "Consider using a shared or family plan to reduce costs.",
                        })
        return Response(results)


class DocumentUploadView(APIView):
    permission_classes = [permissions.IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser]

    def post(self, request):
        uploaded_file = request.FILES.get("file")
        if not uploaded_file:
            return Response({"detail": "No file uploaded. Use multipart field name 'file'."}, status=400)

        document = ImportedDocument.objects.create(
            user=request.user,
            file=uploaded_file,
            original_filename=uploaded_file.name,
            status="uploaded",
        )

        try:
            pipeline = DocumentProcessingPipeline()
            pipeline.process_document(document)
        except Exception as exc:
            document.refresh_from_db()
            return Response(
                {
                    "detail": "File was uploaded but processing failed.",
                    "error": str(exc),
                    "document": ImportedDocumentSerializer(document, context={"request": request}).data,
                },
                status=500,
            )

        document.refresh_from_db()
        return Response(ImportedDocumentSerializer(document, context={"request": request}).data, status=201)


class ImportedDocumentViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = ImportedDocumentSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return ImportedDocument.objects.filter(user=self.request.user).order_by("-created_at")


class CandidateSubscriptionViewSet(viewsets.ModelViewSet):
    serializer_class = CandidateSubscriptionSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return CandidateSubscription.objects.filter(user=self.request.user).order_by("-created_at")

    @action(detail=True, methods=["post"])
    def accept(self, request, pk=None):
        candidate = self.get_object()

        if candidate.status == "accepted" and candidate.created_subscription:
            return Response({
                "detail": "Candidate has already been accepted.",
                "subscription_id": candidate.created_subscription_id,
            })

        if candidate.price is None:
            return Response({"detail": "Candidate has no price. Edit candidate first."}, status=400)

        allow_duplicate = truthy(request.data.get("allow_duplicate"))
        duplicates = duplicate_subscription_payload(request.user, candidate.service_name)
        if duplicates and not allow_duplicate:
            return Response(
                {
                    "detail": "A similar active subscription already exists.",
                    "duplicates": duplicates,
                    "requires_confirmation": True,
                },
                status=status.HTTP_409_CONFLICT,
            )

        billing_period = candidate.billing_period
        if billing_period == "unknown":
            billing_period = "monthly"

        next_payment_date = candidate.next_payment_date or (date.today() + timedelta(days=30))
        name = candidate.service_name
        if duplicates:
            name = next_unique_subscription_name(request.user, candidate.service_name)

        subscription = Subscription.objects.create(
            user=request.user,
            name=name,
            price=candidate.price,
            currency=candidate.currency,
            billing_period=billing_period,
            next_payment_date=next_payment_date,
            is_active=True,
            auto_renews=True,
        )

        candidate.status = "accepted"
        candidate.created_subscription = subscription
        candidate.save(update_fields=["status", "created_subscription"])

        AgentRun.objects.create(
            user=request.user,
            agent_name="candidate_acceptance",
            input_summary=candidate.service_name,
            output_summary=f"Converted to subscription id={subscription.id}",
            status="ok",
        )

        return Response({
            "detail": "Candidate converted to subscription.",
            "created": True,
            "subscription": SubscriptionSerializer(subscription, context={"request": request}).data,
        })

    @action(detail=True, methods=["post"])
    def reject(self, request, pk=None):
        candidate = self.get_object()
        candidate.status = "rejected"
        candidate.save(update_fields=["status"])
        return Response({"detail": "Candidate rejected."})


class AdvisorView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        language = request.query_params.get("language") or "English"
        agent = SubscriptionAdvisorAgent()
        return Response({"insights": agent.rule_based_insights(request.user, language=language)})


class AssistantView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        question = (request.data.get("question") or "").strip()
        if not question:
            return Response({"detail": "Question is required."}, status=400)

        language = request.data.get("language") or "English"
        agent = SubscriptionAdvisorAgent()
        answer = agent.answer_question(request.user, question, language=language)

        AgentRun.objects.create(
            user=request.user,
            agent_name="assistant",
            input_summary=question,
            output_summary=answer,
            status="ok",
        )

        return Response({"answer": answer})


class AgentRunViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = AgentRunSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return AgentRun.objects.filter(user=self.request.user).order_by("-created_at")
