import json

from openai import OpenAI, APIError, APIConnectionError

from backend.app.core.config import settings
from backend.app.services.llm_providers.gemini import (
    generate_with_gemini
)
from backend.app.services.llm_providers.gemini import (
    generate_answer as gemini_generate_answer
)

class LLMConfigurationError(Exception):
    pass 

class SQLgenerationError(Exception):
    pass


def get_openai_client():
    if not settings.OPENAI_API_KEY:
        raise LLMConfigurationError(
            "OPENAI_API_KEY is not configured."
        )

    return OpenAI(api_key=settings.OPENAI_API_KEY, 
                  base_url="https://googleapis.com")


def generate_sql(
        question: str,
        dataset_schema: dict 
) -> dict:

    provider = settings.LLM_PROVIDER.lower()

    if provider == "gemini":
        return generate_with_gemini(
            question,
            dataset_schema
        )

    raise ValueError(
        f"Unsupported LLM provider: {provider}"
    )


def generate_answer(
        question: str,
        explanation: str,
        results: dict
) -> str:

    provider = settings.LLM_PROVIDER.lower()

    if provider == "gemini":
        return gemini_generate_answer(
            question,
            explanation,
            results 
        )

    elif provider == "openai":
        raise NotImplementedError(
            "OpenAI answer generation is not implemented yet."
        )

    raise ValueError(
        f"Unsupported LLM provider: {provider}"
    )

    # schema_description = json.dumps(
    #     dataset_schema,
    #     indent=2
    # )

#     system_prompt = """
# You are the SQL generation engine for InsightAI.

# Your tast is to translate a user's business question
# into a PostgreSQL SELECT query.

# Rules:
# 1. Generate only read-only SELECT queries.
# 2. Query only the table specified in the supplied schema.
# 3. Use only columns supplied in the schema.
# 4. Always use the actual database column names.
# 5. Never invent tables or columns.
# 6. Do not generate INSERT, UPDATE, DELETE, DROP,
#    ALTER< CREATE, TRUNCATE or other write operations.
# 7. Use explicit column names instead of SELECT *.
# 8. Add a reasonable LIMIT when returning records.
# 9. Return valid PostgreSQL SQL.
# 10. If the question cannot be answered using the
#     supplied schema, indicate that it cannot be answered.

# Return a JSoN object with exactly these fields:
# {
#     "sql": "SQL query or null",
#     "explanation": "Short explanation",
#     "answerable": true
# }
# """

#     user_prompt = f"""
# DATASET SCHEMA:
# {schema_description}

# USER QUESTION: 
# {question}

# Generate the appropriate PostgreSQL query.
# """
#     try:
#         response = client.chat.completions.create(
#             model=settings.OPENAI_MODEL,
#             messages=[
#                 {
#                     "role": "system",
#                     "content": system_prompt
#                 },
#                 {
#                     "role": "user",
#                     "content": user_prompt
#                 }
#             ],
#             response_format={"type": "json_object"},
#             temperature=0
#         )

#         content = response.choices[0].message.content

#         if not content:
#             raise SQLgenerationError(
#                 "The model returned an empty response."
#             )

#         result = json.loads(content)

#         if not isinstance(result, dict):
#             raise SQLgenerationError(
#                 "The model returned an invalid response."
#             )

#         if not all(
#             key in result
#             for key in ("sql", "explanation", "answerable")
#         ):
#             raise SQLgenerationError(
#                 "The model response is missing required fields."
#             )

#         if not isinstance(result["answerable"], bool):
#             raise SQLgenerationError(
#                 "The answerable field must be a boolean."
#             )

#         if result["answerable"] and not isinstance(result["sql"], str):
#             raise SQLgenerationError(
#                 "The model did not return a valid SQL string."
#             )

#         return result

#     except (APIConnectionError, APIError) as error:
#         raise SQLgenerationError(
#             "Could not communicate with the LLM provider."
#         ) from error 

#     except json.JSONDecodeError as error:
#         raise SQLgenerationError(
#             "The model returned invalid JSON."
#         ) from error 