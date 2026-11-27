# Deployment to AWS EC2

Target setup: one EC2 instance running three Docker containers.

```
Internet ──► :80 Nginx ──► Gunicorn + Django (web) ──► MySQL (db)
                │                                        │
            /static/                              volume mysql_data
```

- **Nginx** — the only public port (80), serves static files, proxies the API to Gunicorn.
- **web** — Django app in Gunicorn; migrations and `collectstatic` run on start (`entrypoint.sh`).
- **db** — MySQL 8, not reachable from outside, data kept in a Docker volume.

## 1. Code on GitHub

```bash
git remote add origin https://github.com/<your-user>/rental-housing-api.git
git push -u origin main
```

`.env` is in `.gitignore` and never leaves your machine.

## 2. Launch an EC2 instance (AWS Console → EC2 → Launch instance)

| Setting        | Value                                                    |
|----------------|----------------------------------------------------------|
| Name           | `rental-housing-api`                                     |
| AMI            | Ubuntu Server 24.04 or 26.04 LTS (64-bit x86)            |
| Instance type  | `t2.micro` or `t3.micro` (Free Tier)                     |
| Key pair       | create a new one, download the `.pem` file               |
| Storage        | 20 GB gp3                                                |
| Security group | SSH (22) — **My IP**; **HTTP** (80) — Anywhere (not HTTPS/443) |

Optional: **Elastic IP** (EC2 → Elastic IPs → Allocate → Associate) keeps the address after a stop/start.

## 3. Connect and prepare the server

```bash
chmod 400 ~/Downloads/rental-key.pem
ssh -i ~/Downloads/rental-key.pem ubuntu@<PUBLIC_IP>
```

On the server:

```bash
git clone https://github.com/<your-user>/rental-housing-api.git
cd rental-housing-api
sh deploy/ec2-setup.sh
exit
```

Log in again (`ssh ...`) so that `docker` works without `sudo`.

## 4. Configure and start

```bash
cd rental-housing-api
cp .env.production.example .env
nano .env        # SECRET_KEY, passwords, ALLOWED_HOSTS=<PUBLIC_IP>, CSRF_TRUSTED_ORIGINS=http://<PUBLIC_IP>
docker compose -f docker-compose.prod.yml up -d --build
docker compose -f docker-compose.prod.yml ps
```

Generate secrets: `python3 -c "import secrets; print(secrets.token_urlsafe(50))"`

Create an admin:

```bash
docker compose -f docker-compose.prod.yml exec web python manage.py createsuperuser
```

Optional demo data (use your own password on a public server):

```bash
docker compose -f docker-compose.prod.yml exec web python manage.py seed_demo --password '<strong-password>'
```

## 5. Check

- `http://<PUBLIC_IP>/api/docs/` — Swagger
- `http://<PUBLIC_IP>/admin/` — admin with styles (served by Nginx)
- `http://<PUBLIC_IP>/api/listings/` — public listing search

## Troubleshooting

| Symptom | Cause / fix |
|---|---|
| Browser cannot reach `http://<IP>/`, but SSH works | Security group has no inbound rule for **HTTP (80)**. EC2 → Security Groups → Edit inbound rules → add HTTP, source Anywhere-IPv4. |
| `curl localhost` on the server returns 400 | Expected: `ALLOWED_HOSTS` contains only the public IP. Use `curl -H "Host: <IP>" localhost/api/docs/`. |
| Build or MySQL killed on a 1 GB instance | Swap is missing — run `sh deploy/ec2-setup.sh` again. |
| `permission denied ... docker.sock` | Log out and in again after `ec2-setup.sh` (docker group). |

## Updating

```bash
cd rental-housing-api && sh deploy/update.sh
```

## Useful commands

```bash
docker compose -f docker-compose.prod.yml logs -f web     # app logs
docker compose -f docker-compose.prod.yml logs nginx      # access log
docker compose -f docker-compose.prod.yml restart web
docker compose -f docker-compose.prod.yml exec db mysql -u root -p   # MySQL shell
```

Backup of the database:

```bash
docker compose -f docker-compose.prod.yml exec db sh -c 'mysqldump -u root -p"$MYSQL_ROOT_PASSWORD" "$MYSQL_DATABASE"' > backup.sql
```

## Costs

`t2.micro` / `t3.micro` is free for 750 hours a month in the first 12 months of a new account
(depending on the account type). **Stop or terminate the instance after the presentation**,
and release an unused Elastic IP — AWS charges for idle Elastic IPs and public IPv4 addresses.

## Possible improvements

- Domain + HTTPS with Let's Encrypt (certbot), then `HTTPS_ENABLED=True`.
- Amazon RDS for MySQL instead of the `db` container: managed backups, the app server becomes stateless.
- CI/CD: GitHub Actions runs tests and deploys `deploy/update.sh` over SSH.
