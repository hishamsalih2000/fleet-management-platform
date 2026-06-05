# Fleet & Customer Service Management Platform for Energy Monitoring

A containerized backend platform for managing fleets of customer-installed power analyzers (Janitza UMG, Siemens Sentron PAC, ABB, Carlo Gavazzi) and the service contracts wrapped around them.

Built as a master's elective project at Hochschule Offenburg under Prof. J. Bausch, inspired by real-world digital service platforms for energy monitoring (Messklinik and similar).

## Screenshots

### API Documentation
Auto-generated OpenAPI/Swagger interface at `/docs`, including request/response schemas and authentication flow.

![API Docs](./docs/screenshots/api_docs.png)

### Dashboard
Live overview of fleet health, customer count, locations, and active service contracts. Devices in `warning` or `error` state are surfaced immediately.

![Dashboard](./docs/screenshots/dashboard.png)

### Device Management
Filter the fleet by customer, location, or health status. Drill into any device to see its full network configuration, attached interfaces, and expansion modules.

![Devices](./docs/screenshots/devices.png)

### Role-based access in action
Viewers can see the fleet but can't modify it. Admins see the full management interface.

![Add Device Allowed](./docs/screenshots/add_device_admin.png)
![Add Device Not Allowed](./docs/screenshots/add_device_viewer.png)

### Database schema
8 tables with foreign-key relationships, audit timestamps, and soft-delete preservation.

![ER Diagram](./database/er_diagram.png)

## Features

- **Fleet inventory** — track every installed power analyzer with manufacturer, model, network configuration (IP, gateway, MAC, RS-485 settings, Modbus slave ID), firmware version, and live health status.
- **Customer & site management** — customers with multiple physical locations, each location holding multiple devices.
- **Hardware metadata catalog** — device types describe what a model can do (RCM measurement, tariff switching, harmonic order, supported protocols, module slots) extracted from manufacturer manuals.
- **Modular hardware tracking** — expansion modules (RS-485 cards, digital I/O cards) tracked per slot.
- **Interface configuration** — per-device record of which ports (L1/L2/L3, RS-485, etc.) are wired and what they measure.
- **Service contracts** — premium support, data hosting, maintenance, custom reporting; per-customer with start/end dates and active state.
- **Role-based access** — JWT authentication with `admin` and `viewer` roles. Admins manage; viewers read.
- **Audit-safe soft-delete** — devices, customers, and contracts are never permanently removed. Historical data is preserved.
- **Schema migrations** — Alembic-managed; reversible; reviewable in git diffs.
- **One-command setup** — `docker compose up`. Reproducible across any machine running Docker.

## Tech Stack

| Layer | Choice | Why |
|---|---|---|
| Database | MySQL 8 | mature, well-tooled |
| Backend | FastAPI (Python 3.12) | Async-capable, auto-generated OpenAPI docs, strong typing |
| ORM | SQLAlchemy 2.x | Industry standard; integrates with Alembic |
| Migrations | Alembic | Versioned, reversible schema changes |
| Validation | Pydantic v2 | Type-safe request/response schemas |
| Auth | JWT (python-jose) + bcrypt (passlib) | Stateless tokens, properly salted hashes |
| Demo UI | Streamlit | Fast prototyping; talks to API over HTTP |
| Containerization | Docker Compose | Reproducible local development |

Full rationale for each choice (including alternatives considered) is in [`decisions.md`](./decisions.md).

## Quick Start

**Prerequisites:** Docker Desktop. Nothing else needs to be installed locally.

### 1. Configure environment

```bash
cp .env.example .env
```

Open `.env` and set:
- `MYSQL_ROOT_PASSWORD`, `MYSQL_PASSWORD` — pick anything; only used locally
- `JWT_SECRET_KEY` — generate with `python -c "import secrets; print(secrets.token_hex(32))"`

### 2. Start everything

```bash
docker compose up -d --build
```

This brings up MySQL and the FastAPI backend. First build takes a couple of minutes; subsequent starts are instant.

### 3. Apply the database schema

```bash
docker compose exec backend alembic upgrade head
```

### 4. Create the first admin

```bash
docker compose exec -it backend python -m app.scripts.create_admin
```

Follow the prompts to set username, email, and password.

### 5. Load demo data (optional but recommended)

```bash
docker compose exec backend python -m app.scripts.seed_data
```

Populates the database with realistic German energy customers, locations, devices, and service contracts.

