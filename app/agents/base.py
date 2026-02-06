from abc import ABC, abstractmethod
from typing import Optional, Dict, Any
from pydantic import BaseModel


class AgentRequest(BaseModel):
    """Base request schema for agents."""
    prompt: str
    max_tokens: int = 4000
    temperature: float = 0.7
    json_schema: Optional[Dict[str, Any]] = None  # For structured output
    system_prompt: Optional[str] = None  # System prompt for role


class AgentResponse(BaseModel):
    """Base response schema for agents."""
    content: str
    model: str
    tokens_used: int
    cost_estimate: float  # For tracking cost
    raw_response: Optional[Dict[str, Any]] = None  # For debugging


class BaseAgent(ABC):
    """Abstract base class for all LLM agents."""

    def __init__(self, api_key: str, model: str):
        """
        Initialize agent.
        
        Args:
            api_key: API key for the LLM provider
            model: Model name/ID for the provider
        """
        self.api_key = api_key
        self.model = model

    @abstractmethod
    async def generate(self, request: AgentRequest) -> AgentResponse:
        """
        Generate response from LLM.
        
        Args:
            request: AgentRequest with prompt and parameters
            
        Returns:
            AgentResponse with generated content and metadata
        """
        pass

    @abstractmethod
    async def generate_structured(
        self, 
        request: AgentRequest,
        schema: Dict[str, Any]
    ) -> AgentResponse:
        """
        Generate structured JSON response from LLM.
        
        Args:
            request: AgentRequest with prompt and parameters
            schema: JSON schema to enforce
            
        Returns:
            AgentResponse with JSON content conforming to schema
        """
        pass

    @abstractmethod
    def validate_api_key(self) -> bool:
        """Validate API key is valid (not expired, has access, etc)."""
        pass

    @abstractmethod
    def estimate_cost(self, prompt_tokens: int, completion_tokens: int) -> float:
        """Estimate cost for token usage."""
        pass

    def get_provider_name(self) -> str:
        """Get the name of the LLM provider."""
        return self.__class__.__name__.replace("Agent", "").lower()
