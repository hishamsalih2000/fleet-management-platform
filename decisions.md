# Architecture Decisions

A log of significant technical choices made while building this project, with the alternatives considered and the reasoning behind each. Maintained as decisions are made, not retroactively.

## Infrastructure

### Docker Compose for the dev environment
**Decision:** All services (MySQL, FastAPI, Streamlit) run as containers orchestrated by Docker Compose.
**Alternatives:** Local installs of MySQL and Python; a Vagrant/VM setup.
**Why:** Reproducibility. Anyone who clones the repo runs `docker compose up` and gets an identical environment in minutes. Eliminates "works on my machine" issues across the 11-person team. The same artifact pattern scales to production deployment (ECS, Cloud Run, Kubernetes) without rewrites.

### Pinned dependency versions
**Decision:** Every dependency in `requirements.txt` pinned to an exact version (e.g., `fastapi==0.115.0`).
**Alternatives:** Floating versions (`fastapi>=0.115`) or no pinning.
**Why:** Six months from now, a library publishes a breaking change. Pinned versions keep our build reproducible. Floating versions mean the next teammate to install dependencies gets a different — possibly broken — environment.

### Secrets in `.env`, never in code
**Decision:** Database credentials live in a `.env` file, git-ignored. A `.env.example` is committed to document required variables.
**Alternatives:** Hardcoding credentials in source.
**Why:** Credentials must never appear in git history. The `.env.example` pattern documents required variables for new contributors without exposing the values.

## Backend

### FastAPI as the web framework
**Decision:** FastAPI for the REST backend.
**Alternatives:** Flask (older, less structured), Django REST Framework (heavier), or skipping a backend entirely with Streamlit talking directly to MySQL.
**Why:** Native async support, automatic OpenAPI/Swagger documentation, built-in Pydantic validation, strong type-hint integration. Fast enough for IoT-scale data. Separating the backend from the UI means the Streamlit frontend can be swapped for React later without touching data access logic.

### SQLAlchemy as the ORM
**Decision:** SQLAlchemy 2.x for database access via Python model classes.
**Alternatives:** Raw SQL via PyMySQL; lighter ORMs like Peewee or Tortoise; SQLModel (a SQLAlchemy wrapper).
**Why:** Industry standard for Python. Mature ecosystem. Integrates cleanly with Alembic. Makes complex queries readable and schema refactors safe.

### `pool_pre_ping=True` on the engine
**Decision:** Pre-ping every database connection before using it.
**Alternatives:** Default behavior (no pre-ping).
**Why:** MySQL silently drops idle connections after a timeout. Without pre-ping, the next query on a stale connection fails with cryptic errors. The pre-ping costs microseconds but eliminates an entire class of intermittent bugs.

### Alembic for schema migrations
**Decision:** All schema changes go through Alembic migrations, not a manually maintained `schema.sql`.
**Alternatives:** A single `schema.sql` file run with `mysql < schema.sql`.
**Why:** Versioned, reversible, reviewable schema changes. The `alembic_version` table tracks what's been applied so deployments can roll forward (or back) safely. A schema file works on day one but breaks the moment you need to change anything with data already in the database.

## Data Modeling

### Soft-delete instead of hard-delete
**Decision:** Records aren't removed. An `is_deleted` boolean is set, and all queries filter on `is_deleted == False`.
**Alternatives:** Hard-delete (actually removing rows).
**Why:** This is a fleet management system tied to audit-relevant telemetry data. Losing a device record means losing the link to its historical recordings, customer assignment, and service history. Soft-delete preserves the data while hiding it from operational queries. Reversible mistakes instead of irreversible ones.

### `created_at` and `updated_at` on every table
**Decision:** Audit timestamps on all entity tables, populated by MySQL via `server_default=func.now()` and `onupdate=func.now()`.
**Alternatives:** No timestamps; or timestamps set by Python before each insert.
**Why:** Knowing when records were created and last modified is invaluable for debugging, support, and compliance. Server-side defaults mean a single source of truth (the database) handles time, regardless of which client wrote the record.

## API Design

