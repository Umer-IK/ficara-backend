"""
LLM Model Configuration & Pricing
Defines available models, defaults, and official pricing for all providers
"""

from enum import Enum
from typing import Dict, List, Tuple
from decimal import Decimal

# ============================================================================
# PROVIDER ENUMS
# ============================================================================

class LLMProvider(str, Enum):
    CLAUDE = "claude"
    OPENAI = "openai"
    GEMINI = "gemini"


# ============================================================================
# MODEL DEFINITIONS
# ============================================================================

class ModelConfig:
    """Configuration for a specific model"""
    
    def __init__(
        self,
        model_id: str,
        provider: LLMProvider,
        display_name: str,
        input_cost_per_1m_tokens: Decimal,  # Cost for 1M input tokens
        output_cost_per_1m_tokens: Decimal,  # Cost for 1M output tokens
        is_default: bool = False,
        context_window: int = 0,
        vision_capable: bool = False,
        supports_function_calling: bool = False
    ):
        self.model_id = model_id
        self.provider = provider
        self.display_name = display_name
        self.input_cost_per_1m_tokens = Decimal(str(input_cost_per_1m_tokens))
        self.output_cost_per_1m_tokens = Decimal(str(output_cost_per_1m_tokens))
        self.is_default = is_default
        self.context_window = context_window
        self.vision_capable = vision_capable
        self.supports_function_calling = supports_function_calling


# ============================================================================
# ANTHROPIC MODELS (Claude)
# Source: https://www.anthropic.com/pricing/claude
# Last Updated: January 2026
# ============================================================================

ANTHROPIC_MODELS = [
    ModelConfig(
        model_id="claude-opus-4-20250805",
        provider=LLMProvider.CLAUDE,
        display_name="Claude Opus 4 (Latest)",
        input_cost_per_1m_tokens=Decimal("15.00"),
        output_cost_per_1m_tokens=Decimal("45.00"),
        is_default=False,
        context_window=200000,
        vision_capable=True,
        supports_function_calling=True
    ),
    ModelConfig(
        model_id="claude-sonnet-4-20250514",
        provider=LLMProvider.CLAUDE,
        display_name="Claude Sonnet 4 (Mid-tier) ⭐ DEFAULT",
        input_cost_per_1m_tokens=Decimal("3.00"),
        output_cost_per_1m_tokens=Decimal("15.00"),
        is_default=True,  # DEFAULT FOR CLAUDE
        context_window=200000,
        vision_capable=True,
        supports_function_calling=True
    ),
    ModelConfig(
        model_id="claude-haiku-3-5-20241022",
        provider=LLMProvider.CLAUDE,
        display_name="Claude Haiku 3.5 (Fast & Cheap)",
        input_cost_per_1m_tokens=Decimal("0.80"),
        output_cost_per_1m_tokens=Decimal("4.00"),
        is_default=False,
        context_window=200000,
        vision_capable=True,
        supports_function_calling=True
    ),
]

# ============================================================================
# OPENAI MODELS (GPT)
# Source: https://openai.com/pricing
# Last Updated: January 2026
# ============================================================================

OPENAI_MODELS = [
    ModelConfig(
        model_id="gpt-4o",
        provider=LLMProvider.OPENAI,
        display_name="GPT-4o (Latest & Best)",
        input_cost_per_1m_tokens=Decimal("5.00"),
        output_cost_per_1m_tokens=Decimal("15.00"),
        is_default=False,
        context_window=128000,
        vision_capable=True,
        supports_function_calling=True
    ),
    ModelConfig(
        model_id="gpt-4-turbo",
        provider=LLMProvider.OPENAI,
        display_name="GPT-4 Turbo (Mid-tier) ⭐ DEFAULT",
        input_cost_per_1m_tokens=Decimal("10.00"),
        output_cost_per_1m_tokens=Decimal("30.00"),
        is_default=True,  # DEFAULT FOR OPENAI
        context_window=128000,
        vision_capable=True,
        supports_function_calling=True
    ),
    ModelConfig(
        model_id="gpt-3.5-turbo",
        provider=LLMProvider.OPENAI,
        display_name="GPT-3.5 Turbo (Fast & Cheap)",
        input_cost_per_1m_tokens=Decimal("0.50"),
        output_cost_per_1m_tokens=Decimal("1.50"),
        is_default=False,
        context_window=16385,
        vision_capable=False,
        supports_function_calling=True
    ),
]

# ============================================================================
# GOOGLE MODELS (Gemini)
# Source: https://ai.google.dev/pricing
# Last Updated: January 2026
# ============================================================================

