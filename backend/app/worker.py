import signal
import time

import structlog

from app.config import get_settings
from app.database import SessionLocal
from app.services import claim_job, process_job, recover_abandoned_jobs

log = structlog.get_logger()
running = True


def stop(*_: object) -> None:
    global running
    running = False


def run() -> None:
    settings = get_settings()
    signal.signal(signal.SIGTERM, stop)
    signal.signal(signal.SIGINT, stop)
    with SessionLocal() as db:
        count = recover_abandoned_jobs(db, settings)
        log.info("worker_started", recovered=count)
    while running:
        with SessionLocal() as db:
            job_id = claim_job(db)
        if job_id is None:
            time.sleep(1)
            continue
        try:
            with SessionLocal() as db:
                process_job(db, job_id, settings)
            log.info("job_complete", job_id=job_id)
        except Exception as exc:
            log.error("job_failed", job_id=job_id, error=str(exc))
    log.info("worker_stopped")


if __name__ == "__main__":
    run()
