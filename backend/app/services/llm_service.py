
from backend.app.core.config import settings

from backend.app.services.llm_providers.gemini import (
    generate_with_gemini,
    generate_answer as gemini_generate_answer,
    LLMConfigurationError,
    SQLGenerationError,
    AnswerGenerationError,
)


def _get_provider() -> str:
    provider = (settings.LLM_PROVIDER or "").strip().lower()

    if provider != "gemini":
        raise LLMConfigurationError(
            f"Unsupported or unavailable LLM provider: {provider or 'not configured'}"
        )

    return provider


def generate_sql(
    question: str,
    dataset_schema: dict
) -> dict:
    _get_provider()

    return generate_with_gemini(
        question=question,
        dataset_schema=dataset_schema
    )


def generate_answer(
    question: str,
    explanation: str,
    results: dict
) -> str:
    _get_provider()

    return gemini_generate_answer(
        question=question,
        explanation=explanation,
        results=results
    )
