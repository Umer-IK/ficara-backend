from typing import Optional
from app.agents.base import BaseAgent
from app.agents.claude_agent import ClaudeAgent
from app.agents.openai_agent import OpenAIAgent
from app.agents.gemini_agent import GeminiAgent
from app.config.settings import settings


class AgentFactory:
    """Factory for creating LLM agents based on available API keys."""

    @staticmethod
    def create_agent(
        provider: Optional[str] = None,
        api_key: Optional[str] = None
    ) -> BaseAgent:
        """
        Create an agent based on provider and API key.
        
        Priority:
        1. Explicit provider + api_key
        2. Fallback to env default provider
        
        Args:
            provider: LLM provider (claude, openai, gemini)
            api_key: API key for the provider
            
        Returns:
            Initialized BaseAgent subclass
            
        Raises:
            ValueError: If provider or API key is not available
        """
        # If no provider specified, use default
        if not provider:
            provider = settings.DEFAULT_LLM_PROVIDER
            if not api_key:
                api_key = AgentFactory._get_default_api_key(provider)
        
        # Validate we have an API key
        if not api_key:
            raise ValueError(
                f"No API key provided for provider: {provider}. "
                f"Set {provider.upper()}_API_KEY env variable or provide api_key parameter."
            )
        
        # Create agent based on provider
        if provider.lower() == "claude":
            return ClaudeAgent(api_key=api_key)
        elif provider.lower() == "openai":
            return OpenAIAgent(api_key=api_key)
        elif provider.lower() == "gemini":
            return GeminiAgent(api_key=api_key)
        else:
            raise ValueError(f"Unknown provider: {provider}")

    @staticmethod
    def create_agent_for_user(user_key: Optional[str], org_key: Optional[str]) -> BaseAgent:
        """
        Create agent with priority: user key > org key > env default.
        
        Args:
            user_key: User's LLM API key (if provided)
            org_key: Organization's LLM API key (if provided)
            
        Returns:
            Initialized BaseAgent subclass
        """
        # User key takes priority
        if user_key:
            # Detect provider from key format (heuristic)
            provider = AgentFactory._detect_provider_from_key(user_key)
            return AgentFactory.create_agent(provider=provider, api_key=user_key)
        
        # Org key next
        if org_key:
            provider = AgentFactory._detect_provider_from_key(org_key)
            return AgentFactory.create_agent(provider=provider, api_key=org_key)
        
        # Fall back to env default
        return AgentFactory.create_agent()

    @staticmethod
    def _get_default_api_key(provider: str) -> Optional[str]:
        """Get API key from environment for provider."""
        if provider.lower() == "claude":
            return settings.CLAUDE_API_KEY
        elif provider.lower() == "openai":
            return settings.OPENAI_API_KEY
        elif provider.lower() == "gemini":
            return settings.GEMINI_API_KEY
        return None

    @staticmethod
    def _detect_provider_from_key(api_key: str) -> str:
        """
        Heuristically detect provider from API key format.
        
        Claude: sk-ant-*
        OpenAI: sk-*
        Gemini: AIza* or goog*
        """
        if api_key.startswith("sk-ant-"):
            return "claude"
        elif api_key.startswith("sk-"):
            return "openai"
        elif api_key.startswith(("AIza", "goog")):
            return "gemini"
        else:
            # Default to configured default if can't detect
            return settings.DEFAULT_LLM_PROVIDER

    @staticmethod
    def validate_provider(provider: str) -> bool:
        """Check if provider is valid."""
        return provider.lower() in ["claude", "openai", "gemini"]

    @staticmethod
    def get_available_providers() -> list[str]:
        """Get list of available providers based on env keys."""
        available = []
        if settings.CLAUDE_API_KEY:
            available.append("claude")
        if settings.OPENAI_API_KEY:
            available.append("openai")
        if settings.GEMINI_API_KEY:
            available.append("gemini")
        return available or [settings.DEFAULT_LLM_PROVIDER]
