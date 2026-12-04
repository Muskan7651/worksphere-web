from typing import Any
from pydantic import BaseModel, ConfigDict, Field, field_validator

class EmailDispatchRequest(BaseModel):
    model_config = ConfigDict(extra="allow")
    provider: str = ""
    to_email: str = ""
    subject: str = ""
    body: str = ""

    @field_validator("to_email")
    @classmethod
    def _valid_email(cls, v: str) -> str:
        if not isinstance(v, str) or "@" not in v or "." not in v.split("@")[-1]:
            raise ValueError("Invalid email address")
        return v.strip()

    @field_validator("subject", "body")
    @classmethod
    def _non_empty_text(cls, v: str) -> str:
        if not isinstance(v, str) or not v.strip():
            raise ValueError("Field must not be empty")
        return v

class ObjectStorageUploadRequest(BaseModel):
    model_config = ConfigDict(extra="allow")
    provider: str = ""
    bucket: str = ""
    object_key: str = ""
    content_type: str = "application/octet-stream"
    size_bytes: int = 0

class SandboxSubscriptionRequest(BaseModel):
    model_config = ConfigDict(extra="allow")
    customer_id: str = ""
    plan_code: str = ""
    amount_cents: int = 0
    currency: str = "USD"
    idempotency_key: str = ""
    provider: str = ""

class WebhookEventRequest(BaseModel):
    model_config = ConfigDict(extra="allow")
    source: str = ""
    event_id: str = ""
    event_type: str = ""
    payload: dict[str, Any] = Field(default_factory=dict)
