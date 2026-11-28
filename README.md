# RewardFlow

RewardFlow is a full-stack offer and virtual reward platform. Users start challenges, answer milestone questions, track their progress, and receive coins after the background worker verifies each completion.

> **Live production app:** [https://rewardflow.duckdns.org](https://rewardflow.duckdns.org)
>
> **API documentation:** [https://rewardflow.duckdns.org/api/docs](https://rewardflow.duckdns.org/api/docs)

The project demonstrates secure authentication, durable event processing, idempotent rewards, a concurrency-safe wallet ledger, and a production Docker deployment on AWS EC2. Coins are virtual and have no cash value.

## Screenshots

### Landing page

![RewardFlow landing page](docs/screenshots/landing.png)

### Progress overview

![RewardFlow user dashboard](docs/screenshots/dashboard.png)

### Offer catalog

![RewardFlow offer catalog](docs/screenshots/offers.png)

### Interactive challenge

![RewardFlow interactive challenge](docs/screenshots/challenge.png)

## Key features

- Browse offers and complete interactive milestone questions.
- Track challenge progress with **View offer**, **Continue**, and **Completed** states.
- Credit rewards exactly once through a durable background worker and wallet ledger.
- Secure accounts with Argon2 passwords, HttpOnly JWT cookies, CSRF protection, and role checks.
- Run locally or in production with Docker Compose, PostgreSQL, and Caddy HTTPS.

## Technology stack

| Layer | Technology |
|---|---|
| Frontend | React 19, TypeScript, Vite, Tailwind CSS, TanStack Query |
| API | FastAPI, Pydantic, SQLAlchemy, Alembic |
| Data | PostgreSQL 17 |
| Background processing | PostgreSQL-backed durable queue and Python worker |
| Authentication | Argon2 passwords, JWT HttpOnly cookies, CSRF protection |
| Infrastructure | Docker Compose, Caddy, AWS EC2, GitHub Actions |

## Architecture

```mermaid
flowchart LR
  B[Browser] -->|HTTPS| C[Caddy]
  C --> F[React frontend]
  C --> A[FastAPI API]
  A --> P[(PostgreSQL)]
  W[Reward worker] --> P
  G[Mock provider] -->|signed webhook| C
```

The browser talks to React and FastAPI through Caddy. FastAPI stores application data and jobs in PostgreSQL, while the worker processes completion events and credits wallets.

## Quick start with Docker

You need Docker Engine with Docker Compose v2.

```bash
cp .env.example .env
# PowerShell: Copy-Item .env.example .env

# Replace the placeholder secrets in .env before continuing.
docker compose up -d --build
docker compose exec backend python -m app.seed
```

Open [http://localhost](http://localhost). Swagger is available at [http://localhost/api/docs](http://localhost/api/docs).

The normal demo flow is:

1. Register an account.
2. Open **Explore** and select an offer.
3. Start the challenge and answer the unlocked question.
4. Watch the progress card and wallet update after the reward is processed.

To stop the application without deleting data:

```bash
docker compose down
```

Keep secrets in `.env` and never commit that file. PostgreSQL stays on the internal Docker network and is not exposed publicly.

## Testing

```bash
cd backend
ruff check .
pytest

cd ../frontend
npm run lint
npm test
npm run build
```

Database integration tests require PostgreSQL and a configured `TEST_DATABASE_URL`.

## Production deployment

RewardFlow runs on AWS EC2 in Frankfurt (`eu-central-1`) using Docker Compose, PostgreSQL, and Caddy.

| Item | Production configuration |
|---|---|
| Website | [https://rewardflow.duckdns.org](https://rewardflow.duckdns.org) |
| Server | Ubuntu 26.04 LTS on AWS EC2 `t3.small` |
| HTTPS | Caddy with automatic TLS and HTTP-to-HTTPS redirect |
| Data | PostgreSQL 17 with a persistent Docker volume |

Caddy routes `/api/*` to FastAPI and other requests to React. PostgreSQL and backend ports are not publicly exposed.

## Documentation

- [Architecture](docs/ARCHITECTURE.md)
- [Database design](docs/DATABASE.md)
- [Event processing](docs/EVENT_PROCESSING.md)
- [Deployment guide](docs/DEPLOYMENT.md)
- [Demo and interview guide](docs/INTERVIEW_GUIDE.md)

