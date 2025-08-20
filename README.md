# InvApp — Inventory Web Application

Lightweight inventory lookup and management.

- Frontend: React + Vite + Material UI
- Backend: FastAPI + MongoDB (Motor)
- Auth: Email/Password + Google Sign-In (optional)
- Storage: Local filesystem (default); Azure Blob Storage configurable via env
- Dockerized: docker-compose spins up frontend, backend, and MongoDB

## Quick start (dev)

1) Create env files from examples:
- `backend/.env` (copy from `.env.example`)
- `frontend/.env` (copy from `.env.example`)

2) Start services with Docker:

```
cd backend && copy .env.example .env && cd ..
cd frontend && copy .env.example .env && cd ..

docker compose up --build
```

Services:
- Backend: http://localhost:8000 (docs at /docs)
- Frontend: http://localhost:5173
- MongoDB: mongodb://mongodb:27017

3) Seed sample data (optional):

```
docker compose exec backend python -m app.seed
```

Login:
- Create an account via the UI or API, then set role to Admin in Admin > Users (or via API). Optionally set default admin in env.

## Notes
- Image uploads are stored under `backend/uploads/` by default. Set Azure env to upload to Blob Storage instead.
- Bulk import/export template columns: name, barcode, sku, price, location, description, image_url.
- No thumbnails generated; images >2MB are auto-compressed to ≤1MB; external image URL is stored as-is.
- Frontend dev proxy: In Docker, Vite proxies `/api` to `http://backend:8000` (set via `VITE_PROXY_TARGET`). Locally it targets `http://localhost:8000`.

## Structure
- `backend/` FastAPI app
- `frontend/` React app (Vite)
- `docker-compose.yml` orchestrates all
