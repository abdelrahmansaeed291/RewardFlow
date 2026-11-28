# Interview guide

## Five-minute demo

1. Open the landing page and sign in as a demo user.
2. Explore offers and start **Puzzle Adventure**; copy its tracking ID.
3. Sign in as the separately created admin and open the operations console.
4. Simulate `level_5` using that tracking ID. Refresh/poll to show the accepted event.
5. Show worker JSON logs, then the user's wallet increasing by 150 and its ledger row.
6. Repeat with the same event ID; show the duplicate response and unchanged wallet.
7. Submit a different event ID for `level_5`; show an auditable rejected event and still one transaction.
8. Open `/api/docs`, the CI run, and the event-processing diagram.

## Decisions to explain

**Why FastAPI?** Typed request contracts, dependency injection, async-capable HTTP handling, and generated OpenAPI make security and the demo easy to inspect. The persistence path is intentionally synchronous because the work is transaction-heavy and worker concurrency is process-level.

**Why PostgreSQL?** It is both the relational source of truth and a sufficient first durable queue. Row locks, `SKIP LOCKED`, constraints, and transaction isolation solve the important race conditions without an extra broker.

**Why a modular monolith?** Offers, tracking, rewards, and wallets share transactional invariants. Keeping them together reduces distributed failure modes while module boundaries preserve a later extraction path.

**How are duplicate rewards prevented?** Three layers: unique provider event ID, unique event-to-job relationship, and the authoritative unique `(user_offer_id, milestone_id)` ledger constraint. The last layer handles different event IDs and concurrency. Wallet mutation and ledger insertion share one transaction.

**How are worker races handled?** Workers claim different jobs with `FOR UPDATE SKIP LOCKED`, commit claims quickly, and later lock the participation and wallet rows during reward processing. A crash leaves a timestamped claim that another worker recovers. Retries remain safe because the ledger is idempotent.

**How does it scale?** Add stateless API replicas and worker replicas first. Partition large event/ledger tables, add read replicas for reporting, and introduce shared rate limiting. At much larger scale, use SQS/Kafka for delivery while retaining PostgreSQL as the wallet ledger authority and an outbox for downstream events.

**How do Docker and EC2 fit?** Images make the UI, API, and worker repeatable. Compose is a cost-conscious single-host orchestrator. Caddy owns TLS. ECR stores immutable artifacts, GitHub authenticates with OIDC, and SSM deploys without public SSH.

**What changes for production scale?** Managed PostgreSQL with PITR and Multi-AZ, centralized secrets, key rotation, refresh/revocation sessions, shared rate limiting/WAF, OpenTelemetry, alerts/SLOs, outbox-driven events, data retention/partitioning, provider-specific replay protection, and staged multi-instance deployment.

