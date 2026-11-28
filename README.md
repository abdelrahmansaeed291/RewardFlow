# RewardFlow

RewardFlow is a full-stack virtual reward platform built as an interview-ready demonstration of secure event ingestion, durable background processing, and concurrency-safe wallet updates. Users discover offers, track milestone progress, and receive virtual coins. Administrators manage the catalog, inspect provider events, and run a protected simulator. There are no payments and coins have no cash value.

## Highlights

- Responsive React 19 + TypeScript dashboard with Tailwind, React Router, TanStack Query, Axios, and Lucide.
- Interactive questions for every seeded offer, with sequential milestone unlocking and automatic wallet credit after a correct answer.
- FastAPI modular monolith with typed schemas, OpenAPI, Argon2 passwords, short-lived HttpOnly JWT cookies, CSRF protection, CORS, and role checks.
- PostgreSQL durable queue claimed through `FOR UPDATE SKIP LOCKED`, abandoned-lock recovery, bounded exponential retries, and dead-letter state.
- Exactly-once milestone credit enforced by `UNIQUE (user_offer_id, milestone_id)`; wallet and ledger update together in one transaction.
- Raw-body HMAC-SHA256 provider verification, constant-time comparison, timestamp tolerance, size limit, and in-process rate limiting.
- Production Docker Compose, non-root images, Caddy TLS, GitHub Actions CI, ECR/SSM deployment workflow, seed/admin/demo tools.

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

The API is a modular monolith: routers are the transport layer, services own reward and queue rules, SQLAlchemy models/repositories own persistence, and dependency injection supplies identity/configuration/sessions. The worker uses the same domain code in a separate process. See [Architecture](docs/ARCHITECTURE.md), [Database](docs/DATABASE.md), and [Event processing](docs/EVENT_PROCESSING.md).

## Quick start with Docker

Requirements: Docker Engine with Compose v2 and ports 80/443 available.

```bash
cp .env.example .env
# Replace every placeholder secret in .env. DATABASE_URL must use the same DB password.
docker compose build
docker compose up -d
docker compose run --rm backend python -m app.seed
docker compose run --rm backend python -m app.create_admin
```

Open `http://localhost`; API documentation is at `http://localhost/api/docs`. `postgres` is isolated on the internal data network and has no public port. For source-mounted development:

```bash
docker compose -f compose.yml -f compose.dev.yml up --build
```

The Vite UI is then available at `http://localhost:5173`, with API proxying to port 8000.

## Local development without containers

Use Python 3.12+, Node 22+, and a real PostgreSQL 17 database.

```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate
pip install -e ".[dev]"
alembic upgrade head
python -m app.seed
uvicorn app.main:app --reload

cd ../frontend
npm install
npm run dev
```

In a second backend shell run `python -m app.worker`. Copy `.env.example` to `.env`, adjust `DATABASE_URL` to `localhost`, and set long independent secrets.

## Testing

Unit tests run without external services; database flow/concurrency tests require PostgreSQL and never substitute SQLite.

```bash
cd backend
ruff check .
pytest
# Full DB suite:
set TEST_DATABASE_URL=postgresql+psycopg://rewardflow:password@localhost/rewardflow_test
pytest --cov=app

cd ../frontend
npm run lint
npm test
npm run build
```

CI provisions PostgreSQL, migrates it, runs both suites/builds, and builds both container images.

## Provider and duplicate demo

Start an offer and copy its tracking ID from **My offers**. The mock provider signs the exact raw JSON body; reward values are never accepted from it.

```bash
set WEBHOOK_SECRET=the-same-secret-as-the-server
python scripts/mock_provider.py trk_... 1 level_5
python scripts/demo_duplicate.py trk_... 1 level_5
```

The second script sends one event ID five times concurrently. One event/job is persisted. Sending different event IDs for the same milestone creates auditable rejected events, while the ledger constraint still permits only one credit.

## API overview

| Area | Endpoints |
|---|---|
| Auth | `POST /api/auth/register`, `POST /login`, `POST /logout`, `GET /me` |
| Offers | `GET /api/offers`, `GET /api/offers/{id}`, `POST /api/offers/{id}/start` |
| Progress | `GET /api/users/me/offers`, `GET /api/users/me/offers/{id}`, `GET /api/users/me/offers/{id}/challenge`, `POST /api/users/me/offers/{id}/challenge/{milestone_id}/submit` |
| Wallet | `GET /api/wallet`, `GET /api/wallet/transactions` |
| Provider | `POST /api/webhooks/completion` |
| Admin | overview, event list, offer/milestone creation, protected simulator |
| System | `GET /api/health`, `GET /api/ready`, `GET /api/docs` |

## Deployment

The production path is an Ubuntu LTS EC2 host using Docker Compose, ECR images, AWS OIDC, Systems Manager, Caddy, and a domain. No cloud resources are created automatically. Follow [Deployment](docs/DEPLOYMENT.md) for provisioning, secrets, backups, rollout, health verification, and rollback.

## Demo walkthrough

See [Interview guide](docs/INTERVIEW_GUIDE.md). The shortest user path is: seed, register or log in, start any offer, answer its unlocked question, and watch the worker credit the milestone coins to the wallet. Submit the same milestone again to demonstrate idempotency. The admin simulator remains available for demonstrating signed provider events and event auditing.

## Screenshots

Add deployment-specific screenshots under `docs/screenshots/`: landing, dashboard, offer detail, wallet, and admin event stream. The app itself is complete without checked-in binary assets; its illustrations are original CSS/SVG-style geometry.

## Limitations and next steps

- The API rate limiter is process-local; use a gateway or PostgreSQL-backed limiter when horizontally scaling API instances.
- JWTs are short-lived and have no refresh-token rotation or session revocation table.
- Provider timestamp validation allows a fixed five-minute tolerance; production should add per-provider policies and key rotation.
- The durable queue is intentionally PostgreSQL-only. At high volume, partition event tables and consider SQS/Kafka while preserving ledger idempotency.
- Observability is structured stdout logging; production should ship logs/metrics/traces to CloudWatch or OpenTelemetry.

