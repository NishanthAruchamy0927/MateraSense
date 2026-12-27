from typing import Any, Dict, List, Literal

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field, field_validator
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db
from app.core.security import actor_from_request, require_access
from app.services.agent_service import AgentError, agent_configured, run_agent
from app.services.audit_service import write_audit

router = APIRouter(prefix="/agent", tags=["Assistant"], dependencies=[Depends(require_access)])


class AgentMessage(BaseModel):
    role: Literal["user", "assistant"]
    text: str = Field(..., min_length=1, max_length=8000)


class AgentChatRequest(BaseModel):
    messages: List[AgentMessage] = Field(..., min_length=1, max_length=20)
    language: Literal["en", "hi", "gu"] = "en"
    current_path: str = Field(default="/", max_length=200)

    @field_validator("messages")
    @classmethod
    def _last_message_is_a_question(cls, value: List[AgentMessage]) -> List[AgentMessage]:
        if value[-1].role != "user":
            raise ValueError("The last message must come from the user.")
        return value


class AgentChatResponse(BaseModel):
    reply: str
    actions: List[Dict[str, Any]]
    tools_used: List[str]


class AgentStatus(BaseModel):
    configured: bool
    model: str


@router.get("/status", response_model=AgentStatus)
def agent_status():
    return AgentStatus(configured=agent_configured(), model=settings.GEMINI_MODEL)


@router.post("/chat", response_model=AgentChatResponse)
def agent_chat(payload: AgentChatRequest, request: Request, db: Session = Depends(get_db)):
    outcome, tools, failure = "success", [], None
    result = None
    try:
        result = run_agent(
            db,
            [m.model_dump() for m in payload.messages],
            language=payload.language,
            current_path=payload.current_path,
        )
        tools = result.tools_used
    except AgentError as exc:
        outcome, failure = "error", exc
    # Ward data may have left this machine, so record that it happened - never the conversation itself.
    if agent_configured():
        write_audit(
            db, actor=actor_from_request(request), action="agent.chat", outcome=outcome,
            operation_id=getattr(request.state, "operation_id", None),
            details={"model": settings.GEMINI_MODEL, "tools_used": tools},
        )
    if failure is not None:
        raise HTTPException(status_code=failure.status_code, detail=failure.message)
    return AgentChatResponse(reply=result.reply, actions=result.actions, tools_used=tools)
