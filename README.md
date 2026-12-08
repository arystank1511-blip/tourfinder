# TourFinder

[![CI](https://github.com/arystank1511-blip/tourfinder/actions/workflows/ci.yml/badge.svg)](https://github.com/arystank1511-blip/tourfinder/actions/workflows/ci.yml)

Tour search and booking: the full path from search to a paid booking.
Backend in **Python (FastAPI, async SQLAlchemy, PostgreSQL)**, frontend in **Vue 3 (Composition API, TypeScript, Pinia, Vite)**.

```
Search with filters → tour page → booking (seats held for 15 min) → payment page → webhook → "Paid"
```

![Search](docs/search.png)

| Tour page and booking form | Boarding pass after payment |
|---|---|
| ![Tour](docs/tour.png) | ![Paid](docs/paid.png) |

## What the project shows

**Backend**
- Async API on FastAPI + SQLAlchemy 2.0 (`asyncpg` / `aiosqlite`), strict typing (`mypy --strict`), Pydantic v2 validation.
- **No overselling.** A seat is reserved by one atomic `UPDATE ... WHERE seats_booked + n <= seats_total`, backed by a `CHECK` constraint in the database. A test fires parallel requests for the last seats, and it passes on both SQLite and PostgreSQL.
- **Idempotent booking.** The `Idempotency-Key` header makes a double click or a network retry return the same booking instead of a second one.
- **Seat hold with expiry.** An unpaid booking holds its seats for 15 minutes. A background job and every read release expired holds. Status changes use compare-and-set, so it is safe with several workers.
- **Payment webhook as a real acquirer would send it.** HMAC-SHA256 signature, amount check, idempotent handling of repeated and parallel deliveries. Money that arrives after the hold expired is marked `refund_required` and is never silently lost.
- Errors come back as `{"error": {"code", "message"}}` with stable codes. Every request is logged with a request id and its duration. `/api/health` checks the database.

**Frontend**
- Vue 3 `<script setup>` with TypeScript, Pinia store, vue-router with lazy-loaded pages.
- Filters live in the URL: links can be shared, and back/forward works.
- **Out-of-order responses are handled:** if the user changes filters quickly, a stale answer never overwrites a fresh one.
- Booking form validation mirrors the backend rules, with loading, empty and error states and a hold countdown. The layout is responsive down to 375 px.
- **Design: a boarding pass.** Search is a single bar: from, to, dates, nights, travellers. Each result is a ticket with airport codes and a tear-off stub with the date and price. The booking page is a boarding pass that gets a "Paid" stamp after payment. Palette: near-black bar, deep forest green, one green for actions. Fonts: Manrope and Onest. The only animation is the stamp, and it respects reduced motion.

**Quality**
- 26 backend tests (pytest + httpx), run on SQLite and PostgreSQL.
- 20 frontend tests (Vitest + Vue Test Utils).
- CI in GitHub Actions: ruff, mypy, pytest ×2 databases, vue-tsc, vitest, build, docker build.

## Run

**Docker (PostgreSQL + API + nginx):**
```bash
docker compose up --build
# http://localhost:8080
```

**Locally:**
```bash
cd backend
python -m venv .venv && .venv/Scripts/activate   # Linux/macOS: source .venv/bin/activate
pip install -r requirements-dev.txt
uvicorn app.main:app --reload        # API on :8000, docs at /docs

cd frontend
npm install
npm run dev                          # http://localhost:5173
```

**Tests:**
```bash
cd backend && pytest && ruff check . && mypy
cd frontend && npm test && npm run build
```

## API

| Method | Path | What it does |
|---|---|---|
| GET | `/api/tours/search` | search: departure city, country, dates, nights, tourists, price, sorting, pages |
| GET | `/api/tours/countries` | list of countries for the filter |
| GET | `/api/tours/departure-cities` | list of departure cities |
| GET | `/api/departures/{id}` | a tour date with its price and free seats |
| POST | `/api/bookings` | booking (`Idempotency-Key` header) |
| GET | `/api/bookings/{id}` | booking status |
| POST | `/api/bookings/{id}/cancel` | cancel and return the seats |
| POST | `/api/bookings/{id}/payments` | start a payment, returns `checkout_url` |
| POST | `/api/payments/webhook` | payment provider notification (`X-Signature`) |

Full OpenAPI schema: `http://localhost:8000/docs`.

## Decisions and limits

- The payment provider is a test one (`/api/fake-provider`). It signs the webhook with the same secret and goes through the same handler as a real one. It is switched off with `TOURS_FAKE_PROVIDER_ENABLED=false`.
- The schema is created with `create_all` on start-up. For production the next step is Alembic migrations.
- The demo catalogue is fictional hotels with generated dates and prices.
- Next steps for production: send booking events to a queue (RabbitMQ/Kafka) for notifications and the CRM, cache search results in Redis, and add Sentry with Prometheus metrics.
