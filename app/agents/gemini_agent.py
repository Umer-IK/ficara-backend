import google.generativeai as genai
from typing import Optional
from app.agents.base import BaseAgent, AgentRequest, AgentResponse


class GeminiAgent(BaseAgent):
    """Google Gemini API agent implementation."""

    def __init__(self, api_key: str, model: str = "gemini-1.5-pro"):
        """
        Initialize Gemini agent.
        
        Args:
            api_key: Google Gemini API key
            model: Gemini model (default: gemini-1.5-pro)
        """
        super().__init__(api_key, model)
        genai.configure(api_key=api_key)
        self.client = genai.GenerativeModel(model)

    async def generate(self, request: AgentRequest) -> AgentResponse:
        """Generate response using Gemini API."""
        try:
            # Gemini SDK doesn't natively support async, so we run sync in executor
            import asyncio
            loop = asyncio.get_event_loop()
            
            response = await loop.run_in_executor(
                None,
                self._generate_sync,
                request
            )
            
            return response
        except Exception as e:
            raise Exception(f"Gemini API error: {str(e)}")

    def _generate_sync(self, request: AgentRequest) -> AgentResponse:
        """Synchronous wrapper for Gemini generation."""
        response = self.client.generate_content(
            request.prompt,
            generation_config=genai.types.GenerationConfig(
                max_output_tokens=request.max_tokens,
                temperature=request.temperature,
            )
        )
        
        content = response.text
        
        # Gemini returns usage in response
        # Estimate based on prompt and response length
        prompt_tokens = len(request.prompt.split())  # Rough estimate
        completion_tokens = len(content.split())
        cost = self.estimate_cost(prompt_tokens, completion_tokens)
        
        return AgentResponse(
            content=content,
            model=self.model,
            tokens_used=prompt_tokens + completion_tokens,
            cost_estimate=cost
        )

    def validate_api_key(self) -> bool:
        """Validate Gemini API key by making a test request."""
        try:
            self.client.generate_content("test")
            return True
        except Exception:
            return False

    def estimate_cost(self, prompt_tokens: int, completion_tokens: int) -> float:
        """
        Estimate cost for Gemini 1.5 Pro.
        Pricing: $1.25/MTok input, $5/MTok output (approximate)
        """
        input_cost = (prompt_tokens / 1_000_000) * 1.25
        output_cost = (completion_tokens / 1_000_000) * 5
        return input_cost + output_cost
