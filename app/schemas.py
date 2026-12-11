from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field, field_validator


class ParsedRequest(BaseModel):
    intent: str = ""
    topic_or_item: str = ""
    period: Optional[str] = None
    preferred_format: Optional[str] = None
    business_profile_id: Optional[str] = None


class InvokeInput(BaseModel):
    parsed_request: Optional[ParsedRequest] = None
    contexto_previo: Dict[str, Any] = Field(default_factory=dict)
    correction_payload: Optional[Dict[str, Any]] = None


class InvokeRequest(BaseModel):
    execution_id: str
    business_profile_id: Optional[str] = None
    iteration: int = 1
    contract_version: Optional[str] = None
    step: Optional[int] = None
    agent_id: Optional[str] = None
    user_request: Optional[str] = None
    input: Optional[InvokeInput] = None
    parsed_request: Optional[ParsedRequest] = None
    contexto_previo: Optional[Dict[str, Any]] = None
    correction_payload: Optional[Dict[str, Any]] = None

    def resolved(self):
        inp = self.input or InvokeInput()
        return InvokeInput(
            parsed_request=inp.parsed_request or self.parsed_request,
            contexto_previo=inp.contexto_previo or self.contexto_previo or {},
            correction_payload=inp.correction_payload or self.correction_payload,
        )


class CopyOutput(BaseModel):
    caption: str
    hashtags: List[str]
    cta: str

    @field_validator("caption", "cta")
    @classmethod
    def no_vacio(cls, v):
        if not v or not v.strip():
            raise ValueError("vacío")
        return v.strip()

    @field_validator("hashtags")
    @classmethod
    def hashtags_validos(cls, v):
        out = []
        for h in v:
            h = h.strip().replace(" ", "")
            if not h:
                continue
            out.append(h if h.startswith("#") else "#" + h)
        if not out:
            raise ValueError("sin hashtags")
        return out


class AgentError(Exception):
    def __init__(self, code, message):
        super().__init__(message)
        self.code = code
        self.message = message
