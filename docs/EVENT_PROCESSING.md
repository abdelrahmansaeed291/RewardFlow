# Event processing

```mermaid
sequenceDiagram
  participant P as Mock provider
  participant A as FastAPI
  participant D as PostgreSQL
  participant W as Worker
  participant U as Browser
  P->>A: signed raw completion payload
  A->>A: size, timestamp, rate, HMAC, schema checks
  A->>D: insert event + job (one transaction)
  A-->>P: 202 accepted / duplicate
  W->>D: SELECT job FOR UPDATE SKIP LOCKED
  W->>D: mark claimed and commit
  W->>D: lock participation/event/wallet
  W->>D: insert ledger + increment wallet + finish event/job
  U->>A: fetch wallet and history
  A-->>U: verified balance and evidence
```

Exact duplicate event IDs hit the event uniqueness constraint and return `duplicate: true`. Different IDs for one milestone are stored for audit; the first worker transaction creates the reward and later ones become rejected. Concurrent workers serialize on the participation row and ultimately on the ledger uniqueness constraint. No Python-only check is trusted.

A claim is short: the worker marks `processing`, records `locked_at`, and commits before domain work. Startup recovers locks older than the configured timeout. Transient failures use bounded exponential backoff; after five attempts the job becomes `dead` and event `failed`. Permanent domain failures (unknown tracking ID, mismatched offer, unknown milestone) become rejected without retry.

Out-of-order valid milestones are accepted independently because each milestone is an idempotent achievement. If a provider requires sequential progression, add a per-offer prerequisite relation and validate it inside the same participation lock.

