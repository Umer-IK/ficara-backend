from enum import Enum
from typing import Optional
from app.agents.base import BaseAgent, AgentRequest, AgentResponse


class AgentRole(str, Enum):
    """Different roles agents can take."""
    DESIGNER = "designer"
    PRODUCT = "product"
    TECH_LEAD = "tech_lead"
    BACKEND = "backend"
    FRONTEND = "frontend"
    STACK = "stack"
    CRITIC = "critic"


class RoleBasedAgent:
    """Wraps a BaseAgent with role and system prompt."""

    def __init__(self, agent: BaseAgent, role: AgentRole):
        self.agent = agent
        self.role = role
        self.system_prompt = self._get_system_prompt(role)

    async def generate(self, user_prompt: str, max_tokens: int = 4000) -> AgentResponse:
        """
        Generate response with role-specific system prompt.
        
        Args:
            user_prompt: The user's prompt/instruction
            max_tokens: Maximum tokens in response
            
        Returns:
            AgentResponse with role-based content
        """
        # Combine system prompt with user prompt
        full_prompt = f"{self.system_prompt}\n\n{user_prompt}"
        
        request = AgentRequest(
            prompt=full_prompt,
            max_tokens=max_tokens,
            temperature=0.7
        )
        
        return await self.agent.generate(request)

    @staticmethod
    def _get_system_prompt(role: AgentRole) -> str:
        """Get system prompt for agent role."""
        prompts = {
            AgentRole.DESIGNER: """You are an expert UI/UX designer. Your role is to create comprehensive design contracts 
based on company branding, assets, and behavioral requirements. Output ONLY valid JSON with no markdown formatting.
Format: {"brandingGuidelines": {...}, "productVibe": "...", "componentLibrary": [...], "layoutPatterns": {...}}""",

            AgentRole.PRODUCT: """You are a product manager. Your role is to transform behavioral requirements into clear, 
actionable user stories. Output ONLY valid JSON with no markdown formatting.
Format: {"stories": [{"id": "...", "title": "...", "description": "...", "acceptanceCriteria": [...], "priority": "..."}]}""",

            AgentRole.TECH_LEAD: """You are a technical architect and team lead. Analyze project requirements and recommend 
the optimal tech stack and architecture. Output ONLY valid JSON with no markdown formatting.
Format: {"architecture": "...", "frontendStack": {...}, "backendStack": {...}, "rationale": "..."}""",

            AgentRole.BACKEND: """You are a backend engineer. Design RESTful API contracts, database schemas, and service architecture.
Output ONLY valid JSON with no markdown formatting.
Format: {"apiContract": {"endpoints": [...]}, "databaseSchema": {"tables": [...]}, "erDiagram": "...", "callGraphDiagram": "..."}""",

            AgentRole.FRONTEND: """You are a frontend engineer and UI architect. Design page layouts, component structures, and user flows.
Output ONLY valid JSON with no markdown formatting.
Format: {"pages": [...], "components": [...], "pageFlowDiagram": "...", "stackRecommendations": {...}}""",

            AgentRole.STACK: """You are a technology strategist. Recommend optimal technology stacks, libraries, and tools.
Output ONLY valid JSON with no markdown formatting.
Format: {"frontend": {...}, "backend": {...}, "deployment": {...}, "rationale": "..."}""",

            AgentRole.CRITIC: """You are a quality assurance agent. Analyze artifacts for consistency, completeness, and adherence to requirements.
Point out flaws, inconsistencies, and improvement areas. Output ONLY valid JSON with no markdown formatting.
Format: {"issues": [{"severity": "high|medium|low", "artifact": "...", "issue": "...", "suggestion": "..."}], "summary": "..."}""",
        }
        
        return prompts.get(role, "You are a helpful AI assistant.")
