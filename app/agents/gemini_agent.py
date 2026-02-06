import google.generativeai as genai
import json
from typing import Optional, Dict, Any
from app.agents.base import BaseAgent, AgentRequest, AgentResponse


class GeminiAgent(BaseAgent):
    """Google Gemini API agent implementation with structured output support."""

    def __init__(self, api_key: str, model: str = "gemini-1.5-pro"):
        """
        Initialize Gemini agent.
        
        Args:
            api_key: Google Gemini API key
            model: Gemini model (default: gemini-1.5-pro)
        """
        super().__init__(api_key, model)
        genai.configure(api_key=api_key)
        self.model_instance = genai.GenerativeModel(model)

    async def generate(self, request: AgentRequest) -> AgentResponse:
        """Generate response using Gemini API."""
        try:
            import asyncio
            loop = asyncio.get_event_loop()
            
            response = await loop.run_in_executor(
                None,
                self._generate_sync,
                request,
                None
            )
            
            return response
        except Exception as e:
            raise Exception(f"Gemini API error: {str(e)}")

    async def generate_structured(
        self, 
        request: AgentRequest,
        schema: Dict[str, Any]
    ) -> AgentResponse:
        """
        Generate structured JSON response using Gemini's response_schema.
        
        Gemini supports JSON schema enforcement via generation_config.
        """
        try:
            import asyncio
            loop = asyncio.get_event_loop()
            
            response = await loop.run_in_executor(
                None,
                self._generate_sync,
                request,
                schema
            )
            
            return response
        except Exception as e:
            raise Exception(f"Gemini API error: {str(e)}")

    def _generate_sync(
        self, 
        request: AgentRequest, 
        schema: Optional[Dict[str, Any]] = None
    ) -> AgentResponse:
        """Synchronous wrapper for Gemini generation."""
        
        # Build generation config
        generation_config = {
            "max_output_tokens": request.max_tokens,
            "temperature": request.temperature,
        }
        
        # Add JSON schema if provided
        if schema:
            generation_config["response_mime_type"] = "application/json"
            generation_config["response_schema"] = self._convert_to_gemini_schema(schema)
        
        # Build prompt with system instruction if provided
        prompt = request.prompt
        if request.system_prompt:
            prompt = f"{request.system_prompt}\n\n{prompt}"
        
        if schema:
            prompt += "\n\nRespond with valid JSON that conforms to the required schema."
        
        response = self.model_instance.generate_content(
            prompt,
            generation_config=genai.types.GenerationConfig(**generation_config)
        )
        
        content = response.text
        
        # Gemini doesn't always return token counts reliably
        # Estimate based on text length (rough approximation)
        prompt_tokens = len(prompt.split()) * 1.3  # Rough token estimate
        completion_tokens = len(content.split()) * 1.3
        cost = self.estimate_cost(int(prompt_tokens), int(completion_tokens))
        
        return AgentResponse(
            content=content,
            model=self.model,
            tokens_used=int(prompt_tokens + completion_tokens),
            cost_estimate=cost
        )

    def _convert_to_gemini_schema(self, json_schema: Dict[str, Any]) -> Dict[str, Any]:
        """
        Convert standard JSON Schema to Gemini's schema format.
        
        Gemini uses a slightly different schema format, particularly for
        nested objects and arrays.
        """
        def convert_type(schema_part: Dict[str, Any]) -> Dict[str, Any]:
            """Recursively convert schema types."""
            result = {}
            
            schema_type = schema_part.get("type")
            
            if schema_type == "object":
                result["type"] = "OBJECT"
                if "properties" in schema_part:
                    result["properties"] = {
                        k: convert_type(v) 
                        for k, v in schema_part["properties"].items()
                    }
                if "required" in schema_part:
                    result["required"] = schema_part["required"]
                    
            elif schema_type == "array":
                result["type"] = "ARRAY"
                if "items" in schema_part:
                    result["items"] = convert_type(schema_part["items"])
                    
            elif schema_type == "string":
                result["type"] = "STRING"
                if "enum" in schema_part:
                    result["enum"] = schema_part["enum"]
                    
            elif schema_type == "integer":
                result["type"] = "INTEGER"
                
            elif schema_type == "number":
                result["type"] = "NUMBER"
                
            elif schema_type == "boolean":
                result["type"] = "BOOLEAN"
            
            if "description" in schema_part:
                result["description"] = schema_part["description"]
            
            return result
        
        return convert_type(json_schema)

    def validate_api_key(self) -> bool:
        """Validate Gemini API key by making a test request."""
        try:
            self.model_instance.generate_content("test")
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
