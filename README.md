# Fleet & Customer Service Management Platform for Energy Monitoring

A containerized full-stack platform for managing fleets of customer-installed power analyzers (Janitza UMG, Siemens Sentron PAC, ABB, Carlo Gavazzi) and the service contracts wrapped around them.

Developed as a project at **Hochschule Offenburg** in collaboration with a German energy-monitoring services provider, intended for adoption as their operational fleet management system.

A portfolio instance has been deployed to **Microsoft Azure (Germany West Central / Frankfurt)** to validate the architecture's cloud-readiness, see [Cloud Deployment](#cloud-deployment) below.

## Screenshots

### API Documentation
Auto-generated OpenAPI/Swagger interface at `/docs`, including request/response schemas and authentication flow. Shown here served from the live Azure deployment.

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
- **Cloud-ready** — full stack deployed to Microsoft Azure (Container Apps + managed MySQL + private container registry).

## Tech Stack

| Layer | Choice | Why |
|---|---|---|
| Database | MySQL 8 | Mature, well-tooled |
| Backend | FastAPI (Python 3.12) | Async-capable, auto-generated OpenAPI docs, strong typing |
| ORM | SQLAlchemy 2.x | Industry standard; integrates with Alembic |
| Migrations | Alembic | Versioned, reversible schema changes |
| Validation | Pydantic v2 | Type-safe request/response schemas |
| Auth | JWT (python-jose) + bcrypt (passlib) | Stateless tokens, properly salted hashes |
| Demo UI | Streamlit | Fast prototyping; talks to API over HTTP |
| Containerization | Docker Compose | Reproducible local development |
| Cloud | Microsoft Azure (Container Apps, Database for MySQL Flexible Server, Container Registry) | Managed services; HTTPS by default; one-command teardown |

## Cloud Deployment

A portfolio instance was deployed to **Microsoft Azure (Germany West Central / Frankfurt)** to validate the architecture's cloud-readiness and demonstrate operation outside the local Docker environment.

### Architecture

```mermaid
flowchart LR
    Browser([User Browser])

    subgraph Azure["Azure — Germany West Central"]
        Frontend["Container App<br/>Streamlit Frontend<br/>:8501"]
        Backend["Container App<br/>FastAPI Backend<br/>:8000"]
        DB[("Azure Database for MySQL<br/>Flexible Server")]
        ACR[/"Container Registry<br/>acrfleetmgmt"/]
    end

    Browser -->|HTTPS| Frontend
    Frontend -->|HTTPS REST| Backend
    Backend -->|TLS 3306| DB
    ACR -.->|pulls images| Frontend
    ACR -.->|pulls images| Backend

    classDef azure fill:#e7f0ff,stroke:#0078d4,stroke-width:2px
    class Frontend,Backend,DB,ACR azure
```

### Local → Cloud mapping

| Local | Cloud |
|---|---|
| MySQL container | Azure Database for MySQL Flexible Server (Burstable B1ms) |
| FastAPI container | Azure Container App (`ca-fleetmgmt-backend`) |
| Streamlit container | Azure Container App (`ca-fleetmgmt-frontend`) |
| Local Docker build | Azure Container Registry (`acrfleetmgmt.azurecr.io`) |
| `docker-compose.yml` | Azure resource group (`rg-fleetmgmt-prod`) |

### Highlights

- **Single resource group** holds the entire stack — single-command teardown via `az group delete`.
- **Private container registry** — images authenticated against the Azure subscription, not Docker Hub.
- **Managed database** — Azure handles patching, backups, and high availability; application code is unchanged from local.
- **HTTPS by default** — Container Apps issues TLS certificates automatically; no manual cert management.
- **Auto-scaling** — both Container Apps configured with `min-replicas 1, max-replicas 2`.


### Deployment screenshots

![Azure resource group](./docs/screenshots/cloud/azure_resource_group.png)
*All resources in a single resource group, ready for one-command teardown.*

![Container App overview](./docs/screenshots/cloud/container_app_overview.png)
*Backend Container App running with public HTTPS ingress on the `germanywestcentral.azurecontainerapps.io` domain.*

## Quick Start (Local Development)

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

This brings up MySQL, the FastAPI backend, and the Streamlit frontend. First build takes a couple of minutes; subsequent starts are instant.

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

- Streamlit UI: **http://localhost:8501**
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
├── frontend/
│   ├── streamlit_app.py         # Streamlit demo client
│   ├── Dockerfile
│   └── requirements.txt
├── database/
│   ├── er_diagram.png           # Entity-relationship diagram
│   └── README.md                # Database documentation
├── docs/
│   ├── deployment.md            # Step-by-step Azure deployment commands
│   └── screenshots/             # README screenshots (local + cloud/)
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



## Roadmap

- [x] Database schema with 8 tables, FKs, indexes, soft-delete, audit timestamps
- [x] FastAPI backend with full CRUD across all entities
- [x] Alembic migrations
- [x] JWT authentication with role-based access
- [x] Docker Compose infrastructure
- [x] Idempotent seed data script
- [x] Streamlit demo client (dashboard + device management + role-aware UI)
- [x] **Deployment to Microsoft Azure (Container Apps + managed MySQL + Container Registry)**
- [ ] Infrastructure as Code (Bicep) for one-command redeployment
- [ ] Internal-only backend ingress with frontend as the sole public surface
- [ ] Azure Key Vault for secret management (currently via env vars)
- [ ] Managed identity for ACR pulls (currently admin credentials)
- [ ] Automated tests (pytest)
- [ ] Cascading soft-delete (when a customer is deleted, hide their locations and devices)
- [ ] Device telemetry ingestion (out of MVP scope; future work)