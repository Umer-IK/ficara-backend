# Complete Ficara Workflow Documentation

## Overview

Ficara uses a multi-agent orchestration system to generate software design artifacts. The workflow transforms project requirements into comprehensive design specifications through agent collaboration.

## System Architecture

```
┌──────────────────────────────────────────────────────────┐
│                      Frontend (Next.js)                   │
│  - Project creation UI                                   │
│  - Artifact visualization                                │
│  - Real-time progress tracking                           │
└──────────────┬───────────────────────────────────────────┘
               │
               │ REST API
               │
┌──────────────▼───────────────────────────────────────────┐
│                     Backend (FastAPI)                     │
│  ┌─────────────────────────────────────────────────────┐ │
│  │         Authentication & Authorization              │ │
│  │  - JWT-based auth                                   │ │
│  │  - Role-based access (admin/editor/viewer)          │ │
│  │  - Multi-org support                                │ │
│  └─────────────────────────────────────────────────────┘ │
│  ┌─────────────────────────────────────────────────────┐ │
│  │            Core Business Logic                      │ │
│  │  ├─ Decision Engine (rule-based)                    │ │
│  │  ├─ Orchestration Service (agent coordination)      │ │
│  │  ├─ Agent Abstraction Layer (LLM integration)       │ │
│  │  └─ Project/Artifact Management                     │ │
│  └─────────────────────────────────────────────────────┘ │
└──────────────┬───────────────────────────────────────────┘
               │
          Database & Storage
               │
┌──────────────▼───────────────────────────────────────────┐
│              PostgreSQL + Artifact Storage                │
│  - Users, Organizations, Projects                        │
│  - Artifacts, Versions, History                          │
└──────────────────────────────────────────────────────────┘
```

## Complete User Workflow

### Step 1: User Registration & Organization Setup

```bash
# 1. Sign up
curl -X POST http://localhost:8000/api/v1/auth/signup \
  -d '{
    "email": "user@company.com",
    "username": "johndoe",
    "password": "secure_pass"
  }'

# Returns: JWT token + user info

# 2. Create organization
curl -X POST http://localhost:8000/api/v1/organizations \
  -H "Authorization: Bearer $TOKEN" \
  -d '{
    "name": "My Company",
    "description": "Our awesome company"
  }'

# Returns: org_id
```

### Step 2: Project Creation

```bash
# 3. Create project
curl -X POST http://localhost:8000/api/v1/organizations/$ORG_ID/projects \
  -H "Authorization: Bearer $TOKEN" \
  -d '{
    "name": "Admin Dashboard",
    "description": "Real-time analytics dashboard with payment processing",
    "project_type": "fullstack"
  }'

# Returns: project_id
```

### Step 3: Preview Execution Plan

```bash
# 4. See what artifacts will be generated
curl -X POST http://localhost:8000/api/v1/projects/$PROJECT_ID/plan-artifacts \
  -H "Authorization: Bearer $TOKEN"

# Returns:
# {
#   "execution_order": [
#     "user_stories",
#     "design_contract",
#     "frontend_design",
#     "backend_design",
#     "stack_recommendations"
#   ],
#   "dependencies": {...}
# }
```

### Step 4: Generate Artifacts

```bash
# 5. Trigger generation
curl -X POST http://localhost:8000/api/v1/projects/$PROJECT_ID/generate-artifacts \
  -H "Authorization: Bearer $TOKEN" \
  -d '{"use_mock": true}'

# Returns:
# {
#   "status": "completed",
#   "results": [
#     {
#       "artifact_type": "user_stories",
#       "status": "completed",
#       "tokens_used": 2500,
#       "cost_estimate": 0.0075
#     },
#     ...
#   ],
#   "summary": {
#     "total_cost": 0.0375,
#     "success_rate": 1.0,
#     ...
#   }
# }
```

### Step 5: View & Edit Artifacts

