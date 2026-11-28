import uuid
from datetime import UTC, datetime

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import admin_user, verify_csrf
from app.models import Milestone, Offer, TrackingEvent, User
from app.schemas import MilestoneCreate, OfferCreate, OfferOut, SimulatorRequest
from app.services import enqueue_event, overview

router = APIRouter(prefix="/admin", tags=["admin"], dependencies=[Depends(admin_user)])


@router.get("/overview")
def admin_overview(db: Session = Depends(get_db)) -> dict:
    return overview(db)


@router.get("/events")
def events(
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
) -> dict:
    rows = list(
        db.scalars(
            select(TrackingEvent)
            .order_by(TrackingEvent.received_at.desc())
            .limit(limit)
            .offset(offset)
        )
    )
    return {
        "items": [
            {
                "id": row.id,
                "event_id": row.provider_event_id,
                "tracking_id": row.tracking_id,
                "milestone": row.payload.get("milestone"),
                "status": row.processing_status.value,
                "error": row.error_message,
                "received_at": row.received_at,
            }
            for row in rows
        ]
    }


@router.post(
    "/offers", response_model=OfferOut, status_code=201, dependencies=[Depends(verify_csrf)]
)
def create_offer(data: OfferCreate, db: Session = Depends(get_db)) -> Offer:
    offer = Offer(**data.model_dump())
    db.add(offer)
    db.commit()
    db.refresh(offer)
    return offer


@router.post("/milestones", status_code=201, dependencies=[Depends(verify_csrf)])
def create_milestone(data: MilestoneCreate, db: Session = Depends(get_db)) -> dict:
    milestone = Milestone(**data.model_dump())
    db.add(milestone)
    db.commit()
    db.refresh(milestone)
    return {"id": milestone.id}


@router.post("/simulator/completion", status_code=202, dependencies=[Depends(verify_csrf)])
def simulate(
    data: SimulatorRequest, _: User = Depends(admin_user), db: Session = Depends(get_db)
) -> dict:
    from app.models import UserOffer

    participation = db.scalar(select(UserOffer).where(UserOffer.tracking_id == data.tracking_id))
    payload = {
        "event_id": data.event_id or f"sim_{uuid.uuid4().hex}",
        "tracking_id": data.tracking_id,
        "offer_id": participation.offer_id if participation else 0,
        "milestone": data.milestone,
        "timestamp": datetime.now(UTC).isoformat(),
    }
    milestone = (
        db.scalar(
            select(Milestone).where(
                Milestone.offer_id == payload["offer_id"], Milestone.name == data.milestone
            )
        )
        if participation
        else None
    )
    event, created = enqueue_event(db, payload, milestone.id if milestone else None)
    return {"event_id": event.provider_event_id, "accepted": created, "duplicate": not created}
