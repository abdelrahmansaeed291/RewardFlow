# Database

```mermaid
erDiagram
  USERS ||--|| WALLETS : owns
  USERS ||--o{ USER_OFFERS : starts
  OFFERS ||--o{ MILESTONES : defines
  OFFERS ||--o{ USER_OFFERS : enrolled
  USER_OFFERS ||--o{ REWARD_TRANSACTIONS : earns
  MILESTONES ||--o{ REWARD_TRANSACTIONS : awards
  TRACKING_EVENTS ||--|| PROCESSING_JOBS : queues
  TRACKING_EVENTS ||--o| REWARD_TRANSACTIONS : proves
```

Coins are integers. `provider_event_id` is unique, so exact provider retries collapse at ingestion. `(user_offer_id, milestone_id)` is unique, so different provider event IDs cannot credit the same logical milestone twice. `tracking_event_id` is unique in both jobs and reward transactions. Wallet balance and the immutable ledger entry change in the same database transaction under a wallet row lock.

Useful claim indexes cover `(processing_jobs.status, next_attempt_at)` and event audit queries cover `(processing_status, received_at)`. All foreign keys represent ownership or evidence chains. Migrations live under `backend/alembic/versions`; application startup never calls `create_all`.