### Separate `Create`, `Update`, and `Response` schemas
**Decision:** Each entity has distinct Pydantic schemas for input vs. output.
**Alternatives:** A single schema reused everywhere.
**Why:** Input and output legitimately differ. A `Response` includes `id`, `created_at`, `is_deleted` — a `Create` payload must not allow these. An `Update` payload makes all fields optional for partial updates. A shared schema can't express any of this. Also a security pattern: sensitive fields like password hashes on a future user model can never accidentally appear in a response.

### `models/`, `schemas/`, `routers/` as separate folders
**Decision:** Each entity's database model, validation schemas, and HTTP routes live in different folders.
**Alternatives:** Everything for an entity in one file, or mixing layers freely.
**Why:** Each layer has one job: models describe the database, schemas describe the API contract, routers describe HTTP behavior. Keeping them separate makes them easy to find, easy to refactor, and easy to swap. Changing the database engine should not require touching the API contract.

### Soft-delete enforced at the router, not via clever model magic
**Decision:** The model has an `is_deleted` flag. The DELETE endpoint flips it. Every query explicitly filters on it.
**Alternatives:** SQLAlchemy event hooks intercepting `db.delete()`, or a base class overriding delete behavior.
**Why:** Explicit beats clever. Reading the router makes the soft-delete behavior immediately visible. Magic overrides hide behavior and surprise future maintainers.

### Dependency injection for database sessions
**Decision:** Endpoints receive their database session via FastAPI's `Depends(get_db)` mechanism.
**Alternatives:** Creating sessions manually inside each endpoint, or using a global session.
**Why:** Each request gets a fresh, isolated session that's automatically cleaned up at the end. Eliminates connection leaks and makes the endpoint testable — tests can inject a mock session without touching the real database.

## Frontend

### Streamlit for the demo client (for now)
**Decision:** Streamlit as the demo UI, consuming the FastAPI backend over HTTP.
**Alternatives:** A React frontend from day one.
**Why:** Scope. The two-week prototype window is too tight to build a polished React frontend alongside everything else. Streamlit proves the backend works end-to-end with hours of UI work instead of days. Because Streamlit talks to FastAPI over HTTP (not directly to MySQL), it can be replaced with React later without backend changes — the API contract is the only coupling.

### Bidirectional relationships via `back_populates`
**Decision:** SQLAlchemy relationships use `back_populates` on both sides (e.g., `Customer.locations` ↔ `Location.customer`).
**Alternatives:** `backref` (auto-creates the inverse), or no relationship at all.
**Why:** `back_populates` is explicit — both sides are visible in their own model file, so a developer reading either model knows the full picture. `backref` is more magical and harder to grep for. No relationship at all means joining by hand every time, which doesn't scale.

### Foreign-key validation in app code, not just at the DB
**Decision:** Endpoints that accept a foreign-key ID look up the referenced row before inserting.
**Alternatives:** Relying solely on the database's foreign-key constraint to reject invalid IDs.
**Why:** The DB will reject, but it returns a 500-class integrity error with a message about constraint names — useless to API consumers. Validating in code lets us return a clean 400 with a meaningful message ("Customer X does not exist"). The DB constraint stays as a backstop in case the app logic is bypassed.

### Indexes on foreign-key columns
**Decision:** `index=True` on every foreign-key column.
**Alternatives:** No index; index only when queries get slow.
**Why:** Almost every FK column is used to filter or join. Without an index, those queries scan the whole table. The cost of the index is trivial; the cost of not having it shows up later as mysterious slowness.


Restart cheat sheet
Save this somewhere — you'll use these constantly:
bash# Stop everything. Containers removed, data preserved in the volume.
docker compose down

# Bring everything back exactly where you left off.
docker compose up -d

# Soft restart without recreating containers (faster, for minor hiccups).
docker compose restart

# Rebuild after changing requirements.txt or Dockerfile.
docker compose up -d --build

# Check what's running.
docker compose ps

# Tail logs (Ctrl+C to exit, container keeps running).
docker compose logs -f backend
docker compose logs -f db

# Open a shell inside the backend container.
docker compose exec backend bash

# Run Alembic without entering the container.
docker compose exec backend alembic upgrade head
docker compose exec backend alembic revision --autogenerate -m "message"
The crucial mental model: docker compose down removes the containers but keeps the named volume. Your customers, locations, alembic_version — all preserved. Next docker compose up -d is your exact previous state.
The nuclear option — don't run this casually:
bashdocker compose down -v

