"""Add interactive challenge questions and attempt history."""

import sqlalchemy as sa

from alembic import op

revision = "20261128_0002"
down_revision = "20261128_0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "challenge_questions",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "milestone_id",
            sa.Integer(),
            sa.ForeignKey("milestones.id", ondelete="CASCADE"),
            nullable=False,
            unique=True,
        ),
        sa.Column("prompt", sa.Text(), nullable=False),
        sa.Column("options", sa.JSON(), nullable=False),
        sa.Column("correct_option", sa.Integer(), nullable=False),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.CheckConstraint("correct_option >= 0", name="ck_question_correct_option"),
    )
    op.create_index("ix_challenge_questions_milestone_id", "challenge_questions", ["milestone_id"])
    op.create_table(
        "challenge_attempts",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "user_offer_id",
            sa.Integer(),
            sa.ForeignKey("user_offers.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "question_id",
            sa.Integer(),
            sa.ForeignKey("challenge_questions.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("selected_option", sa.Integer(), nullable=False),
        sa.Column("is_correct", sa.Boolean(), nullable=False),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.CheckConstraint("selected_option >= 0", name="ck_attempt_selected_option"),
    )
    op.create_index("ix_challenge_attempts_user_offer_id", "challenge_attempts", ["user_offer_id"])
    op.create_index("ix_challenge_attempts_question_id", "challenge_attempts", ["question_id"])
    op.create_index(
        "ix_challenge_attempt_participation_question",
        "challenge_attempts",
        ["user_offer_id", "question_id"],
    )


def downgrade() -> None:
    op.drop_table("challenge_attempts")
    op.drop_table("challenge_questions")
