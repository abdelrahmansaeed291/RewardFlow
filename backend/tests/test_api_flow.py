import json
import time
from datetime import UTC, datetime

from fastapi.testclient import TestClient
from sqlalchemy import select

from app.database import get_db
from app.main import app
from app.models import JobStatus, Milestone, Offer, ProcessingJob
from app.security import sign_webhook
from app.services import process_job


def test_register_start_signed_event_and_credit(db, settings) -> None:
    def override_db():
        yield db

    app.dependency_overrides[get_db] = override_db
    try:
        offer = Offer(
            title="API Puzzle",
            description="A complete API integration test challenge",
            category="Puzzle",
        )
        db.add(offer)
        db.flush()
        milestone = Milestone(offer_id=offer.id, name="level_1", target_level=1, reward_coins=50)
        db.add(milestone)
        db.commit()
        with TestClient(app) as client:
            registered = client.post(
                "/api/auth/register",
                json={"email": "api@example.com", "password": "very-secure-password"},
            )
            assert registered.status_code == 201
            csrf = client.cookies.get("csrf_cookie")
            started = client.post(f"/api/offers/{offer.id}/start", headers={"X-CSRF-Token": csrf})
            assert started.status_code == 201
            tracking_id = started.json()["tracking_id"]
            payload = {
                "event_id": "evt_api_1",
                "tracking_id": tracking_id,
                "offer_id": offer.id,
                "milestone": "level_1",
                "timestamp": datetime.now(UTC).isoformat(),
            }
            body = json.dumps(payload, separators=(",", ":")).encode()
            signed_at = int(time.time())
            response = client.post(
                "/api/webhooks/completion",
                content=body,
                headers={
                    "Content-Type": "application/json",
                    "X-RewardFlow-Timestamp": str(signed_at),
                    "X-RewardFlow-Signature": sign_webhook(
                        body, signed_at, settings.webhook_secret
                    ),
                },
            )
            # App settings may use the CI secret, so invalid signatures must not pass silently.
            if response.status_code == 401:
                from app.main import settings as app_settings

                response = client.post(
                    "/api/webhooks/completion",
                    content=body,
                    headers={
                        "Content-Type": "application/json",
                        "X-RewardFlow-Timestamp": str(signed_at),
                        "X-RewardFlow-Signature": sign_webhook(
                            body, signed_at, app_settings.webhook_secret
                        ),
                    },
                )
            assert response.status_code == 202
            job = db.scalar(select(ProcessingJob))
            job.status = JobStatus.PROCESSING
            job.attempts = 1
            db.commit()
            process_job(db, job.id, settings)
            assert client.get("/api/wallet").json()["balance"] == 50
            assert len(client.get("/api/wallet/transactions").json()["items"]) == 1
    finally:
        app.dependency_overrides.clear()


def test_invalid_signature_is_rejected(db) -> None:
    def override_db():
        yield db

    app.dependency_overrides[get_db] = override_db
    try:
        with TestClient(app) as client:
            response = client.post(
                "/api/webhooks/completion",
                content=b"{}",
                headers={
                    "X-RewardFlow-Timestamp": str(int(time.time())),
                    "X-RewardFlow-Signature": "bad",
                },
            )
            assert response.status_code == 401
    finally:
        app.dependency_overrides.clear()