GOOGLE_MODELS = [
    ModelConfig(
        model_id="gemini-2.0-flash",
        provider=LLMProvider.GEMINI,
        display_name="Gemini 2.0 Flash (Latest & Fast)",
        input_cost_per_1m_tokens=Decimal("0.075"),
        output_cost_per_1m_tokens=Decimal("0.30"),
        is_default=False,
        context_window=1000000,
        vision_capable=True,
        supports_function_calling=True
    ),
    ModelConfig(
        model_id="gemini-1.5-pro",
        provider=LLMProvider.GEMINI,
        display_name="Gemini 1.5 Pro (Mid-tier) ⭐ DEFAULT",
        input_cost_per_1m_tokens=Decimal("1.25"),
        output_cost_per_1m_tokens=Decimal("5.00"),
        is_default=True,  # DEFAULT FOR GEMINI
        context_window=1000000,
        vision_capable=True,
        supports_function_calling=True
    ),
    ModelConfig(
        model_id="gemini-1.5-flash",
        provider=LLMProvider.GEMINI,
        display_name="Gemini 1.5 Flash (Fast & Cheap)",
        input_cost_per_1m_tokens=Decimal("0.075"),
        output_cost_per_1m_tokens=Decimal("0.30"),
        is_default=False,
        context_window=1000000,
        vision_capable=True,
        supports_function_calling=True
    ),
]

# ============================================================================
# MODEL REGISTRY
# ============================================================================

ALL_MODELS = ANTHROPIC_MODELS + OPENAI_MODELS + GOOGLE_MODELS

# Index models by provider for quick lookup
MODELS_BY_PROVIDER: Dict[LLMProvider, List[ModelConfig]] = {
    LLMProvider.CLAUDE: ANTHROPIC_MODELS,
    LLMProvider.OPENAI: OPENAI_MODELS,
    LLMProvider.GEMINI: GOOGLE_MODELS,
}

# Index models by ID for quick lookup
MODELS_BY_ID: Dict[str, ModelConfig] = {
    model.model_id: model for model in ALL_MODELS
}

# Get default model for each provider
DEFAULT_MODELS_BY_PROVIDER: Dict[LLMProvider, ModelConfig] = {
    provider: next(m for m in models if m.is_default)
    for provider, models in MODELS_BY_PROVIDER.items()
}


# ============================================================================
# HELPER FUNCTIONS
# ============================================================================

def get_model_by_id(model_id: str) -> ModelConfig | None:
    """Get model configuration by model ID"""
    return MODELS_BY_ID.get(model_id)


def get_models_by_provider(provider: LLMProvider) -> List[ModelConfig]:
    """Get all models for a provider"""
    return MODELS_BY_PROVIDER.get(provider, [])


def get_default_model(provider: LLMProvider) -> ModelConfig:
    """Get default model for a provider"""
    return DEFAULT_MODELS_BY_PROVIDER[provider]


def validate_model_for_provider(provider: str, model_id: str) -> bool:
    """Return True if model_id is a valid model for the given provider (string)."""
    try:
        p = LLMProvider(provider)
    except ValueError:
        return False
    models = get_models_by_provider(p)
    return any(m.model_id == model_id for m in models)


def get_all_providers() -> List[LLMProvider]:
    """Get all available providers"""
    return list(MODELS_BY_PROVIDER.keys())


def calculate_token_cost(
    model_id: str,
    input_tokens: int,
    output_tokens: int
) -> Tuple[Decimal, Decimal, Decimal] | None:
    """
    Calculate cost for token usage
    
    Returns: (input_cost, output_cost, total_cost) or None if model not found
    All values in USD
    """
    model = get_model_by_id(model_id)
    if not model:
        return None
    
    # Calculate costs: (tokens / 1,000,000) * cost_per_1m_tokens
    input_cost = Decimal(input_tokens) / Decimal(1_000_000) * model.input_cost_per_1m_tokens
    output_cost = Decimal(output_tokens) / Decimal(1_000_000) * model.output_cost_per_1m_tokens
    total_cost = input_cost + output_cost
    
    return (
        input_cost.quantize(Decimal("0.0001")),  # 4 decimal places
        output_cost.quantize(Decimal("0.0001")),
        total_cost.quantize(Decimal("0.0001"))
    )


def calculate_cost(
    provider: str,
    model_id: str,
    input_tokens: int,
    output_tokens: int
) -> float:
    """Return total cost in USD for the given usage. Returns 0.0 if model not found."""
    result = calculate_token_cost(model_id, input_tokens, output_tokens)
    if result is None:
        return 0.0
    _, _, total = result
    return float(total)


def get_model_pricing() -> Dict[str, ModelConfig]:
    """Return mapping of model_id to ModelConfig for pricing lookup."""
    return MODELS_BY_ID


# ============================================================================
# PRICING DISCLAIMER
# ============================================================================

PRICING_DISCLAIMER = """
⚠️ ESTIMATED PRICING
The token costs shown are estimated based on publicly available pricing information 
from Anthropic, OpenAI, and Google as of January 2026. Actual costs may vary due to:
- Pricing updates from providers
- Volume discounts or special agreements
- Regional pricing differences
- Batch processing pricing (if applicable)

We recommend verifying costs with your provider's official pricing pages:
- Claude: https://www.anthropic.com/pricing/claude
- GPT: https://openai.com/pricing
- Gemini: https://ai.google.dev/pricing

This is for tracking purposes only and not a guarantee of actual billing.
"""
