# Ficara Backend

FastAPI + PostgreSQL + SQLAlchemy multi-agent system for software design.

## Setup

1. Install dependencies:
```bash
pip install -r requirements.txt
```

2. Create `.env` from `.env.example`:
```bash
cp .env.example .env
```

3. Update database URL and API keys in `.env`:
   - `DATABASE_URL`: PostgreSQL connection string
   - `SECRET_KEY`: JWT secret (change in production)
   - `CLAUDE_API_KEY`, `OPENAI_API_KEY`, `GEMINI_API_KEY`: Optional LLM keys
   - `DEFAULT_LLM_PROVIDER`: Fallback LLM (claude, openai, or gemini)

4. Run migrations:
```bash
alembic upgrade head
```

5. Run development server:
```bash
python main.py
```

Server runs on `http://localhost:8000`

## Deployment

Deploy to Railway:
1. Push to GitHub
2. Connect repo to Railway
3. Set environment variables
4. Railway auto-deploys

## Project Structure

- `app/models/` - SQLAlchemy models
- `app/services/` - Business logic
- `app/agents/` - LLM agent implementations (BaseAgent, ClaudeAgent, OpenAIAgent, GeminiAgent)
- `app/routes/` - FastAPI routes
- `app/schemas/` - Pydantic schemas
- `app/config/` - Configuration (database, settings)
- `app/middleware/` - Custom middleware (JWT, auth)
- `scripts/` - Utility scripts (seed data)
- `alembic/` - Database migrations

## Database Migrations

Create new migration:
```bash
alembic revision --autogenerate -m "description"
```

Apply migrations:
```bash
alembic upgrade head
```

## API Documentation

Once running, visit `http://localhost:8000/docs` for Swagger UI
