# GCPD

Gotham City Police Department

## Team Members

| Name              | Student ID  |
| ----------------- | ----------- |
| [Fatemeh Shafiei] | [402110887] |
| [Bahar Barghbani] | [402111034] |
| [Hosein Khansari] | [401105883] |

## Docker Setup

### Setup Environment

```bash
cp .env.example .env
# Edit .env with your values (or use defaults)
```

### Development (with hot-reload)

```bash
docker compose --profile dev up --build
```

### Production

```bash
docker compose up --build
```

### Common Commands

```bash
docker compose down              # Stop all services
docker compose logs -f           # View logs
docker compose exec backend python police_department/manage.py migrate         # Run migrations
docker compose exec backend python police_department/manage.py createsuperuser # Create admin user
docker compose exec db psql -U gcpd_user -d gcpd_db  # Access database
```

### Access

- **Frontend**: http://localhost:5173 (dev) | http://localhost:3000 (prod)
- **Backend**: http://localhost:8000
- **Database**: localhost:5432
