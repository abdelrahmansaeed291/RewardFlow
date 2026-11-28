from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.dependencies import current_user
from app.models import RewardTransaction, User, UserOffer, Wallet

router = APIRouter(prefix="/wallet", tags=["wallet"])


@router.get("")
def wallet(user: User = Depends(current_user), db: Session = Depends(get_db)) -> dict:
    value = db.scalar(select(Wallet).where(Wallet.user_id == user.id))
    return {"balance": value.balance if value else 0}


@router.get("/transactions")
def transactions(
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
) -> dict:
    rows = list(
        db.scalars(
            select(RewardTransaction)
            .where(RewardTransaction.user_id == user.id)
            .options(
                joinedload(RewardTransaction.milestone),
                joinedload(RewardTransaction.user_offer).joinedload(UserOffer.offer),
            )
            .order_by(RewardTransaction.created_at.desc())
            .limit(limit)
            .offset(offset)
        )
    )
    return {
        "items": [
            {
                "id": row.id,
                "amount": row.amount,
                "created_at": row.created_at,
                "milestone": row.milestone.name,
                "offer": row.user_offer.offer.title,
                "status": "credited",
            }
            for row in rows
        ],
        "limit": limit,
        "offset": offset,
    }
