from typing import Optional
import json
from app.agents.factory import AgentFactory
from app.agents.roles import AgentRole, RoleBasedAgent
from app.agents.mock_agent import MockAgent
from sqlalchemy.orm import Session
from uuid import UUID
from app.models import Organization, User


class AgentService:
    """Service for managing agent operations and API key handling."""

    @staticmethod
    def get_agent_for_project(
        db: Session,
        user_id: UUID,
        org_id: Optional[UUID] = None,
        use_mock: bool = False
    ) -> RoleBasedAgent:
        """
        Get appropriate agent for project based on available API keys.
        
        Priority:
        1. User API key (if exists)
        2. Organization API key (if exists)
        3. Env default API key
        
        Args:
            db: Database session
            user_id: User ID
            org_id: Organization ID (optional)
            use_mock: Force use of mock agent for testing
            
        Returns:
            RoleBasedAgent initialized with appropriate LLM
        """
        if use_mock:
            return RoleBasedAgent(MockAgent(), AgentRole.DESIGNER)
        
        # Get user's API key (if implemented in User model)
        user_api_key = None  # TODO: Implement user-level API keys
        
        # Get org API key
        org_api_key = None
        if org_id:
            org = db.query(Organization).filter(Organization.id == org_id).first()
            if org:
                # TODO: Determine which API key to use based on priority
                org_api_key = org.claude_api_key or org.openai_api_key or org.gemini_api_key
        
        # Use AgentFactory to create agent
        try:
            if user_api_key:
                base_agent = AgentFactory.create_agent(api_key=user_api_key)
            elif org_api_key:
                base_agent = AgentFactory.create_agent(api_key=org_api_key)
            else:
                base_agent = AgentFactory.create_agent()
        except ValueError:
            # Fallback to mock agent if no API keys available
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
                prompt += f"\n{artifact_type}: {json.dumps(artifact_content)}"
        
        prompt += "\n\nOutput ONLY valid JSON with no markdown or extra text."
        
        return prompt
