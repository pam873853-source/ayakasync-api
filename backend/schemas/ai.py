from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    prompt: str = Field(min_length=1, max_length=8000)
    model: str | None = Field(default=None, max_length=128)
    system_prompt: str | None = Field(default=None, max_length=4000)
    temperature: float = Field(default=0.2, ge=0, le=2)


class TranslateRequest(BaseModel):
    text: str = Field(min_length=1, max_length=8000)
    target_language: str = Field(min_length=1, max_length=64)
    source_language: str | None = Field(default=None, max_length=64)
    model: str | None = Field(default=None, max_length=128)


class SummarizeRequest(BaseModel):
    text: str = Field(min_length=1, max_length=20000)
    max_words: int | None = Field(default=None, ge=1, le=2000)
    model: str | None = Field(default=None, max_length=128)
