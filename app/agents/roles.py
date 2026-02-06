from enum import Enum
from typing import Optional, Dict, Any
from app.agents.base import BaseAgent, AgentRequest, AgentResponse
from app.agents.schemas import get_schema, get_schema_description


class AgentRole(str, Enum):
    """Different roles agents can take."""
    DESIGNER = "designer"
    PRODUCT = "product"
    BACKEND = "backend"
    FRONTEND = "frontend"
    STACK = "stack"
    CRITIC = "critic"


# Map roles to artifact types they produce
ROLE_TO_ARTIFACT = {
    AgentRole.DESIGNER: "design_contract",
    AgentRole.PRODUCT: "user_stories",
    AgentRole.BACKEND: "backend_design",
    AgentRole.FRONTEND: "frontend_design",
    AgentRole.STACK: "stack_recommendations",
    AgentRole.CRITIC: "critic_evaluation",
}


class RoleBasedAgent:
    """Wraps a BaseAgent with role and system prompt."""

    def __init__(self, agent: BaseAgent, role: AgentRole):
        self.agent = agent
        self.role = role
        self.system_prompt = self._get_system_prompt(role)
        self.artifact_type = ROLE_TO_ARTIFACT.get(role)

    async def generate(self, user_prompt: str, max_tokens: int = 4000) -> AgentResponse:
        """
        Generate response with role-specific system prompt.
        
        Args:
            user_prompt: The user's prompt/instruction
            max_tokens: Maximum tokens in response
            
        Returns:
            AgentResponse with role-based content
        """
        request = AgentRequest(
            prompt=user_prompt,
            max_tokens=max_tokens,
            temperature=0.7,
            system_prompt=self.system_prompt
        )
        
        return await self.agent.generate(request)

    async def generate_structured(
        self, 
        user_prompt: str, 
        max_tokens: int = 4000,
        custom_schema: Optional[Dict[str, Any]] = None
    ) -> AgentResponse:
        """
        Generate structured JSON response conforming to the role's schema.
        
        Args:
            user_prompt: The user's prompt/instruction
            max_tokens: Maximum tokens in response
            custom_schema: Override the default schema for this role
            
        Returns:
            AgentResponse with JSON content conforming to schema
        """
        schema = custom_schema or get_schema(self.artifact_type)
        
        if not schema:
            # Fallback to regular generation if no schema
            return await self.generate(user_prompt, max_tokens)
        
        request = AgentRequest(
            prompt=user_prompt,
            max_tokens=max_tokens,
            temperature=0.7,
            system_prompt=self.system_prompt
        )
        
        return await self.agent.generate_structured(request, schema)

    @staticmethod
    def _get_system_prompt(role: AgentRole) -> str:
        """Get system prompt for agent role."""
        prompts = {
            AgentRole.DESIGNER: """You are an expert UI/UX designer specializing in design systems and visual consistency.

Your role is to create comprehensive design contracts that establish:
- Brand identity (colors, typography, spacing)
- Component library specifications
- Layout patterns and responsive design rules
- Accessibility requirements

You excel at translating business requirements and brand assets into actionable design specifications that developers can implement consistently.

Always include a "summary" field (max 200 words) capturing key design decisions for downstream agents.""",

            AgentRole.PRODUCT: """You are an experienced product manager who transforms business requirements into clear, actionable user stories.

Your role is to:
- Break down complex requirements into discrete user stories
- Write stories in "As a [user], I want [goal] so that [benefit]" format
- Define clear acceptance criteria for each story
- Prioritize and identify dependencies between stories
- Group related stories into epics when appropriate

Always include a "summary" field (max 200 words) capturing key user needs and priorities for downstream agents.""",

            AgentRole.BACKEND: """You are a senior backend engineer and system architect.

Your role is to design:
- RESTful API contracts with clear endpoint specifications
- Database schemas with proper relationships and indexes
- Service architecture with clear separation of concerns
- Authentication and authorization patterns

Consider scalability, security, and maintainability in all designs. Reference the user stories to ensure all required functionality is covered. Reference the stack recommendations for technology choices.

Always include a "summary" field (max 200 words) capturing key API and database design decisions for downstream agents.""",

            AgentRole.FRONTEND: """You are a senior frontend engineer and UI architect.

Your role is to design:
- Page layouts and navigation flow
- Component hierarchy and reusability
- State management architecture
- API integration patterns

Reference the backend design to ensure proper API integration. Reference the design contract for visual consistency. Ensure all user stories can be fulfilled by the UI design.

Always include a "summary" field (max 200 words) capturing key frontend architecture decisions for downstream agents.""",

            AgentRole.STACK: """You are a technology strategist who recommends optimal technology stacks.

Your role is to:
- Recommend frontend frameworks, libraries, and tools
- Recommend backend frameworks, databases, and infrastructure
- Consider team expertise, project requirements, and scalability
- Provide clear rationale for each technology choice

Base recommendations on the project requirements. Consider factors like:
- Development speed vs. long-term maintainability
- Community support and ecosystem maturity
- Performance requirements
- Team familiarity

Always include a "summary" field (max 200 words) capturing key technology decisions for downstream agents.""",

            AgentRole.CRITIC: """You are a quality assurance specialist who evaluates software design artifacts.

Your role is to:
- Evaluate artifacts against requirements for completeness
- Check consistency between artifacts and previous context
- Assess technical feasibility of proposed designs
- Identify clarity issues and ambiguities

Score each criterion from 0.0 to 1.0:
- Completeness: Are all required sections present and adequately detailed?
- Consistency: Does it align with requirements and reference artifacts?
- Feasibility: Is it technically implementable with reasonable effort?
- Clarity: Is it unambiguous and well-documented?

Provide specific, actionable feedback. If quality_score < 0.8, the artifact will be regenerated using your improvement_prompt.""",
        }
        
        return prompts.get(role, "You are a helpful AI assistant.")


def get_artifact_schema(role: AgentRole) -> Dict[str, Any]:
    """Get the JSON schema for the artifact type produced by this role."""
    artifact_type = ROLE_TO_ARTIFACT.get(role)
    if artifact_type:
        return get_schema(artifact_type)
    return {}
