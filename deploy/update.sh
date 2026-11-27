#!/bin/sh
# Deploy the latest code on the server: pull, rebuild, restart. Migrations run on container start.
# Usage on the server, in the project folder:  sh deploy/update.sh
set -e

git pull
docker compose -f docker-compose.prod.yml up -d --build
docker image prune -f
docker compose -f docker-compose.prod.yml ps
