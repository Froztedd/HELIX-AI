"""
Gemini LLM client wrapper (Tier 2).

Thin wrapper around the Google GenAI SDK with:
  - Retry logic for rate limits / transient errors
  - Streaming support for SSE token delivery to frontend
  - Consistent model selection from config
"""
import asyncio
from typing import AsyncGenerator, Optional
import google.generativeai as genai
from google.api_core import retry

from helix.config import settings

_client_initialized = False

def _init_client():
    global _client_initialized
    if not _client_initialized:
        if not settings.gemini_api_key:
            raise ValueError("GEMINI_API_KEY environment variable is not set. Required for Tier 2 analysis.")
        genai.configure(api_key=settings.gemini_api_key)
        _client_initialized = True

@retry.Retry(predicate=retry.if_transient_error, initial=1.0, maximum=10.0, multiplier=2.0, deadline=30.0)
async def call(
    system_prompt: str,
    user_message: str,
    max_tokens: int = 1024,
    model: Optional[str] = None,
) -> str:
    """
    Make a single Gemini API call and return the response text.
    """
    _init_client()
    model_name = model or settings.gemini_model
    
    generation_config = genai.types.GenerationConfig(
        max_output_tokens=max_tokens,
    )
    
    llm = genai.GenerativeModel(
        model_name=model_name,
        system_instruction=system_prompt,
    )
    
    response = await llm.generate_content_async(
        user_message,
        generation_config=generation_config
    )
    return response.text

@retry.Retry(predicate=retry.if_transient_error, initial=1.0, maximum=10.0, multiplier=2.0, deadline=30.0)
async def stream(
    system_prompt: str,
    user_message: str,
    max_tokens: int = 1024,
    model: Optional[str] = None,
) -> AsyncGenerator[str, None]:
    """
    Stream a Gemini API response, yielding text delta chunks.
    Used by the /api/analysis SSE endpoint to push tokens to the frontend.
    """
    _init_client()
    model_name = model or settings.gemini_model
    
    generation_config = genai.types.GenerationConfig(
        max_output_tokens=max_tokens,
    )
    
    llm = genai.GenerativeModel(
        model_name=model_name,
        system_instruction=system_prompt,
    )
    
    response = await llm.generate_content_async(
        user_message,
        generation_config=generation_config,
        stream=True
    )
    
    async for chunk in response:
        if chunk.text:
            yield chunk.text
