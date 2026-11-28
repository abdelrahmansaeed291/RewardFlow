from sqlalchemy import select

from app.models import (
    JobStatus,
    Milestone,
    Offer,
    ProcessingJob,
    ProcessingStatus,
    RewardTransaction,
    TrackingEvent,
    User,
    UserOffer,
    Wallet,
)
from app.services import enqueue_event, process_job


def test_duplicate_milestone_only_credits_once(db, settings) -> None:
    user = User(email="reward@example.com", password_hash="irrelevant")
    offer = Offer(
        title="Integration Puzzle",
        description="A sufficiently descriptive test offer",
        category="Puzzle",
    )
    db.add_all([user, offer])
    db.flush()
    wallet = Wallet(user_id=user.id, balance=0)
    milestone = Milestone(offer_id=offer.id, name="level_5", target_level=5, reward_coins=150)
    db.add_all([wallet, milestone])
    db.flush()
    participation = UserOffer(user_id=user.id, offer_id=offer.id, tracking_id="trk_integration")
    db.add(participation)
    db.commit()
    for event_id in ["evt_a", "evt_b"]:
        event, _ = enqueue_event(
            db,
            {
                "event_id": event_id,
                "tracking_id": participation.tracking_id,
                "offer_id": offer.id,
                "milestone": "level_5",
                "timestamp": "2026-11-28T12:00:00Z",
            },
            milestone.id,
        )
        job = db.scalar(select(ProcessingJob).where(ProcessingJob.tracking_event_id == event.id))
        job.status = JobStatus.PROCESSING
        job.attempts = 1
        db.commit()
        process_job(db, job.id, settings)
    db.refresh(wallet)
    assert wallet.balance == 150
    assert len(list(db.scalars(select(RewardTransaction)))) == 1
    rejected = db.scalar(select(TrackingEvent).where(TrackingEvent.provider_event_id == "evt_b"))
    assert rejected.processing_status == ProcessingStatus.REJECTED


def test_transient_failure_retries_then_credits(db, settings) -> None:
    user = User(email="retry@example.com", password_hash="irrelevant")
    offer = Offer(
        title="Retry Puzzle",
        description="A sufficiently descriptive retry test offer",
        category="Puzzle",
    )
    db.add_all([user, offer])
    db.flush()
    milestone = Milestone(offer_id=offer.id, name="level_1", target_level=1, reward_coins=50)
    db.add(milestone)
    db.flush()
    participation = UserOffer(user_id=user.id, offer_id=offer.id, tracking_id="trk_retry")
    db.add(participation)
    db.commit()
    event, _ = enqueue_event(
        db,
        {
            "event_id": "evt_retry",
            "tracking_id": participation.tracking_id,
            "offer_id": offer.id,
            "milestone": milestone.name,
            "timestamp": "2026-11-28T12:00:00Z",
        },
        milestone.id,
    )
    job = db.scalar(select(ProcessingJob).where(ProcessingJob.tracking_event_id == event.id))
    assert job is not None
    job.status = JobStatus.PROCESSING
    job.attempts = 1
    db.commit()
    try:
        process_job(db, job.id, settings)
    except RuntimeError:
        pass
    db.refresh(job)
    assert job.status == JobStatus.RETRY

    db.add(Wallet(user_id=user.id, balance=0))
    job.status = JobStatus.PROCESSING
    db.commit()
    process_job(db, job.id, settings)
    wallet = db.scalar(select(Wallet).where(Wallet.user_id == user.id))
    assert wallet is not None
    assert wallet.balance == 50
