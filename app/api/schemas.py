from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class DocumentUploadResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    document_type: Literal["cv", "jd"]
    filename: str
    media_type: str
    size_bytes: int = Field(gt=0)
    status: Literal["pending", "event_pending"]
    created_at: datetime


class CVUploadResponse(DocumentUploadResponse):
    document_type: Literal["cv"]


class JDUploadResponse(DocumentUploadResponse):
    document_type: Literal["jd"]


class MatchResult(BaseModel):
    candidate_id: UUID
    job_id: UUID
    score: float = Field(ge=0, le=1)
    rank: int = Field(ge=1)


class MatchResultsResponse(BaseModel):
    source_id: UUID
    matches: list[MatchResult]
