from fastapi import APIRouter, Depends

from backend.middleware.api_auth import require_api_key
from backend.schemas.ai import ChatRequest, SummarizeRequest, TranslateRequest
from backend.services import ai_service
from backend.utils.response import success

router = APIRouter(prefix="/api/ai", tags=["AI"])


@router.get("/models")
async def models(key=Depends(require_api_key)):
    data = await ai_service.list_models()
    return success("AI models retrieved", {"models": data})


@router.post("/chat")
async def chat(payload: ChatRequest, key=Depends(require_api_key)):
    reply = await ai_service.chat_completion(payload.prompt, payload.model, payload.system_prompt, payload.temperature)
    return success("AI response generated", {"reply": reply, "model": payload.model or None})


@router.post("/translate")
async def translate(payload: TranslateRequest, key=Depends(require_api_key)):
    translated = await ai_service.translate_text(payload.text, payload.target_language, payload.source_language, payload.model)
    return success("Translation generated", {"translated_text": translated, "target_language": payload.target_language})


@router.post("/summarize")
async def summarize(payload: SummarizeRequest, key=Depends(require_api_key)):
    summary = await ai_service.summarize_text(payload.text, payload.max_words, payload.model)
    return success("Summary generated", {"summary": summary})
