from typing import Optional

from pydantic import BaseModel


class RagRequest(BaseModel):
    question: str
    process:Optional[str] = None
    doc_type:Optional[str] = None
    version:Optional[str] = None


class RagSource(BaseModel):
    chunk_id: str
    source: str
    content: str
    distance: float


class RagResponse(BaseModel):
    answer: str
    sources: list[RagSource]
