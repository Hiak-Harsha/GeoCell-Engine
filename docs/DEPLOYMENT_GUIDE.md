# Deployment Guide

## Local Development (Docker Compose)
1. Copy `.env.example` to `.env` and set secrets.
2. Start Docker Desktop, then run:
   ```bash
   docker compose up -d --build
   ```
3. Run Alembic migrations:
   ```bash
   docker compose exec backend alembic upgrade head
   ```
4. Access:
   - Backend API / OpenAPI: `http://localhost:8000/docs`
   - Frontend Dashboard: `http://localhost:5173`
