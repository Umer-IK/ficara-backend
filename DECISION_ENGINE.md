# Decision Engine Documentation

## Overview

The Decision Engine is a rule-based system that determines which design artifacts are necessary for a project based on:
1. **Project Type** (frontend, backend, fullstack)
2. **Requirements Text** (keyword analysis)
3. **Existing Artifacts** (avoid re-deciding)

## Artifact Necessity Levels

- **REQUIRED**: Must be generated
- **RECOMMENDED**: Should be generated for completeness
- **OPTIONAL**: Can be generated if needed
- **NOT_NEEDED**: Not applicable for this project

## Base Artifacts by Project Type

### Frontend Projects
| Artifact | Necessity |
|----------|-----------|
| Design Contract | Required |
| Frontend Design | Required |
| User Stories | Recommended |
| Stack Recommendations | Recommended |
| Backend Design | Not Needed |
| State Machine | Optional |

### Backend Projects
| Artifact | Necessity |
|----------|-----------|
| Backend Design | Required |
| User Stories | Recommended |
| Stack Recommendations | Recommended |
| Design Contract | Not Needed |
| Frontend Design | Not Needed |
| State Machine | Optional |

### Fullstack Projects
| Artifact | Necessity |
|----------|-----------|
| Design Contract | Required |
| Frontend Design | Required |
| Backend Design | Required |
| User Stories | Required |
| Stack Recommendations | Recommended |
| State Machine | Optional |

## Conditional Artifacts

### State Machine
**Triggered by keywords:**
- workflow, state, status, payment, order, process
- transition, approval, review, pending, completed
- cancelled, machine, fsm, statemachine

**Example:** "Build a payment processing workflow" → State Machine becomes REQUIRED

### Real-Time Features
**Triggered by keywords:**
- real-time, realtime, live, websocket, notification
- push, streaming, socket.io, sse

**Effect:** Adds real-time architecture recommendation for frontend/fullstack

### Search Features
**Triggered by keywords:**
- search, filter, query, full-text, elasticsearch
- algolia, meilisearch, similarity, vector

**Effect:** Adds search architecture recommendation for backend/fullstack

## Generation Order

Artifacts are generated in dependency order:

1. **User Stories** (no dependencies)
   - Foundation for all other artifacts
   
2. **Design Contract** (no dependencies)
   - Establishes design system
   
3. **Frontend Design** (depends on Design Contract)
   - Uses design guidelines from contract
   
4. **Backend Design** (depends on User Stories)
   - Uses stories for API requirements
   
5. **Stack Recommendations** (depends on Frontend + Backend)
   - Recommends tech based on both sides
   
6. **State Machine** (independent)
   - Generated if needed

## API Endpoints

### Decide Artifacts
```
POST /api/v1/projects/{project_id}/decide-artifacts
```

Request:
```json
{
  "requirements": "Build a real-time dashboard with payment processing..."
}
```

Response:
```json
{
  "artifacts": [
    {
      "artifact_type": "user_stories",
      "necessity": "required",
      "description": "User stories and acceptance criteria"
    },
    {
      "artifact_type": "design_contract",
      "necessity": "required",
      "description": "Design system, branding, and UI guidelines"
    }
  ],
  "generation_order": [
    "user_stories",
    "design_contract",
    "frontend_design",
    "backend_design",
    "stack_recommendations"
  ],
  "total_required": 4,
  "total_recommended": 1
}
```

### Validate Artifacts
```
POST /api/v1/projects/{project_id}/validate-artifacts
```

Response:
```json
{
  "is_valid": true,
  "issues": [],
  "artifacts_count": 5
}
```

### Get Dependencies
```
POST /api/v1/projects/{project_id}/get-dependencies/{artifact_type}
```

Response:
```json
{
  "artifact_type": "frontend_design",
  "dependencies": ["design_contract"],
  "has_dependencies": true
}
```

### Get Artifacts to Regenerate
```
POST /api/v1/projects/{project_id}/artifacts-to-regenerate
```

Request:
```json
{
  "changed_fields": ["description", "project_type"],
  "new_requirements": "Updated requirements text..."
}
```

Response:
```json
{
  "artifacts_to_regenerate": {
    "user_stories": true,
    "design_contract": true,
    "frontend_design": true,
    "backend_design": true,
    "stack_recommendations": false,
    "state_machine": false
  },
  "total_to_regenerate": 4
}
```

## Usage in Orchestration

The decision engine is used at two points:

### 1. Project Creation
When a project is created, run the decision engine to determine initial artifacts:

```python
from app.services import DecisionEngine

artifacts = DecisionEngine.decide_artifacts(
    project_type=ProjectType.FULLSTACK,
    requirements="Build a real-time dashboard...",
)

order = DecisionEngine.get_artifact_generation_order(artifacts)
# Then trigger orchestration to generate artifacts in order
```

### 2. Feature Addition
When a feature is added to existing project:

```python
artifacts = DecisionEngine.decide_artifacts(
    project_type=project.project_type,
    requirements=feature.description,
    existing_artifacts=set(existing_artifact_types)
)

# Only generate new artifacts or update existing ones
```

## Extension Points

### Adding New Keywords
Extend keyword sets in `DecisionEngine`:

```python
STATE_MACHINE_KEYWORDS.add("custom_keyword")
SEARCH_KEYWORDS.add("new_search_term")
```

### Adding Conditional Artifacts
Add new artifact types with conditions:

```python
if DecisionEngine._has_custom_keywords(requirements_lower):
    necessary["custom_artifact"] = ArtifactNecessity.RECOMMENDED
```

### Modifying Base Artifacts
Update base requirements for project types:

```python
BASE_ARTIFACTS[ProjectType.FRONTEND]["new_artifact"] = ArtifactNecessity.OPTIONAL
```

## Testing Decision Engine

Use the `/api/v1/agents/test` endpoint with mock agent:

```bash
curl -X POST http://localhost:8000/api/v1/projects/{project_id}/decide-artifacts \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "requirements": "Build a real-time payment processing system with advanced search"
  }'
```

Expected to trigger:
- State Machine (due to "payment")
- Real-time Architecture (due to "real-time")
- Search Architecture (due to "search")
