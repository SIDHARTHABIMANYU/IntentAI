from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.chat import ChatRequest, ChatResponse
from app.services import llm_service

router = APIRouter(prefix="/chat", tags=["chat"])


@router.post("", response_model=ChatResponse)
def chat(payload: ChatRequest, db: Session = Depends(get_db)):
    messages = [m.model_dump() for m in payload.messages if m.role in ("user", "assistant")]
    if not messages:
        raise HTTPException(status_code=422, detail="No messages provided.")
    try:
        return llm_service.run_chat(db, messages)
    except llm_service.LLMNotConfigured as exc:
        raise HTTPException(status_code=503, detail=str(exc))
    except Exception as exc:  # provider / network errors
        raise HTTPException(status_code=502, detail=f"LLM error: {exc}")
