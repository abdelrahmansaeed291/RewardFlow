"""Initial RewardFlow schema."""

import sqlalchemy as sa

from alembic import op

revision = "20261128_0001"
down_revision = None
branch_labels = None
depends_on = None

user_role = sa.Enum("USER", "ADMIN", name="userrole")
offer_status = sa.Enum("ACTIVE", "COMPLETED", name="offerstatus")
processing_status = sa.Enum(
    "PENDING", "PROCESSING", "PROCESSED", "REJECTED", "FAILED", name="processingstatus"
)
job_status = sa.Enum("PENDING", "PROCESSING", "COMPLETE", "RETRY", "DEAD", name="jobstatus")


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("email", sa.String(320), nullable=False),
        sa.Column("password_hash", sa.String(512), nullable=False),
        sa.Column("role", user_role, nullable=False),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.UniqueConstraint("email"),
    )
    op.create_index("ix_users_email", "users", ["email"])
    op.create_table(
        "offers",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("title", sa.String(140), nullable=False, unique=True),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("category", sa.String(60), nullable=False),
        sa.Column("image_url", sa.String(500)),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
    )
    op.create_index("ix_offers_category", "offers", ["category"])
    op.create_index("ix_offers_is_active", "offers", ["is_active"])
    op.create_table(
        "milestones",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "offer_id", sa.Integer(), sa.ForeignKey("offers.id", ondelete="CASCADE"), nullable=False
        ),
        sa.Column("name", sa.String(100), nullable=False),
        sa.Column("target_level", sa.Integer(), nullable=False),
        sa.Column("reward_coins", sa.Integer(), nullable=False),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.UniqueConstraint("offer_id", "name"),
        sa.UniqueConstraint("offer_id", "target_level"),
        sa.CheckConstraint("reward_coins > 0"),
    )
    op.create_index("ix_milestones_offer_id", "milestones", ["offer_id"])
    op.create_table(
        "wallets",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "user_id",
            sa.Integer(),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
            unique=True,
        ),
        sa.Column("balance", sa.Integer(), nullable=False),
        sa.CheckConstraint("balance >= 0"),
    )
    op.create_table(
        "user_offers",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False
        ),
        sa.Column(
            "offer_id", sa.Integer(), sa.ForeignKey("offers.id", ondelete="CASCADE"), nullable=False
        ),
        sa.Column("tracking_id", sa.String(64), nullable=False, unique=True),
        sa.Column("status", offer_status, nullable=False),
        sa.Column(
            "started_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.Column("completed_at", sa.DateTime(timezone=True)),
        sa.UniqueConstraint("user_id", "offer_id"),
    )
    op.create_index("ix_user_offers_user_id", "user_offers", ["user_id"])
    op.create_index("ix_user_offers_offer_id", "user_offers", ["offer_id"])
    op.create_index("ix_user_offers_tracking_id", "user_offers", ["tracking_id"])
    op.create_table(
        "tracking_events",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("provider_event_id", sa.String(128), nullable=False, unique=True),
        sa.Column("tracking_id", sa.String(64), nullable=False),
        sa.Column("milestone_id", sa.Integer(), sa.ForeignKey("milestones.id")),
        sa.Column("payload", sa.JSON(), nullable=False),
        sa.Column("processing_status", processing_status, nullable=False),
        sa.Column("error_message", sa.Text()),
        sa.Column(
            "received_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.Column("processed_at", sa.DateTime(timezone=True)),
    )
    op.create_index(
        "ix_tracking_events_provider_event_id", "tracking_events", ["provider_event_id"]
    )
    op.create_index("ix_tracking_events_tracking_id", "tracking_events", ["tracking_id"])
    op.create_index(
        "ix_tracking_events_status_received",
        "tracking_events",
        ["processing_status", "received_at"],
    )
    op.create_table(
        "processing_jobs",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "tracking_event_id",
            sa.Integer(),
            sa.ForeignKey("tracking_events.id", ondelete="CASCADE"),
            nullable=False,
            unique=True,
        ),
        sa.Column("status", job_status, nullable=False),
        sa.Column("attempts", sa.Integer(), nullable=False),
        sa.Column(
            "next_attempt_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column("locked_at", sa.DateTime(timezone=True)),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
    )
    op.create_index("ix_jobs_claim", "processing_jobs", ["status", "next_attempt_at"])
    op.create_table(
        "reward_transactions",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("user_offer_id", sa.Integer(), sa.ForeignKey("user_offers.id"), nullable=False),
        sa.Column("milestone_id", sa.Integer(), sa.ForeignKey("milestones.id"), nullable=False),
        sa.Column(
            "tracking_event_id",
            sa.Integer(),
            sa.ForeignKey("tracking_events.id"),
            nullable=False,
            unique=True,
        ),
        sa.Column("amount", sa.Integer(), nullable=False),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.UniqueConstraint("user_offer_id", "milestone_id", name="uq_reward_user_offer_milestone"),
        sa.CheckConstraint("amount > 0"),
    )
    op.create_index("ix_reward_transactions_user_id", "reward_transactions", ["user_id"])
    op.create_index(
        "ix_reward_transactions_user_offer_id", "reward_transactions", ["user_offer_id"]
    )


def downgrade() -> None:
    for table in [
        "reward_transactions",
        "processing_jobs",
        "tracking_events",
        "user_offers",
        "wallets",
        "milestones",
        "offers",
        "users",
    ]:
        op.drop_table(table)
    for enum in [job_status, processing_status, offer_status, user_role]:
        enum.drop(op.get_bind(), checkfirst=True)
