from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.database import get_db
from app.dependencies import current_user, verify_csrf
from app.models import Offer, RewardTransaction, User, UserOffer
from app.schemas import OfferOut, UserOfferOut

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
