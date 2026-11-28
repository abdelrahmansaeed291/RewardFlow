# EC2 deployment

## Provisioning

1. Create an Ubuntu 24.04 LTS EC2 instance. `t3.small` is a practical demo baseline; `t3.micro` may struggle while building. Use gp3 encrypted storage (20–30 GB).
2. Attach an IAM role with Systems Manager core permissions and narrow ECR pull access. Prefer Session Manager; do not expose SSH.
3. Security group inbound: TCP 80 and 443 from the internet. If SSH is unavoidable, restrict TCP 22 to one trusted IP. PostgreSQL is never opened.
4. Allocate an Elastic IP, create an A/AAAA record for the domain, and point it to the instance.
5. Install Docker from Docker's official Ubuntu repository and enable its service. Install the SSM agent if the AMI lacks it.

## Host setup

```bash
sudo install -d -m 750 /opt/rewardflow
sudo chown "$USER":"$USER" /opt/rewardflow
cd /opt/rewardflow
# Copy compose.yml and Caddyfile here, or clone the repository.
cp .env.example .env
chmod 600 .env
```

Generate independent secrets (`openssl rand -base64 48`) and set `POSTGRES_PASSWORD`, matching `DATABASE_URL`, `JWT_SECRET`, `WEBHOOK_SECRET`, `DOMAIN`, `COOKIE_SECURE=true`, `CORS_ORIGINS=https://your-domain`, registry image names, and an immutable `IMAGE_TAG`. Never put `.env` in Git.

```bash
docker compose pull
docker compose run --rm migrate
docker compose up -d
docker compose run --rm backend python -m app.seed
docker compose run --rm backend python -m app.create_admin
curl --fail https://your-domain/api/ready
```

Caddy obtains and renews certificates automatically once DNS and ports are correct.

## CI/CD

Create ECR repositories for backend/frontend. Configure GitHub's AWS OIDC provider and a narrowly scoped deploy role. Set repository/environment values: `AWS_DEPLOY_ROLE_ARN`, `ECR_REGISTRY`, `AWS_REGION`, and `EC2_INSTANCE_ID`. Protect the `production` environment with reviewer approval. The manual deploy workflow builds immutable images, pushes them, and sends a migration/rollout/health command through Systems Manager.

## Operations

```bash
docker compose ps
docker compose logs -f --tail=200 backend worker caddy
docker compose exec postgres pg_isready -U "$POSTGRES_USER" -d "$POSTGRES_DB"
```

Back up outside the container and encrypt/upload the result to protected storage:

```bash
docker compose exec -T postgres pg_dump -U "$POSTGRES_USER" -Fc "$POSTGRES_DB" > rewardflow-$(date +%F).dump
```

Test restoration regularly in a separate database. For updates, record the current tag, pull the new immutable tag, run `migrate`, start services, and check `/api/ready` plus a login/read flow.

## Rollback

Set `IMAGE_TAG` to the previously known-good immutable tag and run `docker compose pull && docker compose up -d`. Database migrations must be backward compatible for one release. If a migration is not backward compatible, stop writes and follow its documented Alembic downgrade or restore a verified backup; never blindly downgrade production data.

