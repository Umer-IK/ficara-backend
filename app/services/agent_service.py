from typing import Optional
import json
from app.agents.factory import AgentFactory
from app.agents.roles import AgentRole, RoleBasedAgent
from app.agents.mock_agent import MockAgent
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from uuid import UUID
from app.models import Organization, User
from app.services.llm_config_service import LLMConfigService, LLMNotConfiguredError


class AgentService:
    """Service for managing agent operations and API key handling."""

    @staticmethod
    def get_agent_for_project(
        db,  # AsyncSession - always async now
        user_id: UUID,
        org_id: Optional[UUID] = None,
        use_mock: bool = False
    ) -> RoleBasedAgent:
        """
        DEPRECATED: Use get_agent_for_project_async instead.
        This method is kept for backward compatibility but should not be used.
        
        Get appropriate agent for project based on available API keys.
        
        Priority:
        1. User API key (if exists)
        2. Organization API key (if exists)
        3. Env default API key
        
        Args:
            db: Database session (AsyncSession)
            user_id: User ID
            org_id: Organization ID (optional)
            use_mock: Force use of mock agent for testing
            
        Returns:
            RoleBasedAgent initialized with appropriate LLM
        """
        # This is deprecated - always return a basic agent or mock
        # Real implementation should use async version
        if use_mock:
            return RoleBasedAgent(MockAgent(), AgentRole.DESIGNER)
        
        # Use AgentFactory to create agent with default settings
        try:
            base_agent = AgentFactory.create_agent()
        except ValueError:
            # Fallback to mock agent if no API keys available
            base_agent = MockAgent()
        
        return RoleBasedAgent(base_agent, AgentRole.DESIGNER)

    @staticmethod
    async def get_agent_for_project_async(
        db: AsyncSession,
        user_id: UUID,
        org_id: Optional[UUID] = None,
        use_mock: bool = False
    ) -> RoleBasedAgent:
        """
        Async version: Get appropriate agent for project based on encrypted LLM config.
        
        Uses LLMConfigService to get decrypted API keys from:
        1. User-level LLM config (priority)
        2. Organization-level LLM config (fallback)
        3. Raises LLMNotConfiguredError if neither is set
        
        Args:
            db: Async database session
            user_id: User ID
            org_id: Organization ID (optional)
            use_mock: Force use of mock agent for testing
            
        Returns:
            RoleBasedAgent initialized with appropriate LLM
            
        Raises:
            LLMNotConfiguredError: If no LLM config is set at user or org level
        """
        if use_mock:
            return RoleBasedAgent(MockAgent(), AgentRole.DESIGNER)
        
        # Use LLMConfigService to get decrypted API key
        llm_service = LLMConfigService(db)
        
        try:
            provider, api_key = await llm_service.get_llm_config(user_id, org_id)
            
            # Create agent with decrypted API key
            base_agent = AgentFactory.create_agent(api_key=api_key, provider=provider)
            return RoleBasedAgent(base_agent, AgentRole.DESIGNER)
            
        except LLMNotConfiguredError:
            # Re-raise to let the controller handle with proper error message
            raise
        except ValueError as e:
            # Invalid API key or provider - use mock as fallback
            print(f"Warning: Failed to create LLM agent: {e}. Using mock.")
            base_agent = MockAgent()
            return RoleBasedAgent(base_agent, AgentRole.DESIGNER)

    @staticmethod
    def parse_agent_response_json(response_content: str) -> dict:
        """
        Parse agent response as JSON.
        
        Args:
            response_content: Raw agent response text
            
        Returns:
            Parsed JSON dict
            
        Raises:
            ValueError: If response is not valid JSON
        """
        try:
            # Try to parse directly
            return json.loads(response_content)
        except json.JSONDecodeError:
            # Try to extract JSON from markdown code blocks
            if "```json" in response_content:
                try:
                    json_str = response_content.split("```json")[1].split("```")[0].strip()
                    return json.loads(json_str)
                except (IndexError, json.JSONDecodeError):
                    pass
            
            # Try to extract JSON from plain code blocks
            if "```" in response_content:
                try:
                    json_str = response_content.split("```")[1].strip()
                    return json.loads(json_str)
                except (IndexError, json.JSONDecodeError):
                    pass
            
            raise ValueError(f"Could not parse agent response as JSON: {response_content[:100]}")

    @staticmethod
    def validate_artifact_json(artifact_json: dict, artifact_type: str) -> bool:
        """
        Validate artifact JSON matches expected schema for type.
        
        Args:
            artifact_json: Artifact content JSON
            artifact_type: Type of artifact (design_contract, user_stories, etc.)
            
        Returns:
            True if valid, raises ValueError otherwise
        """
        required_fields = {
            "design_contract": ["brandingGuidelines", "productVibe"],
            "user_stories": ["stories"],
            "frontend_design": ["pages", "components"],
            "backend_design": ["apiContract", "databaseSchema"],
            "state_machine": ["states", "transitions"],
            "stack_recommendations": ["frontend", "backend"],
        }
        
        required = required_fields.get(artifact_type, [])
        missing = [field for field in required if field not in artifact_json]
        
        if missing:
            raise ValueError(
                f"Artifact missing required fields: {missing}"
            )
        
        return True

    @staticmethod
    def estimate_total_cost(responses: list) -> float:
        """Estimate total cost across multiple agent responses."""
        return sum(r.cost_estimate for r in responses)

    @staticmethod
    def format_prompt_for_agent(
        agent_role: AgentRole,
        requirements: str,
        context: Optional[str] = None,
        previous_artifacts: Optional[dict] = None
    ) -> str:
        """
        Format a user prompt for agent consumption.
        
        Args:
            agent_role: Role of agent
            requirements: User requirements
            context: Additional context
            previous_artifacts: Previous artifacts for reference
            
        Returns:
            Formatted prompt string
        """
        prompt = f"Requirements:\n{requirements}"
        
        if context:
            prompt += f"\n\nContext:\n{context}"
        
        if previous_artifacts:
            prompt += "\n\nPrevious Artifacts for Reference:"
            for artifact_type, artifact_content in previous_artifacts.items():
                # Use summary if available
                if isinstance(artifact_content, dict):
                    summary = artifact_content.get("summary", json.dumps(artifact_content)[:500])
                    prompt += f"\n{artifact_type}: {summary}"
                else:
                    prompt += f"\n{artifact_type}: {artifact_content}"
        
        prompt += "\n\nOutput ONLY valid JSON with no markdown or extra text."
        
        return prompt
