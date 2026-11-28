from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.database import get_db
from app.dependencies import current_user, verify_csrf
from app.models import (
    ChallengeAttempt,
    ChallengeQuestion,
    Milestone,
    Offer,
    RewardTransaction,
    User,
    UserOffer,
)
from app.schemas import (
    ChallengeAnswer,
    ChallengeAnswerResult,
    ChallengeOut,
    OfferOut,
    UserOfferOut,
)
from app.services import enqueue_event

router = APIRouter(tags=["offers"])


@router.get("/offers", response_model=list[OfferOut])
def list_offers(
    category: str | None = None,
    q: str | None = Query(default=None, max_length=100),
    db: Session = Depends(get_db),
) -> list[Offer]:
    statement = (
        select(Offer)
        .where(Offer.is_active.is_(True))
        .options(selectinload(Offer.milestones))
        .order_by(Offer.created_at.desc())
    )
    if category:
        statement = statement.where(Offer.category == category)
    if q:
        statement = statement.where(Offer.title.ilike(f"%{q}%"))
    return list(db.scalars(statement).unique())


@router.get("/offers/{offer_id}", response_model=OfferOut)
def get_offer(offer_id: int, db: Session = Depends(get_db)) -> Offer:
    offer = db.scalar(
        select(Offer)
        .where(Offer.id == offer_id, Offer.is_active.is_(True))
        .options(selectinload(Offer.milestones))
    )
    if not offer:
        raise HTTPException(status_code=404, detail="Offer not found")
    return offer


@router.post(
    "/offers/{offer_id}/start",
    response_model=UserOfferOut,
    status_code=201,
    dependencies=[Depends(verify_csrf)],
)
def start_offer(
    offer_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)
) -> dict:
    offer = db.scalar(
        select(Offer)
        .where(Offer.id == offer_id, Offer.is_active.is_(True))
        .options(selectinload(Offer.milestones))
    )
    if not offer:
        raise HTTPException(status_code=404, detail="Offer not found")
    participation = UserOffer(user_id=user.id, offer_id=offer.id)
    db.add(participation)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        existing = db.scalar(
            select(UserOffer).where(UserOffer.user_id == user.id, UserOffer.offer_id == offer.id)
        )
        if not existing:
            raise
        participation = existing
    db.refresh(participation)
    return serialize_user_offer(participation, offer, db)


def serialize_user_offer(item: UserOffer, offer: Offer, db: Session) -> dict:
    rewards = list(
        db.scalars(select(RewardTransaction).where(RewardTransaction.user_offer_id == item.id))
    )
    return {
        "id": item.id,
        "tracking_id": item.tracking_id,
        "status": item.status.value,
        "started_at": item.started_at,
        "offer": offer,
        "earned_milestone_ids": [r.milestone_id for r in rewards],
        "earned_coins": sum(r.amount for r in rewards),
    }


@router.get("/users/me/offers", response_model=list[UserOfferOut])
def my_offers(user: User = Depends(current_user), db: Session = Depends(get_db)) -> list[dict]:
    items = list(
        db.scalars(
            select(UserOffer)
            .where(UserOffer.user_id == user.id)
            .options(selectinload(UserOffer.offer).selectinload(Offer.milestones))
            .order_by(UserOffer.started_at.desc())
        )
    )
    return [serialize_user_offer(item, item.offer, db) for item in items]


@router.get("/users/me/offers/{participation_id}", response_model=UserOfferOut)
def my_offer(
    participation_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)
) -> dict:
    item = db.scalar(
        select(UserOffer)
        .where(UserOffer.id == participation_id, UserOffer.user_id == user.id)
        .options(selectinload(UserOffer.offer).selectinload(Offer.milestones))
    )
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Participation not found")
    return serialize_user_offer(item, item.offer, db)


def load_participation(participation_id: int, user_id: int, db: Session) -> UserOffer:
    item = db.scalar(
        select(UserOffer)
        .where(UserOffer.id == participation_id, UserOffer.user_id == user_id)
        .options(
            selectinload(UserOffer.offer)
            .selectinload(Offer.milestones)
            .selectinload(Milestone.question)
        )
    )
    if not item:
        raise HTTPException(status_code=404, detail="Participation not found")
    return item


