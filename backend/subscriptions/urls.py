from django.urls import path
from rest_framework.routers import DefaultRouter

from .views import (
    AgentRunViewSet,
    AdvisorView,
    AssistantView,
    DocumentUploadView,
    CandidateSubscriptionViewSet,
    CommonSubscriptionsView,
    FriendRequestViewSet,
    ImportedDocumentViewSet,
    NotificationSettingsViewSet,
    SubscriptionViewSet,
    SummaryView,
)

router = DefaultRouter()
router.register(r"subscriptions", SubscriptionViewSet, basename="subscription")
router.register(r"notification-settings", NotificationSettingsViewSet, basename="notificationsettings")
router.register(r"friends", FriendRequestViewSet, basename="friendrequest")
router.register(r"ai/documents", ImportedDocumentViewSet, basename="ai-document")
router.register(r"ai/candidates", CandidateSubscriptionViewSet, basename="ai-candidate")
router.register(r"ai/agent-runs", AgentRunViewSet, basename="ai-agent-run")

urlpatterns = [
    path("summary/", SummaryView.as_view(), name="summary"),
    path("common/", CommonSubscriptionsView.as_view(), name="common-subscriptions"),
    path("ai/upload/", DocumentUploadView.as_view(), name="document-upload"),
    path("ai/insights/", AdvisorView.as_view(), name="subscription-insights"),
    path("ai/chat/", AssistantView.as_view(), name="subscription-assistant"),
]

urlpatterns += router.urls
