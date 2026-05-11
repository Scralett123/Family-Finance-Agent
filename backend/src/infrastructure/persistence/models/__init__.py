# src/infrastructure/persistence/models/__init__.py
"""Import all ORM models so Alembic can discover them via Base.metadata."""

from .analysis import (
    AdviceFeedbackModel,
    AdviceModel,
    ChatMessageModel,
    ChatThreadModel,
    InsightModel,
    MonthlyReportModel,
)
from .base import Base
from .budget import BudgetModel
from .goal import GoalAllocationModel, GoalContributionModel, GoalModel
from .identity import (
    AuthSessionModel,
    FamilyMemberModel,
    FamilyModel,
    InvitationModel,
    UserModel,
)
from .ledger import (
    AccountModel,
    CategoryCorrectionModel,
    CategoryModel,
    DedupDecisionModel,
    TransactionModel,
    TransactionTagModel,
)
from .memory import MemoryEventModel, PerceptualTraceModel, UserProfileModel
from .notification import NotificationModel, NotificationPreferenceModel
from .observability import AgentTraceModel, AuditLogModel

__all__ = [
    "Base",
    "UserModel", "FamilyModel", "FamilyMemberModel", "InvitationModel", "AuthSessionModel",
    "CategoryModel", "AccountModel", "TransactionModel", "TransactionTagModel",
    "CategoryCorrectionModel", "DedupDecisionModel",
    "BudgetModel",
    "GoalModel", "GoalAllocationModel", "GoalContributionModel",
    "MonthlyReportModel", "InsightModel", "AdviceModel", "AdviceFeedbackModel",
    "ChatThreadModel", "ChatMessageModel",
    "NotificationPreferenceModel", "NotificationModel",
    "AuditLogModel", "AgentTraceModel",
    "MemoryEventModel", "UserProfileModel", "PerceptualTraceModel",
]
