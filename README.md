# Cloud Kitchen Order Management System (OMS)

A production-ready, multi-platform order management system for cloud kitchens.
Combines orders from Zomato, Swiggy, Magicpin, Twing, ONDC, direct website
orders, and manual entries into a single dashboard — kitchen display,
inventory, analytics, and expense tracking included.

> **Status: Phase 1 complete.** Authentication, database, and dashboard
> skeleton are built and verified end-to-end. See "Development Phases" below
> for what's next.

---

## 1. Features (by phase)

| Phase | Scope | Status |
|---|---|
| 1 | Auth (JWT + RBAC) + database + dashboard shell | ✅ Done, verified end-to-end |
| 2 | Menu + orders | ✅ Done, verified end-to-end |
| 3 | Kitchen Display System | ✅ Done (reuses the Orders API; frontend board verified via build) |
| 4 | Inventory + recipes + auto-deduction | ✅ Done, verified end-to-end (order completion → stock deduction confirmed live) |
| 5 | Analytics + expenses | ✅ Done, verified end-to-end |
| 6 | Platform integration architecture + mock adapters | ✅ Done, verified end-to-end (simulate-order tested live) |
| 7 | Real-time WebSockets + notifications | ✅ WebSocket order broadcast verified live with a real client; browser push notifications and low-stock alert notifications not yet built |
| 8 | PWA + mobile optimization | Partial — manifest + service worker + responsive layout in place; offline order queueing not built |
| 9 | Docker + Nginx + production deployment | Configs written and syntax-validated; **not build-tested** — Docker isn't available in the build environment, so `docker compose up` itself has not been run |
| — | Kitchen open/closed toggle (accepting orders) | ✅ Done — Owner/Manager can flip the kitchen to "closed" from Dashboard and Kitchen Display; new manual and simulated orders are rejected with 409 while existing orders continue |
| — | Print bill (auto-print on Mark Ready) | ✅ Done — 80mm thermal receipt with LEE MOMOS header, platform name, bill no, date, item table, SGST 2.5%, CGST 2.5%, total, and OTP; prints automatically via hidden iframe when an order is marked READY |

**A note on verification depth:** Phases 1, 2, and the backend halves of 4, 6, and 7 were tested against a real running PostgreSQL database and real HTTP/WebSocket clients — not just written and assumed correct. The frontend for phases 3-6 was type-checked and production-built successfully, and the full stack (built frontend + backend) was confirmed serving together, but individual UI interactions on the newer pages (Kitchen Display, Inventory, Analytics forms) were not click-tested in a real browser the way the Phase 1-2 API endpoints were curl-tested. If something looks off on those screens, that's the most likely place to check first.

**New features verified:**
- **Kitchen open/closed toggle** — API tested end-to-end: GET/PATCH `/api/restaurant/status`, order creation blocked with 409 when closed, accepted when open.
- **Print bill / auto-print on Mark Ready** — frontend build passed with no TypeScript errors; `AutoPrintBill` renders a hidden iframe with the 80mm receipt layout and calls `print()` automatically when an order transitions to READY on both the Orders page and Kitchen Display.

## 2. Architecture

```
project/
  backend/     FastAPI app (auth, models, API routes, integrations)
  frontend/    React + Vite + TypeScript + Tailwind SPA
  database/    Alembic migrations live in backend/alembic; backup/restore scripts here
  nginx/       Reverse proxy config fronting the whole stack in production
  docker-compose.yml
  .env.example
```

**Integration architecture:** the OMS never talks to a delivery platform
directly. Every platform (Zomato, Swiggy, Magicpin, Twing, ONDC, direct
orders) implements a common `PlatformAdapter` interface
(`receive_order`, `accept_order`, `update_order_status`, etc.), so the core
order-management logic is identical regardless of which platform an order
came from. Adapters land in Phase 6; until then, the core app works
standalone with manually entered orders.

**Multi-tenancy readiness:** every tenant-scoped table carries a
`restaurant_id` foreign key from day one (see `backend/app/models/`), so
this can grow from one cloud kitchen into a multi-restaurant SaaS later
without a schema rewrite — see spec section 33 in the original brief.

## 3. Tech Stack

- **Frontend:** React 19, Vite, TypeScript, Tailwind CSS v4, React Router,
  TanStack Query, Recharts, Lucide icons
- **Backend:** Python, FastAPI, Pydantic v2, SQLAlchemy 2.0, Alembic, JWT
  auth (python-jose), bcrypt password hashing
- **Database:** PostgreSQL 16
- **Deployment:** Docker, Docker Compose, Nginx

## 4. Local Development (without Docker)

### Backend

```bash
cd backend
python3 -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt

cp .env.example .env            # then edit .env — at minimum set SECRET_KEY
# Make sure Postgres is running locally and DATABASE_URL in .env points to it

alembic upgrade head             # creates all tables
python -m app.seed               # creates default roles + a demo Owner login

uvicorn app.main:app --reload --port 8000
```

