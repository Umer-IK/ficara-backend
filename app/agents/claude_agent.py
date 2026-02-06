import anthropic
import json
from typing import Optional, Dict, Any
from app.agents.base import BaseAgent, AgentRequest, AgentResponse


class ClaudeAgent(BaseAgent):
    """Claude API agent implementation with structured output support."""

    def __init__(self, api_key: str, model: str = "claude-sonnet-4-20250514"):
        """
        Initialize Claude agent.
        
        Args:
            api_key: Anthropic API key
            model: Claude model (default: claude-sonnet-4-20250514)
        """
        super().__init__(api_key, model)
        self.client = anthropic.Anthropic(api_key=api_key)

    async def generate(self, request: AgentRequest) -> AgentResponse:
        """Generate response using Claude API."""
        try:
            messages = [{"role": "user", "content": request.prompt}]
            
            kwargs = {
                "model": self.model,
                "max_tokens": request.max_tokens,
                "messages": messages,
            }
            
            # Add system prompt if provided
            if request.system_prompt:
                kwargs["system"] = request.system_prompt
            
            # Only set temperature if not using structured output
            if request.temperature != 0.7:  # non-default
                kwargs["temperature"] = request.temperature
            
            message = self.client.messages.create(**kwargs)
            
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

    async def generate_structured(
        self, 
        request: AgentRequest,
        schema: Dict[str, Any]
    ) -> AgentResponse:
        """
        Generate structured JSON response using Claude's tool use.
        
        Claude enforces structured output via tool use - we define a tool
        with the JSON schema as its input_schema, and Claude must call it.
        """
        try:
            # Create a tool that represents the expected output structure
            tool_name = "generate_artifact"
            tools = [
                {
                    "name": tool_name,
                    "description": "Generate the artifact with the specified structure. You MUST call this tool with your response.",
                    "input_schema": schema
                }
            ]
            
            # Modify prompt to instruct tool use
            enhanced_prompt = f"""{request.prompt}

IMPORTANT: You MUST respond by calling the '{tool_name}' tool with your complete response. Do not respond with plain text."""

            messages = [{"role": "user", "content": enhanced_prompt}]
            
            kwargs = {
                "model": self.model,
                "max_tokens": request.max_tokens,
                "messages": messages,
                "tools": tools,
                "tool_choice": {"type": "tool", "name": tool_name}  # Force tool use
            }
            
            if request.system_prompt:
                kwargs["system"] = request.system_prompt
            
            message = self.client.messages.create(**kwargs)
            
            # Extract tool use content
            content = None
            for block in message.content:
                if block.type == "tool_use" and block.name == tool_name:
                    content = json.dumps(block.input)
                    break
            
            if content is None:
                # Fallback: try to extract from text if tool use failed
                for block in message.content:
                    if hasattr(block, 'text'):
                        content = block.text
                        break
                
                if content is None:
                    raise Exception("Claude did not return expected tool use response")
            
            # Calculate tokens and cost
            prompt_tokens = message.usage.input_tokens
            completion_tokens = message.usage.output_tokens
            cost = self.estimate_cost(prompt_tokens, completion_tokens)
            
            return AgentResponse(
                content=content,
                model=self.model,
                tokens_used=prompt_tokens + completion_tokens,
                cost_estimate=cost,
                raw_response={"stop_reason": message.stop_reason}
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
        Estimate cost for Claude Sonnet 4.
        Pricing: $3/MTok input, $15/MTok output
        """
        input_cost = (prompt_tokens / 1_000_000) * 3
        output_cost = (completion_tokens / 1_000_000) * 15
        return input_cost + output_cost
