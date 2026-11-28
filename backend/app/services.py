from datetime import UTC, datetime, timedelta

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.config import Settings
from app.models import (
    JobStatus,
    Milestone,
    OfferStatus,
    ProcessingJob,
    ProcessingStatus,
    RewardTransaction,
    TrackingEvent,
    UserOffer,
    Wallet,
)


class PermanentEventError(Exception):
    pass


def enqueue_event(
    db: Session, payload: dict, milestone_id: int | None = None
) -> tuple[TrackingEvent, bool]:
    event = TrackingEvent(
        provider_event_id=payload["event_id"],
        tracking_id=payload["tracking_id"],
        milestone_id=milestone_id,
        payload=payload,
    )
    db.add(event)
    try:
        db.flush()
        db.add(ProcessingJob(tracking_event_id=event.id))
        db.commit()
        db.refresh(event)
        return event, True
    except IntegrityError:
        db.rollback()
        existing = db.scalar(
            select(TrackingEvent).where(TrackingEvent.provider_event_id == payload["event_id"])
        )
        if not existing:
            raise
        return existing, False


def recover_abandoned_jobs(db: Session, settings: Settings) -> int:
    cutoff = datetime.now(UTC) - timedelta(seconds=settings.worker_lock_timeout_seconds)
    jobs = db.scalars(
        select(ProcessingJob)
        .where(ProcessingJob.status == JobStatus.PROCESSING, ProcessingJob.locked_at < cutoff)
        .with_for_update(skip_locked=True)
    ).all()
    for job in jobs:
        job.status = JobStatus.RETRY
        job.next_attempt_at = datetime.now(UTC)
        job.locked_at = None
    db.commit()
    return len(jobs)


def claim_job(db: Session) -> int | None:
    now = datetime.now(UTC)
    job = db.scalar(
        select(ProcessingJob)
        .where(
            ProcessingJob.status.in_([JobStatus.PENDING, JobStatus.RETRY]),
            ProcessingJob.next_attempt_at <= now,
        )
        .order_by(ProcessingJob.id)
        .with_for_update(skip_locked=True)
        .limit(1)
    )
    if not job:
        db.rollback()
        return None
    job.status = JobStatus.PROCESSING
    job.locked_at = now
    job.attempts += 1
    event = db.get(TrackingEvent, job.tracking_event_id)
    if event:
        event.processing_status = ProcessingStatus.PROCESSING
    job_id = job.id
    db.commit()
    return job_id


def process_job(db: Session, job_id: int, settings: Settings) -> None:
    job = db.scalar(select(ProcessingJob).where(ProcessingJob.id == job_id).with_for_update())
    if not job or job.status != JobStatus.PROCESSING:
        return
    event = db.scalar(
        select(TrackingEvent).where(TrackingEvent.id == job.tracking_event_id).with_for_update()
    )
    assert event is not None
    try:
        participation = db.scalar(
            select(UserOffer).where(UserOffer.tracking_id == event.tracking_id).with_for_update()
        )
        if not participation:
            raise PermanentEventError("Unknown tracking ID")
        payload = event.payload
        if participation.offer_id != int(payload["offer_id"]):
            raise PermanentEventError("Offer does not match participation")
        milestone = db.scalar(
            select(Milestone).where(
                Milestone.offer_id == participation.offer_id, Milestone.name == payload["milestone"]
            )
        )
        if not milestone:
            raise PermanentEventError("Unknown milestone")
        event.milestone_id = milestone.id
        existing = db.scalar(
            select(RewardTransaction).where(
                RewardTransaction.user_offer_id == participation.id,
                RewardTransaction.milestone_id == milestone.id,
            )
        )
        if existing:
            event.processing_status = ProcessingStatus.REJECTED
            event.error_message = "Duplicate logical milestone"
        else:
            wallet = db.scalar(
                select(Wallet).where(Wallet.user_id == participation.user_id).with_for_update()
            )
            if not wallet:
                raise RuntimeError("Wallet missing")
            db.add(
                RewardTransaction(
                    user_id=participation.user_id,
                    user_offer_id=participation.id,
                    milestone_id=milestone.id,
                    tracking_event_id=event.id,
                    amount=milestone.reward_coins,
                )
            )
            wallet.balance += milestone.reward_coins
            event.processing_status = ProcessingStatus.PROCESSED
            if milestone.target_level == max(
                item.target_level for item in participation.offer.milestones
            ):
                participation.status = OfferStatus.COMPLETED
                participation.completed_at = datetime.now(UTC)
        event.processed_at = datetime.now(UTC)
        job.status = JobStatus.COMPLETE
        job.locked_at = None
        db.commit()
    except PermanentEventError as exc:
        event.processing_status = ProcessingStatus.REJECTED
        event.error_message = str(exc)
        event.processed_at = datetime.now(UTC)
        job.status = JobStatus.COMPLETE
        job.locked_at = None
        db.commit()
    except IntegrityError:
        db.rollback()
        job = db.get(ProcessingJob, job_id)
        event = db.get(TrackingEvent, job.tracking_event_id) if job else None
        if job and event:
            job.status = JobStatus.COMPLETE
            job.locked_at = None
            event.processing_status = ProcessingStatus.REJECTED
            event.error_message = "Duplicate logical milestone"
            event.processed_at = datetime.now(UTC)
            db.commit()
    except Exception as exc:
        db.rollback()
        job = db.get(ProcessingJob, job_id)
        event = db.get(TrackingEvent, job.tracking_event_id) if job else None
        if not job or not event:
            raise
        event.error_message = "Transient processing failure"
        job.locked_at = None
        if job.attempts >= settings.max_job_attempts:
            job.status = JobStatus.DEAD
            event.processing_status = ProcessingStatus.FAILED
            event.processed_at = datetime.now(UTC)
        else:
            job.status = JobStatus.RETRY
            job.next_attempt_at = datetime.now(UTC) + timedelta(seconds=min(2**job.attempts, 60))
            event.processing_status = ProcessingStatus.PENDING
        db.commit()
        raise exc


def overview(db: Session) -> dict[str, int]:
    from app.models import Offer, User

    return {
        "users": db.scalar(select(func.count()).select_from(User)) or 0,
        "offers": db.scalar(select(func.count()).select_from(Offer)) or 0,
        "accepted_events": db.scalar(
            select(func.count())
            .select_from(TrackingEvent)
            .where(TrackingEvent.processing_status == ProcessingStatus.PROCESSED)
        )
        or 0,
        "rejected_events": db.scalar(
            select(func.count())
            .select_from(TrackingEvent)
            .where(
                TrackingEvent.processing_status.in_(
                    [ProcessingStatus.REJECTED, ProcessingStatus.FAILED]
                )
            )
        )
        or 0,
        "coins_distributed": db.scalar(select(func.coalesce(func.sum(RewardTransaction.amount), 0)))
        or 0,
    }
