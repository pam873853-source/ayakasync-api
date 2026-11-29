from typing import Any

import httpx

from backend.config import get_settings
from backend.utils.response import AppError


def ai_provider_configured() -> bool:
    s = get_settings()
    return bool(s.ai_api_base_url and s.ai_api_key)


def ensure_ai_provider() -> None:
    if not ai_provider_configured():
        raise AppError("AI provider is not configured", code=503, error_type="AI_PROVIDER_NOT_CONFIGURED")


def provider_headers() -> dict:
    s = get_settings()
    return {"Authorization": f"Bearer {s.ai_api_key}", "Content-Type": "application/json"}


async def list_models() -> list[dict]:
    ensure_ai_provider()
    s = get_settings()
    async with httpx.AsyncClient(timeout=30) as client:
        response = await client.get(f"{s.ai_api_base_url.rstrip('/')}/models", headers=provider_headers())
    if response.status_code >= 400:
        raise AppError("AI provider models request failed", code=502, error_type="AI_PROVIDER_ERROR")
    payload = response.json()
    data = payload.get("data", payload if isinstance(payload, list) else [])
    return data


async def chat_completion(prompt: str, model: str | None, system_prompt: str | None, temperature: float) -> str:
    ensure_ai_provider()
    s = get_settings()
    selected_model = model or s.ai_default_model
    if not selected_model:
        raise AppError("AI model is not configured", code=503, error_type="AI_MODEL_NOT_CONFIGURED")
    messages = []
    if system_prompt:
        messages.append({"role": "system", "content": system_prompt})
    messages.append({"role": "user", "content": prompt})
    body: dict[str, Any] = {"model": selected_model, "messages": messages, "temperature": temperature}
    async with httpx.AsyncClient(timeout=60) as client:
        response = await client.post(f"{s.ai_api_base_url.rstrip('/')}/chat/completions", headers=provider_headers(), json=body)
    if response.status_code >= 400:
        raise AppError("AI provider chat request failed", code=502, error_type="AI_PROVIDER_ERROR")
    payload = response.json()
    try:
        return payload["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError) as exc:
        raise AppError("AI provider returned an invalid response", code=502, error_type="AI_PROVIDER_ERROR") from exc


async def translate_text(text: str, target_language: str, source_language: str | None, model: str | None) -> str:
    prompt = (
        f"Translate the following text to {target_language}. "
        + (f"Source language: {source_language}. " if source_language else "")
        + "Return only the translation.\n\n"
        + text
    )
    return await chat_completion(prompt, model, "You are a precise translation engine.", 0.1)


async def summarize_text(text: str, max_words: int | None, model: str | None) -> str:
    prompt = "Summarize the following text clearly."
    if max_words:
        prompt += f" Use at most {max_words} words."
    prompt += "\n\n" + text
    return await chat_completion(prompt, model, "You are a concise summarizer.", 0.2)