```bash
# 6. Get all project artifacts
curl http://localhost:8000/api/v1/projects/$PROJECT_ID/artifacts \
  -H "Authorization: Bearer $TOKEN"

# 7. Get specific artifact
curl http://localhost:8000/api/v1/projects/$PROJECT_ID/artifacts/$ARTIFACT_ID \
  -H "Authorization: Bearer $TOKEN"

# 8. Edit artifact (user-generated changes)
curl -X PATCH http://localhost:8000/api/v1/projects/$PROJECT_ID/artifacts/$ARTIFACT_ID \
  -H "Authorization: Bearer $TOKEN" \
  -d '{"content": {...updated json...}}'

# Returns: updated artifact (new version created)
```

### Step 6: View Version History

```bash
# 9. Get artifact versions
curl http://localhost:8000/api/v1/projects/$PROJECT_ID/artifacts/$ARTIFACT_ID/versions \
  -H "Authorization: Bearer $TOKEN"

# 10. Get specific version
curl http://localhost:8000/api/v1/projects/$PROJECT_ID/artifacts/$ARTIFACT_ID/versions/1 \
  -H "Authorization: Bearer $TOKEN"

# 11. Revert to previous version
curl -X POST http://localhost:8000/api/v1/projects/$PROJECT_ID/artifacts/$ARTIFACT_ID/revert/1 \
  -H "Authorization: Bearer $TOKEN"
```

### Step 7: Add Features & Regenerate

```bash
# 12. Add new feature
curl -X POST http://localhost:8000/api/v1/projects/$PROJECT_ID/features \
  -H "Authorization: Bearer $TOKEN" \
  -d '{
    "name": "Two-Factor Authentication",
    "description": "Add 2FA support for accounts"
  }'

# Returns: feature_id

# 13. Regenerate affected artifacts
curl -X POST http://localhost:8000/api/v1/projects/$PROJECT_ID/decide-artifacts \
  -H "Authorization: Bearer $TOKEN" \
  -d '{"requirements": "Add 2FA support..."}'

# 14. Regenerate specific artifact
curl -X POST http://localhost:8000/api/v1/projects/$PROJECT_ID/regenerate-artifact/backend_design \
  -H "Authorization: Bearer $TOKEN"
```

### Step 8: Export & Download

```bash
# 15. Export as PDF (future)
curl http://localhost:8000/api/v1/projects/$PROJECT_ID/export/pdf \
  -H "Authorization: Bearer $TOKEN" \
  --output artifacts.pdf

# 16. Export as JSON
curl http://localhost:8000/api/v1/projects/$PROJECT_ID/export/json \
  -H "Authorization: Bearer $TOKEN" \
  --output artifacts.json
```

## Decision Engine Flow

```
Project Requirements
        │
        ▼
Analyze Project Type
├─ Frontend only
├─ Backend only
└─ Fullstack
        │
        ▼
Analyze Requirements Text
├─ Contains "workflow" / "payment" → State Machine
├─ Contains "real-time" / "websocket" → Real-time Architecture
├─ Contains "search" / "elasticsearch" → Search Architecture
└─ ...
        │
        ▼
Build Artifact Decisions
├─ User Stories (REQUIRED/RECOMMENDED)
├─ Design Contract (REQUIRED/NOT_NEEDED)
├─ Frontend Design (REQUIRED/OPTIONAL)
├─ Backend Design (REQUIRED/OPTIONAL)
├─ Stack Recommendations (RECOMMENDED)
└─ State Machine (OPTIONAL/REQUIRED)
        │
        ▼
Determine Generation Order
├─ User Stories (no deps)
├─ Design Contract (no deps)
├─ Frontend Design (depends: Design Contract)
├─ Backend Design (depends: User Stories)
├─ Stack Recommendations (depends: Frontend + Backend)
└─ State Machine (no deps)
```

## Orchestration Flow

```
For each artifact in execution order:

1. Check Dependencies
   └─ If not satisfied → SKIP with error
   
2. Get Agent
   ├─ Detect LLM provider (User > Org > Env default)
   └─ Create role-based agent (Designer, Backend, etc.)

3. Build Prompt
   ├─ Agent role + system prompt
   ├─ Project requirements
   └─ Previous artifacts as context

4. Execute Agent
   ├─ Call LLM API
   ├─ Get response
   └─ Track tokens & cost

5. Validate Response
   ├─ Parse JSON
   ├─ Validate against schema
   └─ Check for errors

6. Save Artifact
   ├─ Create new artifact or update existing
   ├─ Increment version
   └─ Store in database

7. Report Progress
   └─ Send progress callback to frontend
```

