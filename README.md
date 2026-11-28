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

- Responsive React 19 + TypeScript dashboard with Tailwind, React Router, TanStack Query, Axios, and Lucide.
- Interactive questions for every seeded offer, with sequential milestone unlocking and automatic wallet credit after a correct answer.
- FastAPI modular monolith with typed schemas, OpenAPI, Argon2 passwords, short-lived HttpOnly JWT cookies, CSRF protection, CORS, and role checks.
- PostgreSQL durable queue claimed through `FOR UPDATE SKIP LOCKED`, abandoned-lock recovery, bounded exponential retries, and dead-letter state.
- Exactly-once milestone credit enforced by `UNIQUE (user_offer_id, milestone_id)`; wallet and ledger update together in one transaction.
- Raw-body HMAC-SHA256 provider verification, constant-time comparison, timestamp tolerance, size limit, and in-process rate limiting.
- Production Docker Compose, non-root images, Caddy TLS, GitHub Actions CI, ECR/SSM deployment workflow, seed/admin/demo tools.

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

The API is a modular monolith: routers are the transport layer, services own reward and queue rules, SQLAlchemy models/repositories own persistence, and dependency injection supplies identity/configuration/sessions. The worker uses the same domain code in a separate process. See [Architecture](docs/ARCHITECTURE.md), [Database](docs/DATABASE.md), and [Event processing](docs/EVENT_PROCESSING.md).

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
4. Wait for the worker to credit the reward.
5. Check the updated progress card and wallet transaction.

PostgreSQL stays on an internal Docker network and is not published to the host. To stop the application without deleting data:

```bash
docker compose down
```

For source-mounted development:

```bash
docker compose -f compose.yml -f compose.dev.yml up --build
```

The Vite UI is then available at `http://localhost:5173`, with API proxying to port 8000.

### Important environment variables

| Variable | Purpose |
|---|---|
| `POSTGRES_PASSWORD` | Password for the PostgreSQL container |
| `DATABASE_URL` | SQLAlchemy connection string; its password must match PostgreSQL |
| `JWT_SECRET` | Signs authentication tokens |
| `WEBHOOK_SECRET` | Verifies signed provider completion events |
| `DOMAIN` | Hostname served by Caddy |
| `COOKIE_SECURE` | Set to `true` when the application uses HTTPS |
| `CORS_ORIGINS` | Allowed frontend origins |

Never commit `.env` or reuse the same value for independent secrets.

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

The current production deployment is live at [rewardflow.duckdns.org](https://rewardflow.duckdns.org).

| Item | Production configuration |
|---|---|
| Cloud | AWS EC2, Frankfurt (`eu-central-1`) |
| Host | Ubuntu 26.04 LTS on `t3.small` |
| Runtime | Docker Engine and Docker Compose |
| Proxy | Caddy 2.9 |
| TLS | Automatic Let's Encrypt certificate and renewal |
| Public ports | `80` redirects to `443`; application traffic uses HTTPS |
| Private services | FastAPI, PostgreSQL, frontend, and worker communicate over Docker networks |
| Database | PostgreSQL 17 with a persistent Docker volume |

Caddy terminates TLS and routes `/api/*` to FastAPI while all other paths go to the React frontend. PostgreSQL and the backend port are not exposed publicly. Production secrets live only in the protected EC2 `.env` file and are never committed.

See [Deployment](docs/DEPLOYMENT.md) for provisioning, secrets, backups, rollout, health verification, and rollback.

## Demo walkthrough

See [Interview guide](docs/INTERVIEW_GUIDE.md). The shortest user path is: seed, register or log in, start any offer, answer its unlocked question, and watch the worker credit the milestone coins to the wallet. Submit the same milestone again to demonstrate idempotency. The admin simulator remains available for demonstrating signed provider events and event auditing.

## Limitations and next steps

- The API rate limiter is process-local; use a gateway or PostgreSQL-backed limiter when horizontally scaling API instances.
- JWTs are short-lived and have no refresh-token rotation or session revocation table.
- Provider timestamp validation allows a fixed five-minute tolerance; production should add per-provider policies and key rotation.
- The durable queue is intentionally PostgreSQL-only. At high volume, partition event tables and consider SQS/Kafka while preserving ledger idempotency.
- Observability is structured stdout logging; production should ship logs/metrics/traces to CloudWatch or OpenTelemetry.

