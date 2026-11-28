import enum
import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import (
    JSON,
    Boolean,
    CheckConstraint,
    DateTime,
    Enum,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class UserRole(enum.StrEnum):
    USER = "user"
    ADMIN = "admin"


class OfferStatus(enum.StrEnum):
    ACTIVE = "active"
    COMPLETED = "completed"


class ProcessingStatus(enum.StrEnum):
    PENDING = "pending"
    PROCESSING = "processing"
    PROCESSED = "processed"
    REJECTED = "rejected"
    FAILED = "failed"


class JobStatus(enum.StrEnum):
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETE = "complete"
    RETRY = "retry"
    DEAD = "dead"


class TimestampMixin:
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class User(TimestampMixin, Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(320), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(512))
    role: Mapped[UserRole] = mapped_column(Enum(UserRole), default=UserRole.USER)
    wallet: Mapped["Wallet"] = relationship(back_populates="user", uselist=False)


class Offer(TimestampMixin, Base):
    __tablename__ = "offers"
    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(140), unique=True)
    description: Mapped[str] = mapped_column(Text)
    category: Mapped[str] = mapped_column(String(60), index=True)
    image_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, index=True)
    milestones: Mapped[list["Milestone"]] = relationship(
        back_populates="offer", cascade="all, delete-orphan", order_by="Milestone.target_level"
    )


class Milestone(TimestampMixin, Base):
    __tablename__ = "milestones"
    __table_args__ = (
        UniqueConstraint("offer_id", "name"),
        UniqueConstraint("offer_id", "target_level"),
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    offer_id: Mapped[int] = mapped_column(ForeignKey("offers.id", ondelete="CASCADE"), index=True)
    name: Mapped[str] = mapped_column(String(100))
    target_level: Mapped[int] = mapped_column(Integer)
    reward_coins: Mapped[int] = mapped_column(Integer)
    offer: Mapped[Offer] = relationship(back_populates="milestones")
    question: Mapped["ChallengeQuestion | None"] = relationship(
        back_populates="milestone", uselist=False, cascade="all, delete-orphan"
    )


class UserOffer(Base):
    __tablename__ = "user_offers"
    __table_args__ = (UniqueConstraint("user_id", "offer_id"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    offer_id: Mapped[int] = mapped_column(ForeignKey("offers.id", ondelete="CASCADE"), index=True)
    tracking_id: Mapped[str] = mapped_column(
        String(64), unique=True, index=True, default=lambda: f"trk_{uuid.uuid4().hex}"
    )
    status: Mapped[OfferStatus] = mapped_column(Enum(OfferStatus), default=OfferStatus.ACTIVE)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    offer: Mapped[Offer] = relationship()
    rewards: Mapped[list["RewardTransaction"]] = relationship(back_populates="user_offer")


class TrackingEvent(Base):
    __tablename__ = "tracking_events"
    __table_args__ = (
        Index("ix_tracking_events_status_received", "processing_status", "received_at"),
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    provider_event_id: Mapped[str] = mapped_column(String(128), unique=True, index=True)
    tracking_id: Mapped[str] = mapped_column(String(64), index=True)
    milestone_id: Mapped[int | None] = mapped_column(ForeignKey("milestones.id"), nullable=True)
    payload: Mapped[dict[str, Any]] = mapped_column(JSON)
    processing_status: Mapped[ProcessingStatus] = mapped_column(
        Enum(ProcessingStatus), default=ProcessingStatus.PENDING
    )
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    received_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    processed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class RewardTransaction(TimestampMixin, Base):
    __tablename__ = "reward_transactions"
    __table_args__ = (
        UniqueConstraint("user_offer_id", "milestone_id", name="uq_reward_user_offer_milestone"),
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    user_offer_id: Mapped[int] = mapped_column(ForeignKey("user_offers.id"), index=True)
    milestone_id: Mapped[int] = mapped_column(ForeignKey("milestones.id"))
    tracking_event_id: Mapped[int] = mapped_column(ForeignKey("tracking_events.id"), unique=True)
    amount: Mapped[int] = mapped_column(Integer)
    user_offer: Mapped[UserOffer] = relationship(back_populates="rewards")
    milestone: Mapped[Milestone] = relationship()


class Wallet(Base):
    __tablename__ = "wallets"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), unique=True)
    balance: Mapped[int] = mapped_column(Integer, default=0)
    user: Mapped[User] = relationship(back_populates="wallet")


class ProcessingJob(TimestampMixin, Base):
    __tablename__ = "processing_jobs"
    __table_args__ = (Index("ix_jobs_claim", "status", "next_attempt_at"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    tracking_event_id: Mapped[int] = mapped_column(
        ForeignKey("tracking_events.id", ondelete="CASCADE"), unique=True
    )
    status: Mapped[JobStatus] = mapped_column(Enum(JobStatus), default=JobStatus.PENDING)
    attempts: Mapped[int] = mapped_column(Integer, default=0)
    next_attempt_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    locked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class ChallengeQuestion(TimestampMixin, Base):
    __tablename__ = "challenge_questions"
    __table_args__ = (CheckConstraint("correct_option >= 0", name="ck_question_correct_option"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    milestone_id: Mapped[int] = mapped_column(
        ForeignKey("milestones.id", ondelete="CASCADE"), unique=True, index=True
    )
    prompt: Mapped[str] = mapped_column(Text)
    options: Mapped[list[str]] = mapped_column(JSON)
    correct_option: Mapped[int] = mapped_column(Integer)
    milestone: Mapped[Milestone] = relationship(back_populates="question")


class ChallengeAttempt(TimestampMixin, Base):
    __tablename__ = "challenge_attempts"
    __table_args__ = (
        CheckConstraint("selected_option >= 0", name="ck_attempt_selected_option"),
        Index("ix_challenge_attempt_participation_question", "user_offer_id", "question_id"),
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    user_offer_id: Mapped[int] = mapped_column(
        ForeignKey("user_offers.id", ondelete="CASCADE"), index=True
    )
    question_id: Mapped[int] = mapped_column(
        ForeignKey("challenge_questions.id", ondelete="CASCADE"), index=True
    )
    selected_option: Mapped[int] = mapped_column(Integer)
    is_correct: Mapped[bool] = mapped_column(Boolean)
