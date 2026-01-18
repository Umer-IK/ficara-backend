# Orchestration Service Documentation

## Overview

The Orchestration Service coordinates agent execution to generate design artifacts. It:

1. **Decides** which artifacts are necessary (via DecisionEngine)
2. **Plans** execution order respecting dependencies
3. **Executes** agents in parallel/sequence
4. **Saves** generated artifacts to database
5. **Provides** progress tracking and error handling

## Workflow

```
┌─────────────────────────────────────────────────────┐
│ User triggers artifact generation                    │
└────────────┬────────────────────────────────────────┘
             │
             ▼
┌─────────────────────────────────────────────────────┐
│ DecisionEngine decides necessary artifacts           │
└────────────┬────────────────────────────────────────┘
             │
             ▼
┌─────────────────────────────────────────────────────┐
│ OrchestrationService creates execution plan         │
│ - Analyzes dependencies                              │
│ - Determines optimal order                           │
│ - Maps artifacts to agents                           │
└────────────┬────────────────────────────────────────┘
             │
             ▼
┌─────────────────────────────────────────────────────┐
│ For each artifact in execution order:                │
│ 1. Check dependencies are satisfied                  │
│ 2. Get appropriate agent (role + LLM)                │
│ 3. Build prompt with context                         │
│ 4. Execute agent                                     │
│ 5. Validate JSON output                              │
│ 6. Save to database                                  │
└────────────┬────────────────────────────────────────┘
             │
             ▼
┌─────────────────────────────────────────────────────┐
│ Return results + execution summary                   │
└─────────────────────────────────────────────────────┘
```

## Execution Flow

### 1. Plan Creation

```python
plan = OrchestrationService.create_orchestration_plan(
    project_id=project_id,
    project_type=ProjectType.FULLSTACK,
    requirements="Build a dashboard...",
    existing_artifacts={existing_artifact_types}
)

# plan.execution_order = [
#     user_stories,
#     design_contract,
#     frontend_design,
#     backend_design,
#     stack_recommendations
# ]

# plan.dependencies = {
#     frontend_design: {design_contract},
#     backend_design: {user_stories},
#     stack_recommendations: {frontend_design, backend_design}
# }
```

### 2. Execution

```python
results = await OrchestrationService.execute_plan(
    plan=plan,
    db=db,
    user_id=user_id,
    org_id=org_id,
    use_mock=True,  # Use mock agents for demo
    requirements="Build a dashboard...",
    existing_artifacts={...}
)

# results = [
#     AgentExecutionResult(...),  # user_stories
#     AgentExecutionResult(...),  # design_contract
#     AgentExecutionResult(...),  # frontend_design
#     ...
# ]
```

### 3. Agent Role Mapping

| Artifact Type | Agent Role | Responsibility |
|---|---|---|
| user_stories | Product | Transform requirements into stories |
| design_contract | Designer | Create design system & guidelines |
| frontend_design | Frontend | Design layouts & components |
| backend_design | Backend | Design API & database schema |
| stack_recommendations | Stack | Recommend tech choices |
| state_machine | Backend | Design workflow states |

## API Endpoints

### Plan Artifacts (Preview)
```
POST /api/v1/projects/{project_id}/plan-artifacts
```

Response:
```json
{
  "project_id": "...",
  "project_type": "fullstack",
  "total_artifacts": 5,
  "execution_order": [
    "user_stories",
    "design_contract",
    "frontend_design",
    "backend_design",
    "stack_recommendations"
  ],
  "dependencies": {
    "frontend_design": ["design_contract"],
    "backend_design": ["user_stories"],
    "stack_recommendations": ["frontend_design", "backend_design"]
  },
  "existing_artifacts": []
}
```

### Generate Artifacts
```
POST /api/v1/projects/{project_id}/generate-artifacts
```

Request:
```json
{
  "use_mock": true,
  "include_recommended": true
}
```

