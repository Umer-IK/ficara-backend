import json
from typing import Dict, Any
from app.agents.base import BaseAgent, AgentRequest, AgentResponse


class MockAgent(BaseAgent):
    """Mock agent for testing and demo purposes."""

    def __init__(self, model: str = "mock-model-v1"):
        """Initialize mock agent."""
        super().__init__(api_key="mock-key", model=model)

    async def generate(self, request: AgentRequest) -> AgentResponse:
        """Generate mock response."""
        content = self._generate_mock_content(request.prompt)
        
        return AgentResponse(
            content=content,
            model=self.model,
            tokens_used=100,
            cost_estimate=0.0001
        )

    async def generate_structured(
        self, 
        request: AgentRequest,
        schema: Dict[str, Any]
    ) -> AgentResponse:
        """Generate mock structured response based on schema."""
        content = self._generate_mock_content(request.prompt, schema)
        
        return AgentResponse(
            content=content,
            model=self.model,
            tokens_used=100,
            cost_estimate=0.0001
        )

    def _generate_mock_content(self, prompt: str, schema: Dict[str, Any] = None) -> str:
        """Generate mock content based on prompt hints."""
        prompt_lower = prompt.lower()
        
        if "design_contract" in prompt_lower:
            return json.dumps({
                "brandingGuidelines": {
                    "colors": {
                        "primary": "#6366F1",
                        "secondary": "#8B5CF6",
                        "accent": "#EC4899",
                        "background": "#F9FAFB",
                        "text": "#1F2937",
                        "error": "#EF4444",
                        "success": "#10B981"
                    },
                    "typography": {
                        "fontFamily": "Inter",
                        "headingFont": "Inter",
                        "baseFontSize": "16px",
                        "lineHeight": "1.5"
                    },
                    "spacing": {
                        "unit": "4px",
                        "scale": ["4px", "8px", "16px", "24px", "32px", "48px"]
                    },
                    "borderRadius": "8px"
                },
                "productVibe": "Professional, minimalist, modern SaaS application",
                "componentLibrary": [
                    {"name": "Button", "description": "Primary action button", "variants": ["primary", "secondary", "ghost"], "states": ["default", "hover", "disabled"]},
                    {"name": "Input", "description": "Text input field", "variants": ["default", "error"], "states": ["default", "focus", "error"]},
                    {"name": "Card", "description": "Content container", "variants": ["default", "elevated"], "states": ["default"]}
                ],
                "layoutPatterns": {
                    "containerMaxWidth": "1280px",
                    "gridColumns": 12,
                    "breakpoints": {"mobile": "640px", "tablet": "768px", "desktop": "1024px"}
                },
                "iconography": {"style": "outline", "library": "Lucide Icons"},
                "summary": "Modern SaaS design system with indigo/purple color palette, Inter font family, and consistent 4px spacing scale. Emphasizes clean, minimal UI with subtle shadows and rounded corners."
            })
            
        elif "user_stories" in prompt_lower or "stories" in prompt_lower:
            return json.dumps({
                "stories": [
                    {
                        "id": "US-001",
                        "title": "User Registration",
                        "description": "As a new user, I want to create an account so that I can access the platform",
                        "acceptanceCriteria": [
                            "User can enter email and password",
                            "Email must be valid format",
                            "Password must be at least 8 characters",
                            "User receives confirmation email"
                        ],
                        "priority": "high",
                        "estimatedEffort": "medium",
                        "dependencies": []
                    },
                    {
                        "id": "US-002",
                        "title": "User Login",
                        "description": "As a registered user, I want to log in so that I can access my account",
                        "acceptanceCriteria": [
                            "User can enter email and password",
                            "Invalid credentials show error message",
                            "Successful login redirects to dashboard"
                        ],
                        "priority": "high",
                        "estimatedEffort": "small",
                        "dependencies": ["US-001"]
                    }
                ],
                "epics": [
                    {"id": "EP-001", "name": "Authentication", "description": "User authentication and account management", "storyIds": ["US-001", "US-002"]}
                ],
                "summary": "Core authentication flow with registration and login. High priority features focused on secure user onboarding with email verification and proper error handling."
            })
            
        elif "stack" in prompt_lower:
            return json.dumps({
                "frontend": {
                    "framework": "Next.js 14",
                    "language": "TypeScript",
                    "styling": "Tailwind CSS",
                    "stateManagement": "Zustand",
                    "buildTool": "Turbopack",
                    "testing": "Jest + React Testing Library",
                    "additionalLibraries": [
                        {"name": "react-query", "purpose": "Server state management"},
                        {"name": "react-hook-form", "purpose": "Form handling"},
                        {"name": "zod", "purpose": "Schema validation"}
                    ]
                },
                "backend": {
                    "framework": "FastAPI",
                    "language": "Python 3.11+",
                    "database": "PostgreSQL",
                    "orm": "SQLAlchemy 2.0",
                    "caching": "Redis",
                    "authentication": "JWT with refresh tokens",
                    "additionalServices": [
                        {"name": "Celery", "purpose": "Background task processing"},
                        {"name": "SendGrid", "purpose": "Email delivery"}
                    ]
                },
                "deployment": {
                    "hosting": "Vercel (frontend) + Railway (backend)",
                    "ci_cd": "GitHub Actions",
                    "containerization": "Docker",
                    "monitoring": "Sentry + Prometheus"
                },
                "rationale": "Next.js provides excellent DX and performance for React apps. FastAPI offers async support and automatic OpenAPI docs. PostgreSQL is reliable and feature-rich for relational data.",
                "summary": "Modern TypeScript/Python stack optimized for developer experience and scalability. Next.js 14 with App Router, FastAPI backend, PostgreSQL database, deployed on Vercel/Railway."
            })
            
        elif "backend" in prompt_lower:
            return json.dumps({
                "apiContract": {
                    "baseUrl": "/api/v1",
                    "version": "1.0.0",
                    "authentication": {"type": "Bearer JWT", "description": "JWT token in Authorization header"},
                    "endpoints": [
                        {
                            "method": "POST",
                            "path": "/auth/register",
                            "description": "Register new user",
                            "requestBody": {"contentType": "application/json", "schema": {"email": "string", "password": "string"}},
                            "responseBody": {"contentType": "application/json", "schema": {"user": "object", "token": "string"}},
                            "errorResponses": [{"statusCode": 400, "description": "Invalid input"}, {"statusCode": 409, "description": "Email already exists"}],
                            "requiresAuth": False
                        },
                        {
                            "method": "POST",
                            "path": "/auth/login",
                            "description": "User login",
                            "requestBody": {"contentType": "application/json", "schema": {"email": "string", "password": "string"}},
                            "responseBody": {"contentType": "application/json", "schema": {"user": "object", "token": "string"}},
                            "errorResponses": [{"statusCode": 401, "description": "Invalid credentials"}],
                            "requiresAuth": False
                        }
                    ]
                },
                "databaseSchema": {
                    "databaseType": "PostgreSQL",
                    "tables": [
                        {
                            "name": "users",
                            "description": "User accounts",
                            "columns": [
                                {"name": "id", "type": "UUID", "primaryKey": True},
                                {"name": "email", "type": "VARCHAR(255)", "unique": True, "nullable": False},
                                {"name": "password_hash", "type": "VARCHAR(255)", "nullable": False},
                                {"name": "created_at", "type": "TIMESTAMP", "nullable": False},
                                {"name": "updated_at", "type": "TIMESTAMP", "nullable": False}
                            ],
                            "indexes": [{"name": "idx_users_email", "columns": ["email"], "unique": True}]
                        }
                    ],
                    "relationships": []
                },
                "erDiagram": "erDiagram\n    users {\n        uuid id PK\n        string email\n        string password_hash\n        timestamp created_at\n        timestamp updated_at\n    }",
                "serviceArchitecture": {
                    "services": [
                        {"name": "AuthService", "responsibility": "User authentication and authorization", "dependencies": ["UserRepository"]},
                        {"name": "UserService", "responsibility": "User CRUD operations", "dependencies": ["UserRepository"]}
                    ],
                    "callGraphDiagram": "graph TD\n    A[AuthController] --> B[AuthService]\n    B --> C[UserRepository]\n    B --> D[TokenService]"
                },
                "summary": "RESTful API with JWT authentication. Users table with email/password authentication. Service layer pattern with AuthService handling login/registration flows."
            })
            
        elif "frontend" in prompt_lower:
            return json.dumps({
                "pages": [
                    {
                        "name": "Login",
                        "route": "/login",
                        "description": "User login page",
                        "layout": "AuthLayout",
                        "components": ["LoginForm", "SocialLoginButtons"],
                        "dataRequirements": [],
                        "userActions": ["Submit login form", "Click forgot password", "Click register link"],
                        "requiresAuth": False
                    },
                    {
                        "name": "Dashboard",
                        "route": "/dashboard",
                        "description": "Main user dashboard",
                        "layout": "AppLayout",
                        "components": ["DashboardHeader", "StatsCards", "RecentActivity"],
                        "dataRequirements": [{"endpoint": "/api/v1/users/me", "description": "Current user data"}, {"endpoint": "/api/v1/stats", "description": "Dashboard statistics"}],
                        "userActions": ["View stats", "Navigate to sections"],
                        "requiresAuth": True
                    }
                ],
                "components": [
                    {
                        "name": "LoginForm",
                        "description": "Email/password login form",
                        "props": [{"name": "onSuccess", "type": "() => void", "required": True, "description": "Callback on successful login"}],
                        "state": [{"name": "isLoading", "type": "boolean", "description": "Form submission state"}],
                        "events": ["onSubmit"],
                        "children": ["Input", "Button"]
                    }
                ],
                "pageFlowDiagram": "graph TD\n    A[Landing] --> B[Login]\n    A --> C[Register]\n    B --> D[Dashboard]\n    C --> D",
                "stateManagement": {
                    "globalState": [{"name": "auth", "description": "Authentication state", "shape": {"user": "User | null", "token": "string | null"}}],
                    "approach": "Zustand store with persist middleware"
                },
                "apiIntegration": {
                    "endpoints": [
                        {"endpoint": "/auth/login", "usedBy": ["LoginForm"], "cachingStrategy": "none"},
                        {"endpoint": "/users/me", "usedBy": ["Dashboard", "ProfilePage"], "cachingStrategy": "stale-while-revalidate"}
                    ]
                },
                "summary": "SPA with auth flow (login/register) and protected dashboard. Zustand for state management, React Query for server state. Two layouts: AuthLayout for public pages, AppLayout for authenticated pages."
            })
            
        elif "state_machine" in prompt_lower:
            return json.dumps({
                "name": "OrderStateMachine",
                "description": "Manages order lifecycle from creation to completion",
                "initialState": "pending",
                "states": [
                    {"name": "pending", "description": "Order created, awaiting payment", "entryActions": ["sendOrderConfirmation"], "exitActions": [], "isFinal": False},
                    {"name": "processing", "description": "Payment received, order being prepared", "entryActions": ["notifyWarehouse"], "exitActions": [], "isFinal": False},
                    {"name": "shipped", "description": "Order shipped to customer", "entryActions": ["sendTrackingInfo"], "exitActions": [], "isFinal": False},
                    {"name": "completed", "description": "Order delivered successfully", "entryActions": ["sendReviewRequest"], "exitActions": [], "isFinal": True},
                    {"name": "cancelled", "description": "Order cancelled", "entryActions": ["processRefund"], "exitActions": [], "isFinal": True}
                ],
                "transitions": [
                    {"from": "pending", "to": "processing", "event": "payment_received", "condition": "paymentValid", "actions": ["capturePayment"]},
                    {"from": "pending", "to": "cancelled", "event": "cancel", "condition": None, "actions": []},
                    {"from": "processing", "to": "shipped", "event": "ship", "condition": None, "actions": ["createShipment"]},
                    {"from": "processing", "to": "cancelled", "event": "cancel", "condition": None, "actions": ["refundPayment"]},
                    {"from": "shipped", "to": "completed", "event": "deliver", "condition": None, "actions": []}
                ],
                "stateDiagram": "stateDiagram-v2\n    [*] --> pending\n    pending --> processing : payment_received\n    pending --> cancelled : cancel\n    processing --> shipped : ship\n    processing --> cancelled : cancel\n    shipped --> completed : deliver\n    completed --> [*]\n    cancelled --> [*]",
                "summary": "Order lifecycle with 5 states: pending, processing, shipped, completed, cancelled. Key transitions are payment_received (pending→processing) and ship (processing→shipped). Supports cancellation from pending and processing states."
            })
            
        elif "critic" in prompt_lower:
            return json.dumps({
                "quality_score": 0.85,
                "criteria_scores": {
                    "completeness": 0.9,
                    "consistency": 0.8,
                    "feasibility": 0.85,
                    "clarity": 0.85
                },
                "issues": [
                    {"severity": "minor", "category": "completeness", "description": "Missing error handling for edge cases", "location": "apiContract.endpoints", "suggestion": "Add error responses for rate limiting and server errors"}
                ],
                "strengths": ["Clear API structure", "Well-defined database schema", "Good separation of concerns"],
                "improvement_prompt": "Add error handling for rate limiting (429) and server errors (500) to all endpoints. Consider adding request validation details."
            })
            
        else:
            return json.dumps({
                "message": "Mock response for: " + prompt[:50],
                "summary": "Mock summary for testing purposes."
            })

    def validate_api_key(self) -> bool:
        """Mock agent always valid."""
        return True

    def estimate_cost(self, prompt_tokens: int, completion_tokens: int) -> float:
        """Mock cost estimation."""
        return 0.0001