def serialize_challenge(item: UserOffer, db: Session) -> dict:
    rewards = list(
        db.scalars(select(RewardTransaction).where(RewardTransaction.user_offer_id == item.id))
    )
    earned_ids = {reward.milestone_id for reward in rewards}
    first_unearned = next(
        (milestone.id for milestone in item.offer.milestones if milestone.id not in earned_ids),
        None,
    )
    attempt_counts = dict(
        db.execute(
            select(ChallengeAttempt.question_id, func.count(ChallengeAttempt.id))
            .where(ChallengeAttempt.user_offer_id == item.id)
            .group_by(ChallengeAttempt.question_id)
        ).all()
    )
    stages = []
    for milestone in item.offer.milestones:
        question = milestone.question
        stages.append(
            {
                "milestone_id": milestone.id,
                "name": milestone.name,
                "reward_coins": milestone.reward_coins,
                "prompt": question.prompt if question else None,
                "options": question.options if question else [],
                "earned": milestone.id in earned_ids,
                "unlocked": milestone.id == first_unearned,
                "attempts": attempt_counts.get(question.id, 0) if question else 0,
            }
        )
    return {
        "participation_id": item.id,
        "offer_title": item.offer.title,
        "earned_coins": sum(reward.amount for reward in rewards),
        "total_coins": sum(milestone.reward_coins for milestone in item.offer.milestones),
        "completed": first_unearned is None,
        "stages": stages,
    }


@router.get("/users/me/offers/{participation_id}/challenge", response_model=ChallengeOut)
def get_challenge(
    participation_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)
) -> dict:
    return serialize_challenge(load_participation(participation_id, user.id, db), db)


@router.post(
    "/users/me/offers/{participation_id}/challenge/{milestone_id}/submit",
    response_model=ChallengeAnswerResult,
    dependencies=[Depends(verify_csrf)],
)
def submit_challenge_answer(
    participation_id: int,
    milestone_id: int,
    data: ChallengeAnswer,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
) -> dict:
    item = load_participation(participation_id, user.id, db)
    milestone = next((value for value in item.offer.milestones if value.id == milestone_id), None)
    if not milestone:
        raise HTTPException(status_code=404, detail="Milestone not found for this offer")
    earned_ids = set(
        db.scalars(
            select(RewardTransaction.milestone_id).where(RewardTransaction.user_offer_id == item.id)
        )
    )
    if milestone.id in earned_ids:
        return {
            "correct": True,
            "status": "already_earned",
            "message": "This milestone reward is already in your wallet.",
            "reward_coins": milestone.reward_coins,
        }
    first_unearned = next(
        (value for value in item.offer.milestones if value.id not in earned_ids), None
    )
    if not first_unearned or first_unearned.id != milestone.id:
        raise HTTPException(status_code=409, detail="Complete the earlier milestone first")
    question: ChallengeQuestion | None = milestone.question
    if not question:
        raise HTTPException(status_code=404, detail="Challenge question is not configured")
    if data.selected_option >= len(question.options):
        raise HTTPException(status_code=422, detail="Selected option does not exist")
    correct = data.selected_option == question.correct_option
    db.add(
        ChallengeAttempt(
            user_offer_id=item.id,
            question_id=question.id,
            selected_option=data.selected_option,
            is_correct=correct,
        )
    )
    if not correct:
        db.commit()
        return {
            "correct": False,
            "status": "incorrect",
            "message": "Not quite. Try another answer—the milestone is still available.",
        }
    event_id = f"challenge_{item.id}_{milestone.id}"
    _, created = enqueue_event(
        db,
        {
            "event_id": event_id,
            "tracking_id": item.tracking_id,
            "offer_id": item.offer_id,
            "milestone": milestone.name,
            "timestamp": datetime.now(UTC).isoformat(),
            "source": "interactive_challenge",
        },
        milestone.id,
    )
    return {
        "correct": True,
        "status": "queued" if created else "already_queued",
        "message": f"Correct! {milestone.reward_coins} coins are being verified.",
        "event_id": event_id,
        "reward_coins": milestone.reward_coins,
    }
