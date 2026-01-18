import openai
from typing import Optional
from app.agents.base import BaseAgent, AgentRequest, AgentResponse


class OpenAIAgent(BaseAgent):
    """OpenAI API agent implementation."""

    def __init__(self, api_key: str, model: str = "gpt-4-turbo"):
        """
        Initialize OpenAI agent.
        
        Args:
            api_key: OpenAI API key
            model: OpenAI model (default: gpt-4-turbo)
        """
        super().__init__(api_key, model)
        self.client = openai.OpenAI(api_key=api_key)

    async def generate(self, request: AgentRequest) -> AgentResponse:
        """Generate response using OpenAI API."""
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                max_tokens=request.max_tokens,
                temperature=request.temperature,
                messages=[
                    {"role": "user", "content": request.prompt}
                ]
            )
            
            # Extract content
            content = response.choices[0].message.content
            
            # Calculate tokens and cost
            prompt_tokens = response.usage.prompt_tokens
            completion_tokens = response.usage.completion_tokens
            cost = self.estimate_cost(prompt_tokens, completion_tokens)
            
            return AgentResponse(
                content=content,
                model=self.model,
                tokens_used=prompt_tokens + completion_tokens,
                cost_estimate=cost
            )
        except openai.APIError as e:
            raise Exception(f"OpenAI API error: {str(e)}")

    def validate_api_key(self) -> bool:
        """Validate OpenAI API key by making a test request."""
        try:
            self.client.chat.completions.create(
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
        Estimate cost for GPT-4 Turbo.
        Pricing: $10/MTok input, $30/MTok output
        """
        input_cost = (prompt_tokens / 1_000_000) * 10
        output_cost = (completion_tokens / 1_000_000) * 30
        return input_cost + output_cost