### JSON columns for list-valued fields
**Decision:** Catalog fields that are naturally lists of short strings (`supported_protocols`, `supported_interfaces`, `export_formats`) are stored as JSON arrays in a single column.
**Alternatives:** Comma-separated strings in a `VARCHAR`, or separate junction tables (e.g., `device_type_protocols`).
**Why:** Junction tables would be the textbook-normalized answer, but they triple the schema complexity for data that's read together and almost never queried individually. Comma-separated strings lose structure and are awkward to parse. MySQL's native JSON type preserves structure, maps cleanly to Python lists via SQLAlchemy and Pydantic, and stays queryable if we ever need to (`JSON_CONTAINS`). The right tool for catalog-style metadata.

### Nested response schemas with "brief" sub-models
**Decision:** Device responses embed minimal `DeviceTypeBrief` and `LocationBrief` schemas with only the fields a UI needs to display.
**Alternatives:** Return only foreign-key IDs (forcing the client to make extra calls); embed the full nested objects (response bloat, accidental data exposure).
**Why:** Devices are useless without their type and location context, but embedding the full DeviceType (with JSON arrays of protocols, etc.) makes responses heavy and may leak fields we don't want clients to see. Brief sub-schemas give a controlled, opinionated view of what each related entity contributes to the parent's response.

### Eager loading with `joinedload` for nested responses
**Decision:** Endpoints that return entities with nested relationships use `.options(joinedload(...))` to load related rows in the same query.
**Alternatives:** Default lazy loading; manual joins; `selectinload`.
**Why:** Without eager loading, Pydantic accessing `device.device_type` during serialization triggers a separate SQL query — once per device. For a 100-device list, that's 201 queries instead of 1 (the N+1 problem). `joinedload` solves it with a single SQL JOIN. `selectinload` is the alternative for collections (one query for parents + one query for all children), but for many-to-one relationships like ours, `joinedload` is the right tool.

### 409 Conflict for duplicate unique values
**Decision:** When a POST fails because a unique field already exists (e.g., serial number), return `409 Conflict`, not `400 Bad Request`.
**Alternatives:** `400 Bad Request`; let the database raise a 500-class integrity error.
**Why:** `400` means "your request is malformed"; `409` specifically means "your request is well-formed but conflicts with current resource state." Clients (and middleware, retry logic, monitoring) react differently to these codes. Using the right status is small but signals API craftsmanship — and matches what every well-known REST API (Stripe, GitHub, etc.) does.

### bcrypt for password hashing
**Decision:** Passwords are hashed with bcrypt (via `passlib`) before storage. The plaintext password is never persisted.
**Alternatives:** SHA-256, MD5, plaintext, or storing passwords reversibly.
**Why:** bcrypt is intentionally slow (configurable work factor) and salted automatically, making brute-force attacks impractical even if the database is dumped. General-purpose hashes like SHA-256 are far too fast for password storage. Plaintext is malpractice. Reversible encryption means a leaked key compromises every account.

### JWT for stateless authentication
**Decision:** After login, clients receive a signed JWT containing username and role. Endpoints validate the signature on every request.
**Alternatives:** Server-side sessions stored in Redis or the database; opaque tokens looked up per request.
**Why:** JWTs are stateless — the server doesn't need to remember anything between requests, so scaling horizontally requires no shared session store. The signature ensures the token wasn't tampered with. For an internal fleet management tool with short-lived tokens (60 min), the trade-off (no easy revocation) is acceptable. If revocation becomes critical, we can add a token blocklist later without rewriting the auth flow.

### Role-based access via composable dependencies
**Decision:** Endpoints require auth by adding `Depends(get_current_user)`, and require admin specifically by adding `Depends(require_admin)`. `require_admin` itself depends on `get_current_user`.
**Alternatives:** Checking roles manually inside each endpoint; middleware that inspects every request URL.
**Why:** FastAPI's dependency system makes the access policy visible in the function signature — anyone reading `def delete_device(..., admin: User = Depends(require_admin))` immediately knows what's required. Middleware hides this. Manual checks are easy to forget and inconsistent across endpoints. Composing dependencies (`require_admin` builds on `get_current_user`) avoids duplicating logic.

