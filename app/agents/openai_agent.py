import openai
import json
from typing import Optional, Dict, Any
from app.agents.base import BaseAgent, AgentRequest, AgentResponse


class OpenAIAgent(BaseAgent):
    """OpenAI API agent implementation with structured output support."""

    def __init__(self, api_key: str, model: str = "gpt-4o"):
        """
        Initialize OpenAI agent.
        
        Args:
            api_key: OpenAI API key
            model: OpenAI model (default: gpt-4o)
        """
        super().__init__(api_key, model)
        self.client = openai.OpenAI(api_key=api_key)

    async def generate(self, request: AgentRequest) -> AgentResponse:
        """Generate response using OpenAI API."""
        try:
            messages = []
            
            if request.system_prompt:
                messages.append({"role": "system", "content": request.system_prompt})
            
            messages.append({"role": "user", "content": request.prompt})
            
            response = self.client.chat.completions.create(
                model=self.model,
                max_tokens=request.max_tokens,
                temperature=request.temperature,
                messages=messages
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

    async def generate_structured(
        self, 
        request: AgentRequest,
        schema: Dict[str, Any]
    ) -> AgentResponse:
        """
        Generate structured JSON response using OpenAI's response_format.
        
        OpenAI supports native JSON schema enforcement via response_format.
        """
        try:
            messages = []
            
            if request.system_prompt:
                messages.append({"role": "system", "content": request.system_prompt})
            
            # Add instruction for JSON output
            enhanced_prompt = f"""{request.prompt}

Respond with valid JSON that conforms to the required schema."""
            
            messages.append({"role": "user", "content": enhanced_prompt})
            
            # Build the response format with JSON schema
            response_format = {
                "type": "json_schema",
                "json_schema": {
                    "name": "artifact_response",
                    "strict": True,
                    "schema": schema
                }
            }
            
            response = self.client.chat.completions.create(
                model=self.model,
                max_tokens=request.max_tokens,
                messages=messages,
                response_format=response_format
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
                cost_estimate=cost,
                raw_response={"finish_reason": response.choices[0].finish_reason}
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
        Estimate cost for GPT-4o.
        Pricing: $2.50/MTok input, $10/MTok output
        """
        input_cost = (prompt_tokens / 1_000_000) * 2.5
        output_cost = (completion_tokens / 1_000_000) * 10
        return input_cost + output_cost
