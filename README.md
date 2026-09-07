# GCPD — Gotham City Police Department

A full-stack police case-management platform for coordinating complaints, investigations, evidence, interrogations, trials, rewards, and payments.

![React](https://img.shields.io/badge/React-19-61DAFB?logo=react&logoColor=white)
![TypeScript](https://img.shields.io/badge/TypeScript-5.9-3178C6?logo=typescript&logoColor=white)
![Django](https://img.shields.io/badge/Django-6.0-092E20?logo=django&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-4169E1?logo=postgresql&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?logo=docker&logoColor=white)

## Overview

GCPD digitizes the lifecycle of police work, from a citizen's initial complaint to investigation, suspect management, interrogation, and trial. It combines a role-aware React interface with a Django REST API and PostgreSQL database.

The application was created as a three-person Web Programming course project. Its workflows and access rules model the responsibilities of citizens, cadets, police officers, detectives, sergeants, captains, the police chief, coroners, judges, and administrators.

## Key Features

- **Authentication and authorization** — JWT authentication, automatic token refresh, and login using a username, email, phone number, or national ID.
- **Dynamic role-based access control** — configurable roles and granular Django permissions, including user-role assignment through the admin interface.
- **Role-aware dashboard** — modules and actions change according to the signed-in user's responsibilities.
- **Complaint workflow** — citizen submission, cadet and officer review, return notes, resubmission, and conversion into a case.
- **Case management** — complaint-based and crime-scene cases, staff assignments, public/private visibility, status history, complainant requests, and suspect tracking.
- **Evidence management** — testimony, biological, vehicle, identification, and general evidence with file attachments and coroner review.
- **Detective board** — visual investigation boards with positioned items, connections, drag-and-drop editing, and PNG export.
- **Interrogations** — role-limited queues, guilt scoring, review notes, and captain/chief decisions.
- **Trials** — judge assignments, complete case dossiers, verdict submission, and trial-status tracking.
- **Intensive pursuit** — wanted-suspect prioritization based on crime severity and pursuit duration.
- **Rewards** — informant reports, multi-stage officer/detective review, reward issuance, and code validation.
- **Payments** — bail and fine records, payment callbacks, verification, and statistics.
- **API documentation** — generated OpenAPI schema with Swagger UI and ReDoc.
- **Reproducible environment** — Docker Compose services, seeded roles, demo accounts, and sample workflow data.

## System Architecture

```mermaid
flowchart LR
    U[User] --> F[React + TypeScript]
    F -->|JWT / REST| B[Django REST Framework]
    B --> A[Accounts and RBAC]
    B --> C[Complaints and Cases]
    B --> E[Evidence and Boards]
    B --> I[Interrogations and Trials]
    B --> R[Rewards and Payments]
    A --> D[(PostgreSQL)]
    C --> D
    E --> D
    I --> D
    R --> D
```

## Technology Stack

| Layer | Technologies |
| --- | --- |
| Frontend | React 19, TypeScript, Vite, React Router, Ant Design, Tailwind CSS |
| Client state and API | Zustand, Fetch API, Axios |
| Backend | Python 3.12, Django 6, Django REST Framework |
| Authentication | Simple JWT and a custom flexible-login backend |
| API documentation | drf-spectacular, OpenAPI, Swagger UI, ReDoc |
| Database | PostgreSQL 16 |
| Testing | Vitest, Testing Library, Django test framework |
| Infrastructure | Docker and Docker Compose |

## Quick Start with Docker

### Prerequisites

- Docker Engine or Docker Desktop
- Docker Compose v2

### 1. Clone the repository

```bash
git clone https://github.com/Fatemeh-shafiei/GCPD.git
cd GCPD
```

### 2. Start the application

The Compose file contains development-safe defaults, so an `.env` file is optional for local evaluation.

```bash
docker compose up --build
```

On its first start, the backend applies database migrations, bootstraps the role and permission mappings, and creates demo users with sample workflow data.

### 3. Open the services

| Service | URL |
| --- | --- |
| Web application | [http://localhost:3000](http://localhost:3000) |
| REST API | [http://localhost:8000/api/](http://localhost:8000/api/) |
| Swagger UI | [http://localhost:8000/api/schema/swagger-ui/](http://localhost:8000/api/schema/swagger-ui/) |
| ReDoc | [http://localhost:8000/api/schema/redoc/](http://localhost:8000/api/schema/redoc/) |
| Django admin | [http://localhost:8000/admin/](http://localhost:8000/admin/) |

### Frontend hot reload

Start the development profile and open [http://localhost:5173](http://localhost:5173):

```bash
docker compose --profile dev up --build
```

## Demo Accounts

The Docker startup process creates the following local-only accounts:

| Role | Username | Password |
| --- | --- | --- |
| System administrator | `admin_user` | `admin123` |
| Police chief | `chief_user` | `chief123` |
| Captain | `captain_user` | `captain123` |
| Sergeant | `sergeant_user` | `sergeant123` |
| Detective | `detective_user` | `detective123` |
| Police officer | `officer_user` | `officer123` |
| Patrol officer | `patrol_user` | `patrol123` |
| Cadet | `cadet_user` | `cadet123` |
| Citizen | `citizen_user` | `citizen123` |
| Judge | `judge_user` | `judge123` |
| Coroner | `coroner_user` | `coroner123` |

> [!WARNING]
> These credentials and the default Compose settings are intended only for local development and demonstrations. Replace every secret and disable debug mode before deploying the application.

## Configuration

Docker Compose provides defaults for local use. To override them, create a root `.env` file with values such as:

```dotenv
SECRET_KEY=replace-this-value
DEBUG=True
ALLOWED_HOSTS=localhost,127.0.0.1,backend,0.0.0.0
DB_NAME=gcpd_db
DB_USER=gcpd_user
DB_PASSWORD=gcpd_password
DB_HOST=db
DB_PORT=5432
```

When running the backend outside Docker, set `DB_HOST=localhost`. The frontend uses `http://localhost:8000/api` by default; it can be changed with `VITE_API_BASE_URL`.

## Local Development Without Docker

### Backend

The backend requires Python 3.12 and a running PostgreSQL instance matching the values in the root `.env` file.

```bash
cd backend
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

cd police_department
python manage.py migrate
python manage.py bootstrap_roles
python manage.py create_test_users --with-data
python manage.py runserver
```

### Frontend

The frontend requires Node.js 20 or newer.

```bash
cd frontend
npm install
npm run dev
```

## Testing and Quality Checks

### Frontend

```bash
cd frontend
npm test
npm run lint
npm run build
```

### Backend

With the Docker services running:

```bash
docker compose exec backend python police_department/manage.py test
```

Or from an activated local virtual environment:

```bash
cd backend/police_department
python manage.py test
```

## API Modules

| Prefix | Responsibility |
| --- | --- |
| `/api/accounts/` | Registration, login, profiles, roles, permissions, and user administration |
| `/api/complaints/` | Complaint submission, assignment, review, and resubmission |
| `/api/cases/` | Cases, staff assignments, complainant requests, suspects, and arrests |
| `/api/evidence/` | Evidence creation, attachments, case evidence, and coroner review |
| `/api/board/` | Detective boards, board items, and connections |
| `/api/interrogations/` | Interrogation queues, details, scores, and decisions |
| `/api/trials/` | Judge queues, case dossiers, and verdicts |
| `/api/rewards/` | Informant reports, reviews, rewards, and validation codes |
| `/api/payments/` | Bail/fine payments, callbacks, verification, and statistics |

For the full request and response schemas, use the running application's Swagger UI or ReDoc pages.

## Project Structure

```text
GCPD/
├── backend/
│   ├── police_department/
│   │   ├── apps/
│   │   │   ├── accounts/
│   │   │   ├── board/
│   │   │   ├── cases/
│   │   │   ├── complaints/
│   │   │   ├── evidence/
│   │   │   ├── interrogations/
│   │   │   ├── payments/
│   │   │   ├── rewards/
│   │   │   └── trials/
│   │   └── police_department/
│   ├── Dockerfile
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── features/
│   │   ├── layouts/
│   │   ├── pages/
│   │   ├── store/
│   │   └── types/
│   ├── Dockerfile
│   └── package.json
├── docker-compose.yml
└── README.md
```

## Useful Commands

```bash
# Stop the stack
docker compose down

# Follow service logs
docker compose logs -f

# Rebuild one service
docker compose up --build backend

# Apply migrations
docker compose exec backend python police_department/manage.py migrate

# Recreate roles and permissions
docker compose exec backend python police_department/manage.py bootstrap_roles

# Create an administrator manually
docker compose exec backend python police_department/manage.py createsuperuser

# Open a PostgreSQL shell
docker compose exec db psql -U gcpd_user -d gcpd_db
```

## Project Documentation

- [Original project specification](./PROJECT.md)
- [Frontend/backend contracts](./CONTRACTS.md)
- [Data model design](./backend/model_design/MODEL_DESIGN_DOC.md)
- [Course assignment PDF](./WP-F2025-Project.pdf)

## Team

| Team member | Student ID |
| --- | --- |
| Fatemeh Shafiei | 402110887 |
| Bahar Barghbani | 402111034 |
| Hosein Khansari | 401105883 |

---

Developed as an academic project for the Fall 2025 Web Programming course.