### Bootstrap script for the first admin
**Decision:** The first admin user is created via a one-off CLI script, not an API endpoint.
**Alternatives:** Allowing public `/auth/register`; auto-creating an admin on first boot.
**Why:** A public registration endpoint means anyone on the internet can create accounts — unacceptable for an internal tool. Auto-creating an admin on first boot leaves a default credential lying around. A CLI script run by a human ensures the first admin has a real, chosen password and is created intentionally. After that, the admin uses the protected `/users` endpoint to create everyone else.

### Router-level dependency for authentication
**Decision:** Each protected router declares `dependencies=[Depends(get_current_user)]` at the router level. Admin-only endpoints add `Depends(require_admin)` per endpoint.
**Alternatives:** Adding the auth dependency to every endpoint individually; global middleware that intercepts all requests.
**Why:** Router-level dependencies make it impossible to ship an endpoint that accidentally lacks auth — the protection is declared once and inherited. Per-endpoint declarations are repetitive and easy to forget. Global middleware would force us to maintain a path-based allowlist for unauthenticated endpoints (`/auth/login`, `/health`), which is brittle. The router-level pattern is FastAPI-idiomatic and visibly correct.

### Admin lockout protection
**Decision:** Admins cannot demote, deactivate, or delete their own accounts via the API.
**Alternatives:** Allow self-modification freely; check for "at least one remaining admin" before any admin demotion.
**Why:** The single biggest user-facing risk in a role-based system is locking the only admin out. "At least one remaining admin" is theoretically more flexible but harder to reason about under concurrent requests. The self-modification ban is conservative but bulletproof: the only way to remove an admin is to have another admin do it.

### `/users/me` instead of `/users/{my_own_id}`
**Decision:** The endpoint for "get the currently authenticated user's profile" is `/users/me`, not parameterized by user ID.
**Alternatives:** Make the client pass their own user ID; combine the two cases at `/users/{id}` with a permission check.
**Why:** Clients shouldn't have to remember their own ID to view their profile. The `/me` convention is standard across mature APIs (GitHub, Stripe, Spotify). It also keeps the authorization model clean: `/users/me` is "any authenticated user, returning *their* row," while `/users/{id}` is "admin only." Different access policies, different endpoints.

### Password change handled inline in user update
**Decision:** Password updates flow through the same `PUT /users/{id}` endpoint as other fields. The endpoint detects a `password` field in the payload, hashes it, and stores the hash separately.
**Alternatives:** A dedicated `POST /users/{id}/change-password` endpoint requiring the old password too.
**Why:** For an MVP with admin-managed accounts, the simpler approach fits — admins reset passwords; users don't manage their own. If self-service password changes become a requirement, we'd add a dedicated `/users/me/change-password` endpoint that requires the current password (because "user knows current password" is a different trust signal than "admin acts on user's behalf").

### Idempotent Python seed script over SQL dump
**Decision:** Demo data is loaded via a Python script that uses our SQLAlchemy models and checks each entity by natural key before insertion.
**Alternatives:** A static `seed_data.sql` file applied with `mysql <`; an Alembic data migration; loading from a CSV/JSON fixture.
**Why:** Three reasons. (1) Demo *users* need bcrypt-hashed passwords, which can't happen in a SQL file without pre-hashing externally. (2) The script must be re-runnable — running it twice should be a no-op, not a constraint violation. The natural-key idempotency pattern handles that cleanly. (3) Using the actual models guarantees the seed data stays valid as the schema evolves: any model change that breaks the seed script catches a real bug. SQL fixtures drift silently as the schema changes around them.

### Streamlit client communicates with FastAPI over HTTP only
**Decision:** The Streamlit frontend makes only HTTP calls to the FastAPI backend. It never connects to MySQL directly.
**Alternatives:** Letting Streamlit query MySQL with its own SQLAlchemy session.
**Why:** This is the boundary that makes the architecture portable. Replacing Streamlit with React, a mobile app, or any other client requires zero changes to the backend — only re-implementing the HTTP calls on the new client. Direct DB access from the UI would couple presentation logic to the schema, replicate auth/RBAC logic across layers, and lose the contract that the API enforces. The slight extra latency of an HTTP hop (microseconds, same Docker network) is irrelevant.