### 6. Explore

- API docs: **http://localhost:8000/docs** — interactive Swagger UI
- Health check: http://localhost:8000/health
- MySQL: `localhost:3306` (use the credentials from your `.env`)

Log in via the `/auth/login` endpoint, copy the `access_token` from the response, click "Authorize" at the top of `/docs`, and paste it as `Bearer <token>`.

## Demo Credentials (after seeding)

| Username | Password | Role |
|---|---|---|
| (your bootstrap admin) | (your choice) | admin |
| `carla.admin` | `adminpass123` | admin |
| `alice.viewer` | `viewerpass123` | viewer |
| `bob.viewer` | `viewerpass123` | viewer |

> Change all demo passwords before deploying anywhere reachable from the internet.

## Project Structure
```text
.
├── backend/
│   ├── app/
│   │   ├── main.py              # FastAPI app entry point
│   │   ├── database.py          # SQLAlchemy engine, session factory
│   │   ├── security.py          # bcrypt + JWT utilities
│   │   ├── dependencies.py      # get_current_user, require_admin
│   │   ├── models/              # SQLAlchemy table definitions
│   │   ├── schemas/             # Pydantic request/response schemas
│   │   ├── routers/             # FastAPI route handlers
│   │   └── scripts/             # Bootstrap (create_admin) and seed scripts
│   ├── alembic/
│   │   └── versions/            # Migration files (version-controlled schema)
│   ├── Dockerfile
│   └── requirements.txt
├── database/
│   ├── er_diagram.png           # Entity-relationship diagram
│   └── README.md                # Database documentation
├── frontend/                    # Streamlit demo client (in progress)
├── docker-compose.yml
├── .env.example
├── decisions.md                 # Architecture decision log
└── README.md
```
## API Overview

All endpoints are documented interactively at `/docs`. Highlights:

| Resource | Endpoints | Auth |
|---|---|---|
| `/auth/login` | POST | public |
| `/users` | full CRUD + `/me` | admin (except `/me`) |
| `/customers` | full CRUD | viewer read, admin write |
| `/locations` | full CRUD, filter by customer | viewer read, admin write |
| `/device-types` | full CRUD, filter by manufacturer | viewer read, admin write |
| `/devices` | full CRUD, filter by customer/location/type/health | viewer read, admin write |
| `/device-interfaces` | full CRUD, filter by device | viewer read, admin write |
| `/device-modules` | full CRUD, filter by device | viewer read, admin write |
| `/services` | full CRUD, filter by customer, active only | viewer read, admin write |

## Data Model

8 tables, all with audit timestamps (`created_at`, `updated_at`) and soft-delete (`is_deleted`):

- `users` — accounts with `admin`/`viewer` roles
- `customers` — companies that own devices
- `locations` — physical sites belonging to a customer
- `device_types` — hardware catalog with capabilities (RCM, tariffs, max harmonics, protocols)
- `devices` — installed units, with FKs to type and location
- `device_interfaces` — per-device port configuration (L1, L2, L3, RS-485, etc.)
- `device_modules` — expansion modules per slot
- `services` — customer contracts (Premium Support, Data Hosting, Maintenance, ...)

See [`database/er_diagram.png`](./database/er_diagram.png) for the full schema with relationships.

## Architecture Decisions

Every significant technical choice — and the alternatives considered — is documented in [`decisions.md`](./decisions.md). Topics include:

- Why FastAPI over Flask/Django
- Why Alembic migrations over a single schema file
- Why soft-delete instead of hard delete
- Why bcrypt for passwords
- Why JWT for stateless auth
- Why nested response schemas with `joinedload` (N+1 problem)
- Why router-level auth dependencies
- Why admin lockout protection

## Roadmap

- [x] Database schema with 8 tables, FKs, indexes, soft-delete, audit timestamps
- [x] FastAPI backend with full CRUD across all entities
- [x] Alembic migrations
- [x] JWT authentication with role-based access
- [x] Docker Compose infrastructure
- [x] Idempotent seed data script
- [ ] Streamlit demo client (login + device list + add device)
- [ ] Automated tests (pytest)
- [ ] Cascading soft-delete (when a customer is deleted, hide their locations and devices)
- [ ] Device telemetry ingestion (out of MVP scope; future work)

## Author

Built by Hisham Salih as part of the elective master's course "Applied Data Analysis" at Hochschule Offenburg, Summer Semester 2026.

## License

MIT.
