import anthropic
from typing import Optional
from app.agents.base import BaseAgent, AgentRequest, AgentResponse


class ClaudeAgent(BaseAgent):
    """Claude API agent implementation."""

    def __init__(self, api_key: str, model: str = "claude-3-5-sonnet-20241022"):
        """
        Initialize Claude agent.
        
        Args:
            api_key: Anthropic API key
            model: Claude model (default: claude-3-5-sonnet-20241022)
        """
        super().__init__(api_key, model)
        self.client = anthropic.Anthropic(api_key=api_key)

    async def generate(self, request: AgentRequest) -> AgentResponse:
        """Generate response using Claude API."""
        try:
            message = self.client.messages.create(
                model=self.model,
                max_tokens=request.max_tokens,
                temperature=request.temperature,
                messages=[
                    {"role": "user", "content": request.prompt}
                ]
            )
            
            # Extract content
            content = message.content[0].text
            
            # Calculate tokens and cost
            prompt_tokens = message.usage.input_tokens
            completion_tokens = message.usage.output_tokens
            cost = self.estimate_cost(prompt_tokens, completion_tokens)
            
            return AgentResponse(
                content=content,
                model=self.model,
                tokens_used=prompt_tokens + completion_tokens,
                cost_estimate=cost
            )
        except anthropic.APIError as e:
            raise Exception(f"Claude API error: {str(e)}")

    def validate_api_key(self) -> bool:
        """Validate Claude API key by making a test request."""
        try:
            self.client.messages.create(
                model=self.model,
                max_tokens=10,
                messages=[
                    {"role": "user", "content": "test"}
                ]
            )
            return True
        except Exception:
            return False

    def estimate_cost(self, prompt_tokens: int, completion_tokens: int) -> float:
        """
        Estimate cost for Claude 3.5 Sonnet.
        Pricing: $3/MTok input, $15/MTok output
        """
        input_cost = (prompt_tokens / 1_000_000) * 3
        output_cost = (completion_tokens / 1_000_000) * 15
        return input_cost + output_cost
