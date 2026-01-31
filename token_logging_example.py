"""
Example: Logging Token Usage After LLM API Call
Add this to your LLM call handler
"""

from app.services.token_usage_service import TokenUsageService
from app.config.llm_models import calculate_token_cost


async def call_llm_api(
    user_id: UUID,
    organization_id: UUID,
    project_id: UUID,
    provider: str,
    model_id: str,
    prompt: str,
    db: AsyncSession
):
    """
    Example: Call LLM API and log token usage
    """
    
    # Call LLM provider
    if provider == "claude":
        response = await call_claude_api(model_id, prompt)
    elif provider == "openai":
        response = await call_openai_api(model_id, prompt)
    elif provider == "gemini":
        response = await call_gemini_api(model_id, prompt)
    else:
        raise ValueError(f"Unknown provider: {provider}")
    
    # Extract token counts from response
    input_tokens = response.get("usage", {}).get("input_tokens", 0)
    output_tokens = response.get("usage", {}).get("output_tokens", 0)
    api_request_id = response.get("id")
    
    # Log token usage
    service = TokenUsageService(db)
    await service.log_token_usage(
        scope="user" if not organization_id else "organization",
        user_id=user_id,
        organization_id=organization_id,
        project_id=project_id,
        provider=provider,
        model_id=model_id,
        input_tokens=input_tokens,
        output_tokens=output_tokens,
        api_request_id=api_request_id,
        status="success"
    )
    
    return response


async def handle_llm_error(
    user_id: UUID,
    organization_id: UUID,
    project_id: UUID,
    provider: str,
    model_id: str,
    error: Exception,
    db: AsyncSession
):
    """
    Example: Log LLM API errors
    """
    
    service = TokenUsageService(db)
    await service.log_token_usage(
        scope="user" if not organization_id else "organization",
        user_id=user_id,
        organization_id=organization_id,
        project_id=project_id,
        provider=provider,
        model_id=model_id,
        input_tokens=0,
        output_tokens=0,
        status="error",
        error_message=str(error)
    )