## Agent Roles & Responsibilities

### Designer Agent
- **Input**: Branding guidelines, company vibe, design requirements
- **Output**: Design Contract (colors, typography, components, layouts)
- **System Prompt**: "You are an expert UI/UX designer..."

### Product Agent
- **Input**: Behavioral requirements, product goals
- **Output**: User Stories (with acceptance criteria)
- **System Prompt**: "You are a product manager..."

### Tech Lead Agent
- **Input**: Project requirements, architecture decisions
- **Output**: Architecture recommendations
- **System Prompt**: "You are a technical architect..."

### Frontend Agent
- **Input**: Design contract, user stories
- **Output**: Frontend Design (layouts, components, flows)
- **System Prompt**: "You are a frontend engineer..."

### Backend Agent
- **Input**: User stories, API requirements
- **Output**: Backend Design (API, schema, ER diagram)
- **System Prompt**: "You are a backend engineer..."

### Stack Agent
- **Input**: Frontend design, backend design
- **Output**: Stack Recommendations (frameworks, libraries, tools)
- **System Prompt**: "You are a technology strategist..."

### Critic Agent
- **Input**: All generated artifacts
- **Output**: Issues and improvement suggestions
- **System Prompt**: "You are a quality assurance agent..."

## Data Models

### Project
```
- id: UUID
- name: string
- description: text
- project_type: enum (frontend/backend/fullstack)
- owner_id: UUID (user)
- organization_id: UUID (optional)
- status: enum (active/archived/deleted)
- created_at, updated_at
```

### Artifact
```
- id: UUID
- project_id: UUID
- type: enum (user_stories/design_contract/frontend_design/...)
- status: enum (draft/accepted/archived)
- version: integer
- content: JSON (the actual artifact)
- summary: text (for downstream agents)
- created_by: string (agent name)
- created_at, updated_at
```

### ArtifactVersion
```
- id: UUID
- artifact_id: UUID
- version: integer
- content: JSON (full artifact)
- created_by: string
- created_at
```

## Cost Estimation

Based on token usage and LLM pricing:

### Claude 3.5 Sonnet
- Input: $3 per million tokens
- Output: $15 per million tokens
- Typical artifact: 2500 input tokens + 1000 output tokens ≈ $0.023

### OpenAI GPT-4
- Input: $10 per million tokens
- Output: $30 per million tokens
- Typical artifact: 2500 input tokens + 1000 output tokens ≈ $0.055

### Google Gemini
- Input: $1.25 per million tokens
- Output: $5 per million tokens
- Typical artifact: 2500 input tokens + 1000 output tokens ≈ $0.009

### Full Project Cost (5 artifacts, mock agents)
- **Mock**: $0 (for demo)
- **Claude**: ~$0.12
- **OpenAI**: ~$0.28
- **Gemini**: ~$0.05

## Error Handling

### Design-Time Errors
- Missing required fields in artifact
- Invalid enum values
- Circular dependencies

### Execution-Time Errors
- LLM API timeout
- Rate limiting
- Invalid JSON response
- Missing dependencies

### User Errors
- Invalid project type
- Missing requirements
- Incomplete form fields

All errors are caught and reported with helpful messages.

## Performance Characteristics

| Operation | Time | Notes |
|---|---|---|
| Create project | 50ms | DB insert |
| Plan artifacts | 100ms | Decision engine |
| Generate full project (mock) | 500ms | 5 artifacts × ~100ms each |
| Generate full project (real) | 15-30s | Depends on LLM API latency |
| Regenerate single artifact | 2-5s | Real LLM |

## Security & Access Control

- JWT-based authentication
- Role-based authorization (admin/editor/viewer)
- Organization isolation
- Project owner permissions
- Audit trails (who modified what)

## Next Steps

After backend is complete:

1. ✓ Backend foundation
2. ✓ Authentication & Authorization
3. ✓ Project & Artifact CRUD
4. ✓ Agent Abstraction Layer
5. ✓ Decision Engine
6. ✓ Orchestration Service
7. **→ Frontend Implementation (Step 8)**
8. → Integration Testing
9. → Deployment
10. → Demo & Polish