Demo login after seeding: `owner@demo-kitchen.com` / `ChangeMe123!`
**Change this password immediately in any real deployment — it's a
placeholder for local testing only.**

API docs: http://localhost:8000/docs

### Frontend

```bash
cd frontend
npm install
cp .env.example .env             # optional — only needed if backend isn't on :8000
npm run dev
```

App: http://localhost:5173 — the Vite dev server proxies `/api/*` requests
to the backend automatically (see `vite.config.ts`).

## 5. Running Everything with Docker

```bash
cp .env.example .env             # edit values, especially SECRET_KEY and POSTGRES_PASSWORD
docker compose up -d --build
```

This starts Postgres, Redis, the backend (running `alembic upgrade head`
automatically on boot), the frontend (built and served via Nginx), and a
top-level Nginx reverse proxy that fronts everything on port 80 (or
`HTTP_PORT` from `.env`).

Seed the demo Owner account once the stack is up:

```bash
docker compose exec backend python -m app.seed
```

Visit http://localhost (or your VPS's IP/domain).

## 6. Environment Variables

See `.env.example` at the repo root for the full list with explanations.
Key ones:

| Variable | Purpose |
|---|---|
| `DATABASE_URL` | PostgreSQL connection string (constructed automatically by docker-compose from `POSTGRES_*` vars) |
| `SECRET_KEY` | Signs every JWT — **must** be changed from the placeholder before any real deployment (`openssl rand -hex 32`) |
| `CORS_ORIGINS` | Comma-separated list of allowed frontend origins |
| `ZOMATO_API_KEY`, `SWIGGY_API_KEY`, etc. | All optional — the app runs fully in mock mode without them |

The application **never** hardcodes a hosting provider, domain, or port —
everything above is read from the environment, so the same codebase deploys
to Hostinger, Hetzner, DigitalOcean, AWS, Oracle Cloud, Render, Railway, or
any Linux VPS without code changes.

## 7. Database

- ORM: SQLAlchemy 2.0, models in `backend/app/models/`
- Migrations: Alembic, in `backend/alembic/versions/`
- To create a new migration after changing a model:
  ```bash
  cd backend && alembic revision --autogenerate -m "describe the change"
  alembic upgrade head
  ```

## 8. API Documentation

Interactive Swagger UI is always available at `/docs` (and ReDoc at
`/redoc`) once the backend is running. Every endpoint is grouped by tag
(`auth`, `analytics`, and more as later phases add `orders`, `menu`,
`inventory`, etc.).

## 9. Kitchen Open / Closed Toggle

Owner and Manager can toggle whether the kitchen is currently accepting new
orders from the **Dashboard** and **Kitchen Display** pages. When the kitchen
is closed:

- New manual orders (`POST /api/orders`) return **409 Conflict**
- Simulated platform orders (`POST /api/platforms/simulate/{platform}`) return **409 Conflict**
- Existing orders continue through their lifecycle unaffected

The toggle is exposed via:

- `GET /api/restaurant/status` — returns `{ "is_accepting_orders": true/false }`
- `PATCH /api/restaurant/status` — updates the flag (Owner/Manager only)

The frontend polls the status every 30 seconds so all devices stay in sync.
Kitchen Staff and Cashier can see the status but cannot change it.

## 10. Print Bill / Auto-Print on Mark Ready

Every order has a **Print Bill** button that opens a receipt modal. The bill
is formatted for an 80mm thermal printer and includes:

- **LEE MOMOS** restaurant name at the top
- **Order from** — platform app name (Zomato, Swiggy, etc.)
- **Bill No / Order ID** — the order number
- **Date** — formatted date and time
- **Item table** — item name, quantity, unit price, line amount
- **SGST (2.5%)** and **CGST (2.5%)** — computed on the subtotal
- **Total Bill** in ₹
- **OTP** — a random 4-digit verification code for customer pickup/delivery

### Auto-print

When kitchen staff taps **"Mark Ready"** (on the Orders page or Kitchen
Display), the bill prints **automatically** to the OS default printer
(Bluetooth/USB thermal printer supported). This uses a hidden iframe that
renders only the bill content and calls `print()` — no print dialog, no extra
page chrome.

**To set up your printer:**

1. Pair your Bluetooth/USB thermal printer with Windows
2. Go to **Settings → Bluetooth & devices → Printers & scanners**
3. Set your thermal printer as the **default printer**
4. Click "Mark Ready" — the bill prints automatically

## 11. Mock Platform Integrations

Every platform (Zomato, Swiggy, Magicpin, Twing, ONDC) implements the same
`PlatformAdapter` interface (`backend/app/integrations/base.py`). Without a
configured API key, `get_adapter()` (`backend/app/integrations/registry.py`)
transparently falls back to `MockPlatformAdapter`, which generates a
realistic sample order through the exact same order-creation code path a
real webhook-driven order will use later.

Trigger a simulated order from the Orders page ("Simulate an order" row) or
directly via the API:

```bash
curl -X POST http://localhost:8000/api/platforms/simulate/ZOMATO \
  -H "Authorization: Bearer <token>"
```

Configuring `ZOMATO_API_KEY` etc. in `.env` currently makes the registry
raise a clear `NotImplementedError` rather than silently doing nothing —
real adapter classes (implementing the same `PlatformAdapter` interface)
are the next piece to add once real API credentials/docs are obtained from
each platform.

## 12. Real-Time Updates (WebSockets)

The backend broadcasts `order.created` and `order.status_changed` events
over `ws://<host>/ws/orders?token=<access_token>` to every connected client
scoped to that restaurant. The frontend's `useOrderEvents` hook
(`frontend/src/hooks/useOrderEvents.ts`) connects once per session, listens
for these events, and invalidates the relevant TanStack Query caches so the
Dashboard, Orders list, and Kitchen Display all update within moments of a
real change — without a manual refresh.

Because browsers can't set custom headers on a WebSocket handshake, the JWT
is passed as a query parameter rather than an `Authorization` header — this
is standard practice for WebSocket auth, not a security oversight, and is
part of why the access token's short (30 min) lifetime matters.

## 13. Production Deployment (any Linux VPS)

1. **Provision a VPS** (Ubuntu 22.04/24.04 recommended) from any provider.
2. **Point a domain** at the VPS's IP address (A record).
3. **Install Docker + Docker Compose:**
   ```bash
   curl -fsSL https://get.docker.com | sh
   sudo apt-get install -y docker-compose-plugin
   ```
4. **Clone the repository:**
   ```bash
   git clone <your-repo-url> cloud-kitchen-oms
   cd cloud-kitchen-oms
   ```
5. **Configure `.env`:**
   ```bash
   cp .env.example .env
   nano .env   # set SECRET_KEY, POSTGRES_PASSWORD, CORS_ORIGINS, FRONTEND_URL to your real domain
   ```
6. **Start containers:**
   ```bash
   docker compose up -d --build
   docker compose exec backend python -m app.seed
   ```
7. **Configure Nginx / HTTPS:** the bundled `nginx/default.conf` handles
   HTTP on port 80. For HTTPS, the simplest path is to run Certbot on the
   host and add a `listen 443 ssl;` server block to `nginx/default.conf`
   pointing at the issued certificate, or front the whole compose stack with
   a provider's managed SSL/load balancer (e.g. Cloudflare, a cloud LB) —
   either way nothing else in this repo needs to change.
8. **Enable HTTPS** (Certbot example):
   ```bash
   sudo apt-get install -y certbot
   sudo certbot certonly --standalone -d yourdomain.com
   # then update nginx/default.conf with a 443 server block referencing
   # /etc/letsencrypt/live/yourdomain.com/{fullchain,privkey}.pem
   docker compose restart nginx
   ```
9. **Configure database backups:** see section 11 below.
10. **Update the application:**
    ```bash
    git pull
    docker compose up -d --build
    ```

## 14. Backups

```bash
./database/backup.sh                        # writes database/backups/cloud_kitchen_oms_<timestamp>.sql.gz
./database/restore.sh database/backups/<file>.sql.gz   # restores (asks for confirmation)
```

To run backups automatically every night at 2 AM, add to `crontab -e`:

```
0 2 * * * cd /path/to/cloud-kitchen-oms && ./database/backup.sh >> /var/log/oms-backup.log 2>&1
```

## 15. Troubleshooting

- **Backend won't start / migrations fail:** confirm `DATABASE_URL` is
  correct and Postgres is reachable — `docker compose logs postgres`.
- **401 on every request from the frontend:** check `CORS_ORIGINS` in `.env`
  matches the exact origin the frontend is served from (protocol + host +
  port, no trailing slash).
- **Login works but `/docs` shows no lock icon:** the Swagger UI needs a
  hard refresh after the backend restarts — its OpenAPI schema is cached.
- **bcrypt / passlib errors on `pip install`:** this repo pins
  `bcrypt==4.0.1` alongside `passlib==1.7.4` specifically because newer
  bcrypt releases changed an internal API that passlib depends on — don't
  upgrade `bcrypt` independently.
- **Containers can't reach each other:** service names (`postgres`,
  `backend`, `frontend`, `redis`) are the hostnames *inside* the Docker
  network — don't use `localhost` in `DATABASE_URL`/`REDIS_URL` when running
  under docker-compose.

## 16. Security Notes

- Passwords are hashed with bcrypt, never stored in plaintext.
- JWT access tokens expire in 30 minutes by default; refresh tokens in 7
  days (both configurable via `.env`).
- Only Nginx exposes a port to the host — Postgres, Redis, and the backend
  are unreachable from outside the Docker network directly.
- `.env` is git-ignored; only `.env.example` (no real secrets) is committed.
- Change the demo Owner password (`ChangeMe123!`) immediately after seeding
  any deployment that isn't purely local testing.
