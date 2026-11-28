import json
import time
from collections import defaultdict, deque
from datetime import UTC, datetime
from threading import Lock

from fastapi import APIRouter, Depends, Header, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import Settings, get_settings
from app.database import get_db
from app.models import Milestone, UserOffer
from app.schemas import WebhookEvent
from app.security import verify_webhook
from app.services import enqueue_event

router = APIRouter(prefix="/webhooks", tags=["tracking"])
_requests: dict[str, deque[float]] = defaultdict(deque)
_lock = Lock()


def enforce_rate_limit(key: str, limit: int) -> None:
    now = time.monotonic()
    with _lock:
        window = _requests[key]
        while window and window[0] < now - 60:
            window.popleft()
        if len(window) >= limit:
            raise HTTPException(status_code=429, detail="Webhook rate limit exceeded")
        window.append(now)


@router.post("/completion", status_code=status.HTTP_202_ACCEPTED)
async def completion(
    request: Request,
    x_rewardflow_timestamp: str = Header(),
    x_rewardflow_signature: str = Header(),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> dict:
    body = await request.body()
    if len(body) > settings.webhook_max_bytes:
        raise HTTPException(status_code=413, detail="Payload too large")
    enforce_rate_limit(
        request.client.host if request.client else "unknown", settings.webhook_rate_limit_per_minute
    )
    try:
        signed_at = int(x_rewardflow_timestamp)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="Invalid signature timestamp") from exc
    if abs(int(datetime.now(UTC).timestamp()) - signed_at) > settings.webhook_max_age_seconds:
        raise HTTPException(status_code=401, detail="Stale webhook")
    if not verify_webhook(body, signed_at, x_rewardflow_signature, settings.webhook_secret):
        raise HTTPException(status_code=401, detail="Invalid webhook signature")
    try:
        event = WebhookEvent.model_validate(json.loads(body))
    except Exception as exc:
        raise HTTPException(status_code=422, detail="Malformed event") from exc
    if event.timestamp.tzinfo is None:
        raise HTTPException(status_code=422, detail="Event timestamp must include a timezone")
    if (
        abs((datetime.now(UTC) - event.timestamp).total_seconds())
        > settings.webhook_max_age_seconds
    ):
        raise HTTPException(status_code=422, detail="Event timestamp is stale")
    participation = db.scalar(select(UserOffer).where(UserOffer.tracking_id == event.tracking_id))
    milestone = None
    if participation and participation.offer_id == event.offer_id:
        milestone = db.scalar(
            select(Milestone).where(
                Milestone.offer_id == event.offer_id, Milestone.name == event.milestone
            )
        )
    stored, created = enqueue_event(
        db, event.model_dump(mode="json"), milestone.id if milestone else None
    )
    return {"event_id": stored.provider_event_id, "accepted": created, "duplicate": not created}
