# Ficara Backend - Quick Setup Guide

## Prerequisites
- Python 3.9+
- PostgreSQL 13+
- pip

## Local Development Setup

### 1. Create Virtual Environment
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

### 2. Install Dependencies
```bash
pip install -r requirements.txt
```

### 3. Setup Database
Create PostgreSQL database:
```bash
createdb ficara
createuser ficara_user -P  # Enter password: ficara_password
psql ficara -c "ALTER USER ficara_user CREATEDB;"
```

### 4. Configure Environment
```bash
cp .env.example .env
```

Edit `.env` and update:
- `DATABASE_URL` (if using different credentials)
- `SECRET_KEY` (generate with: `openssl rand -hex 32`)
- API keys (optional for demo)

### 5. Run Migrations
```bash
alembic upgrade head
```

### 6. Seed Demo Data (Optional)
```bash
python scripts/seed.py
```

Output:
```
✓ Database seeded successfully!

Demo Credentials:
  Email: demo@ficara.com
  Password: demo_password_123

Demo Project: Admin Dashboard
  ID: [project-id]
```

### 7. Start Server
```bash
python main.py
```

Server runs on `http://localhost:8000`

## API Documentation
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

## Authentication

All endpoints except `/auth/signup` and `/auth/login` require JWT token.

Include token in header:
```bash
Authorization: Bearer YOUR_JWT_TOKEN
```

## API Endpoints

### Auth
- `POST /api/v1/auth/signup` - Register new user
- `POST /api/v1/auth/login` - Login & get JWT
- `GET /api/v1/auth/me` - Get current user

### Users
- `GET /api/v1/users/{user_id}` - Get user profile

### Organizations
- `POST /api/v1/organizations` - Create organization
- `GET /api/v1/organizations/user` - Get user's organizations
- `GET /api/v1/organizations/{org_id}` - Get organization
- `PATCH /api/v1/organizations/{org_id}` - Update org (admin only)
- `POST /api/v1/organizations/{org_id}/members` - Add member (admin only)
- `DELETE /api/v1/organizations/{org_id}/members/{user_id}` - Remove member (admin only)
- `PATCH /api/v1/organizations/{org_id}/members/{user_id}/role` - Update member role (admin only)

### Projects
- `POST /api/v1/projects` - Create personal project
- `POST /api/v1/organizations/{org_id}/projects` - Create org project
- `GET /api/v1/projects/me` - Get all accessible projects
- `GET /api/v1/projects/{project_id}` - Get project
- `PATCH /api/v1/projects/{project_id}` - Update project (owner or org admin only)
- `DELETE /api/v1/projects/{project_id}` - Delete project (owner or org admin only)
- `POST /api/v1/projects/{project_id}/archive` - Archive project (owner or org admin only)
- `GET /api/v1/organizations/{org_id}/projects` - Get org projects

### Features
- `POST /api/v1/projects/{project_id}/features` - Create feature
- `GET /api/v1/projects/{project_id}/features` - Get features
- `GET /api/v1/projects/{project_id}/features/{feature_id}` - Get feature
- `PATCH /api/v1/projects/{project_id}/features/{feature_id}` - Update feature
- `DELETE /api/v1/projects/{project_id}/features/{feature_id}` - Delete feature

### Artifacts
- `POST /api/v1/projects/{project_id}/artifacts` - Create artifact
- `GET /api/v1/projects/{project_id}/artifacts` - Get artifacts
- `GET /api/v1/projects/{project_id}/artifacts/{artifact_id}` - Get artifact
- `PATCH /api/v1/projects/{project_id}/artifacts/{artifact_id}` - Update artifact (creates version)
- `DELETE /api/v1/projects/{project_id}/artifacts/{artifact_id}` - Delete artifact
- `GET /api/v1/projects/{project_id}/artifacts/{artifact_id}/versions` - Get all versions
- `GET /api/v1/projects/{project_id}/artifacts/{artifact_id}/versions/{version}` - Get specific version
- `POST /api/v1/projects/{project_id}/artifacts/{artifact_id}/revert/{version}` - Revert to version

## Example Workflow

### 1. Signup
```bash
curl -X POST "http://localhost:8000/api/v1/auth/signup" \
  -H "Content-Type: application/json" \
  -d '{
    "email": "user@example.com",
    "username": "johndoe",
    "full_name": "John Doe",
    "password": "secure_password_123"
  }'
```

### 2. Login
```bash
curl -X POST "http://localhost:8000/api/v1/auth/login" \
  -H "Content-Type: application/json" \
  -d '{
    "email": "user@example.com",
    "password": "secure_password_123"
  }'
```

Save the `access_token` from response.

### 3. Create Organization
```bash
TOKEN="your_access_token"
curl -X POST "http://localhost:8000/api/v1/organizations" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "My Company",
    "description": "My awesome company"
  }'
```

### 4. Create Project
```bash
ORG_ID="org_id_from_previous_response"
curl -X POST "http://localhost:8000/api/v1/organizations/$ORG_ID/projects" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Admin Dashboard",
    "description": "Modern admin dashboard",
    "project_type": "fullstack"
  }'
```

### 5. Create Feature
```bash
PROJECT_ID="project_id_from_previous_response"
curl -X POST "http://localhost:8000/api/v1/projects/$PROJECT_ID/features" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "User Authentication",
    "description": "Email/password login"
  }'
```

### 6. Create Artifact
```bash
curl -X POST "http://localhost:8000/api/v1/projects/$PROJECT_ID/artifacts" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "type": "design_contract",
    "content": {
      "brandingGuidelines": {
        "colorPalette": {
          "primary": "#6366F1"
        }
      },
      "productVibe": "Modern SaaS"
    },
    "summary": "Design contract for dashboard"
  }'
```

## Database Migrations

Create new migration:
```bash
alembic revision --autogenerate -m "description"
```

Apply migrations:
```bash
alembic upgrade head
```

Rollback one migration:
```bash
alembic downgrade -1
```

## Troubleshooting

**PostgreSQL connection error:**
- Verify PostgreSQL is running
- Check `DATABASE_URL` in `.env`

**Migration errors:**
- Ensure database exists
- Run: `alembic upgrade head`

**JWT token errors:**
- Regenerate `SECRET_KEY` in `.env`
- Token expires after 30 minutes by default

## Project Structure
```
ficara-backend/
├── app/
│   ├── models/          # SQLAlchemy models
│   ├── services/        # Business logic
│   ├── agents/          # LLM agents (placeholder)
│   ├── routes/          # FastAPI routes
│   ├── schemas/         # Pydantic validation
│   ├── config/          # Settings, database, security
│   └── middleware/      # Auth, permissions
├── alembic/             # Database migrations
├── scripts/             # Utilities (seed, etc.)
└── main.py              # FastAPI app entrypoint
```

## Next Steps
1. ✓ Backend foundation (Step 2)
2. ✓ Auth & organizations (Step 3)
3. ✓ Projects, features, artifacts (Step 4)
4. → Agent abstraction layer (Step 5)
5. → Decision engine (Step 6)
6. → Orchestration service (Step 7)