Response:
```json
{
  "project_id": "...",
  "status": "completed",
  "plan": {
    "total_artifacts": 5,
    "execution_order": ["user_stories", "design_contract", ...],
    "dependencies": {...}
  },
  "results": [
    {
      "artifact_type": "user_stories",
      "agent_role": "product",
      "status": "completed",
      "tokens_used": 2500,
      "cost_estimate": 0.0075,
      "duration_seconds": 3.2,
      "error": null
    },
    ...
  ],
  "summary": {
    "total_artifacts": 5,
    "completed": 5,
    "failed": 0,
    "skipped": 0,
    "success_rate": 1.0,
    "total_tokens": 12500,
    "total_cost": 0.0375,
    "total_duration_seconds": 18.5,
    "failed_artifacts": [],
    "skipped_artifacts": []
  }
}
```

### Regenerate Single Artifact
```
POST /api/v1/projects/{project_id}/regenerate-artifact/{artifact_type}
```

Response: Single `ExecutionResultResponse`

## Error Handling

### Dependency Failures
If a dependency is not satisfied, artifact is **SKIPPED** with error message:
```
"Missing dependencies: [design_contract]"
```

### Agent Failures
If agent execution fails, status is **FAILED** with error:
```
"Agent error: Could not parse response as JSON"
```

### Validation Failures
Invalid JSON is rejected and status is **FAILED**:
```
"Artifact validation failed: missing required field 'pages'"
```

## Progress Tracking

Optional `progress_callback` for real-time updates:

```python
async def progress_handler(update):
    print(f"{update['artifact']}: {update['status']} ({update['progress']*100:.0f}%)")

results = await OrchestrationService.execute_plan(
    ...,
    progress_callback=progress_handler
)
```

## Cost Estimation

Each `AgentExecutionResult` includes cost estimate based on tokens:

```python
summary = OrchestrationService.get_execution_summary(results)
print(f"Total cost: ${summary['total_cost']}")
print(f"Total tokens: {summary['total_tokens']}")
```

## Context Passing

Agents receive previously generated artifacts as context:

```
Generate a Frontend Design artifact.

Project Requirements:
Build a dashboard for analytics...

Reference Context from Previous Artifacts:

user_stories: {...user stories...}

design_contract: {...design guidelines...}

Output ONLY valid JSON...
```

This allows frontend design to respect design system and user stories.

## Status Codes

| Status | Meaning |
|---|---|
| PENDING | Waiting to be executed |
| RUNNING | Currently executing |
| COMPLETED | Finished successfully |
| FAILED | Error during execution |
| SKIPPED | Dependencies not met or not needed |

## Example Workflow

### 1. Create Project
```bash
curl -X POST "http://localhost:8000/api/v1/projects" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Admin Dashboard",
    "project_type": "fullstack",
    "description": "Real-time dashboard with payment processing"
  }'
# Returns: project_id
```

### 2. Preview Execution Plan
```bash
curl -X POST "http://localhost:8000/api/v1/projects/$project_id/plan-artifacts" \
  -H "Authorization: Bearer $TOKEN"
# Returns: execution plan with order and dependencies
```

### 3. Generate All Artifacts
```bash
curl -X POST "http://localhost:8000/api/v1/projects/$project_id/generate-artifacts" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "use_mock": true,
    "include_recommended": true
  }'
# Returns: results for each artifact + summary
```

### 4. Regenerate Single Artifact
```bash
curl -X POST "http://localhost:8000/api/v1/projects/$project_id/regenerate-artifact/design_contract" \
  -H "Authorization: Bearer $TOKEN"
# Returns: single execution result
```

## Performance Notes

- **Mock agents**: ~100ms per artifact
- **Real agents**: 2-5 seconds per artifact (depends on LLM)
- **Dependency resolution**: O(n) where n = num artifacts
- **Token cost**: Grows with context size (previous artifacts)

## Future Enhancements

- [ ] Parallel execution for independent artifacts
- [ ] Streaming progress updates (WebSocket)
- [ ] Retry logic for failed agents
- [ ] Agent feedback loop (critic agent)
- [ ] Cost budgeting & limits
- [ ] Caching for repeated patterns
