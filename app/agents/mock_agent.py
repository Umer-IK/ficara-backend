import json
from app.agents.base import BaseAgent, AgentRequest, AgentResponse


class MockAgent(BaseAgent):
    """Mock agent for testing and demo purposes."""

    def __init__(self, model: str = "mock-model-v1"):
        """Initialize mock agent."""
        super().__init__(api_key="mock-key", model=model)

    async def generate(self, request: AgentRequest) -> AgentResponse:
        """Generate mock response."""
        # Return mock JSON based on prompt hints
        if "design_contract" in request.prompt.lower():
            content = json.dumps({
                "brandingGuidelines": {
                    "colorPalette": {
                        "primary": "#6366F1",
                        "secondary": "#8B5CF6",
                        "neutral": "#1F2937",
                        "background": "#F9FAFB"
                    },
                    "typography": {
                        "fontFamily": "Inter",
                        "headingScale": 1.25,
                        "baseSize": 16
                    }
                },
                "productVibe": "Professional, minimalist, modern SaaS",
                "accessibilityRequirements": ["WCAG 2.1 AA compliance"]
            })
        elif "user_stories" in request.prompt.lower() or "stories" in request.prompt.lower():
            content = json.dumps({
                "stories": [
                    {
                        "id": "story_001",
                        "title": "User can login with email",
                        "description": "As a user, I want to authenticate with email and password",
                        "acceptanceCriteria": [
                            "Login form accepts valid email",
                            "Password must be >8 chars",
                            "Error message on invalid credentials"
                        ],
                        "priority": "high"
                    }
                ]
            })
        elif "frontend" in request.prompt.lower():
            content = json.dumps({
                "pages": [
                    {
                        "name": "Dashboard",
                        "route": "/dashboard",
                        "components": ["Header", "Sidebar", "MainContent"]
                    }
                ],
                "stackRecommendations": {
                    "framework": "Next.js 14",
                    "stateManagement": "Zustand",
                    "styling": "Tailwind CSS"
                }
            })
        elif "backend" in request.prompt.lower():
            content = json.dumps({
                "apiContract": {
                    "baseUrl": "/api/v1",
                    "authentication": "JWT Bearer",
                    "endpoints": [
                        {
                            "method": "POST",
                            "path": "/auth/login",
                            "description": "User login"
                        }
                    ]
                },
                "databaseSchema": {
                    "tables": [
                        {
                            "name": "users",
                            "columns": [
                                {"name": "id", "type": "UUID"},
                                {"name": "email", "type": "VARCHAR"}
                            ]
                        }
                    ]
                },
                "stackRecommendations": {
                    "framework": "FastAPI",
                    "database": "PostgreSQL"
                }
            })
        elif "state_machine" in request.prompt.lower():
            content = json.dumps({
                "states": [
                    {"id": "pending", "name": "Pending"},
                    {"id": "processing", "name": "Processing"},
                    {"id": "completed", "name": "Completed"}
                ],
                "transitions": [
                    {"from": "pending", "to": "processing", "trigger": "start"},
                    {"from": "processing", "to": "completed", "trigger": "finish"}
                ]
            })
        else:
            content = json.dumps({
                "message": "Mock response for: " + request.prompt[:50]
            })

        return AgentResponse(
            content=content,
            model=self.model,
            tokens_used=100,  # Mock token count
            cost_estimate=0.0001  # Mock cost
        )

    def validate_api_key(self) -> bool:
        """Mock agent always valid."""
        return True

    def estimate_cost(self, prompt_tokens: int, completion_tokens: int) -> float:
        """Mock cost estimation."""
        return 0.0001
