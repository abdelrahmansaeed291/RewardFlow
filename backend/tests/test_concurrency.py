from concurrent.futures import ThreadPoolExecutor

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import (
    JobStatus,
    Milestone,
    Offer,
    ProcessingJob,
    RewardTransaction,
    TrackingEvent,
    User,
    UserOffer,
    Wallet,
)
from app.services import enqueue_event, process_job


def setup_participation(db: Session) -> tuple[UserOffer, Milestone]:
    user = User(email="concurrent@example.com", password_hash="irrelevant")
    offer = Offer(
        title="Concurrent Puzzle",
        description="A concurrency test offer with sufficient detail",
        category="Puzzle",
    )
    db.add_all([user, offer])
    db.flush()
    milestone = Milestone(offer_id=offer.id, name="level_5", target_level=5, reward_coins=150)
    db.add_all([Wallet(user_id=user.id, balance=0), milestone])
    db.flush()
    participation = UserOffer(user_id=user.id, offer_id=offer.id, tracking_id="trk_concurrent")
    db.add(participation)
    db.commit()
    return participation, milestone


def test_same_provider_event_received_concurrently_is_stored_once(db: Session, test_engine) -> None:
    participation, milestone = setup_participation(db)
    payload = {
        "event_id": "evt_same_five_times",
        "tracking_id": participation.tracking_id,
        "offer_id": participation.offer_id,
        "milestone": milestone.name,
        "timestamp": "2026-11-28T12:00:00Z",
    }

    def receive(_: int) -> bool:
        with Session(test_engine) as session:
            _, created = enqueue_event(session, payload, milestone.id)
            return created

    with ThreadPoolExecutor(max_workers=5) as pool:
        created = list(pool.map(receive, range(5)))

    assert created.count(True) == 1
    assert db.scalar(select(func.count()).select_from(TrackingEvent)) == 1
    assert db.scalar(select(func.count()).select_from(ProcessingJob)) == 1


def test_two_workers_cannot_credit_same_logical_milestone(
    db: Session, test_engine, settings
) -> None:
    participation, milestone = setup_participation(db)
    job_ids: list[int] = []
    for event_id in ("evt_worker_a", "evt_worker_b"):
        event, _ = enqueue_event(
            db,
            {
                "event_id": event_id,
                "tracking_id": participation.tracking_id,
                "offer_id": participation.offer_id,
                "milestone": milestone.name,
                "timestamp": "2026-11-28T12:00:00Z",
            },
            milestone.id,
        )
        job = db.scalar(select(ProcessingJob).where(ProcessingJob.tracking_event_id == event.id))
        assert job is not None
        job.status = JobStatus.PROCESSING
        job.attempts = 1
        job_ids.append(job.id)
        db.commit()

    def work(job_id: int) -> None:
        with Session(test_engine) as session:
            process_job(session, job_id, settings)

    with ThreadPoolExecutor(max_workers=2) as pool:
        list(pool.map(work, job_ids))

    db.expire_all()
    wallet = db.scalar(select(Wallet).where(Wallet.user_id == participation.user_id))
    assert wallet is not None
    assert wallet.balance == 150
    assert db.scalar(select(func.count()).select_from(RewardTransaction)) == 1
