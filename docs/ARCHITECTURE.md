# Architecture

RewardFlow is a modular monolith plus one worker. This keeps transactions and business rules easy to reason about while retaining clean scaling boundaries.

```mermaid
flowchart TB
  subgraph Edge
    C[Caddy: TLS, headers, routing]
  end
  subgraph App
    UI[React SPA]
    API[FastAPI]
    AUTH[Authentication]
    OFF[Offers]
    TRACK[Tracking]
    REW[Rewards and wallet]
    ADM[Administration]
    WRK[Background worker]
  end
  DB[(PostgreSQL)]
  C --> UI
  C --> API
  API --> AUTH & OFF & TRACK & REW & ADM
  AUTH & OFF & TRACK & REW & ADM --> DB
  WRK --> DB
```

## Boundaries

- Routers validate HTTP input and express status codes.
- Pydantic schemas define public contracts; clients never submit reward amounts.
- Service functions own queue claiming and the reward transaction.
- SQLAlchemy models encode relationships and uniqueness; Alembic is the only production schema mechanism.
- FastAPI dependencies provide DB sessions, configuration, current user, admin authorization, and CSRF checks.
- The worker is independently deployable but shares domain models and services.

## Security

Passwords use Argon2id. The browser receives a short-lived JWT in an HttpOnly, SameSite cookie plus a readable random CSRF cookie that must match the mutation header. In production `COOKIE_SECURE=true`. Provider calls use a separate HMAC secret and sign `timestamp + "." + raw_body`. Admin-only simulation runs server-side and exposes no provider secret.

## Scaling

API and worker containers can scale independently. Multiple workers safely compete via `SKIP LOCKED`. The database constraint remains authoritative even if messages repeat or workers race. API instances require a shared rate limiter before horizontal production scale. Read replicas may serve catalog/analytics, but wallet and reward writes stay on the primary.

