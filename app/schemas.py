# app/schemas.py
from __future__ import annotations

from typing import Any, Literal, Optional
from pydantic import BaseModel, Field


class ProjectCreate(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    description: str = Field(default="", max_length=1000)


class ProjectOut(BaseModel):
    id: int
    name: str
    description: str

    class Config:
        from_attributes = True


class LabelSchemaCreate(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    labels: str = Field(default="")
    guidelines: str = Field(default="")


class LabelSchemaOut(BaseModel):
    id: int
    project_id: int
    name: str
    labels: str
    guidelines: str

    class Config:
        from_attributes = True


class ItemCreate(BaseModel):
    external_id: str = Field(default="", max_length=200)
    text: str = Field(min_length=1)
    meta: dict[str, Any] = Field(default_factory=dict)


class ItemOut(BaseModel):
    id: int
    project_id: int
    external_id: str
    text: str
    meta_json: str

    class Config:
        from_attributes = True


TaskType = Literal["classification", "spans"]


class Span(BaseModel):
    label: str
    start: int
    end: int
    text: Optional[str] = None


class SuggestionPayload(BaseModel):
    task: TaskType
    labels: list[str] = Field(default_factory=list)
    spans: list[Span] = Field(default_factory=list)
    rationale: str = ""


class SuggestionOut(BaseModel):
    id: int
    item_id: int
    schema_id: int
    payload_json: str
    model: str

    class Config:
        from_attributes = True


class AnnotationUpsert(BaseModel):
    payload: SuggestionPayload
    annotator: str = Field(default="human", max_length=200)


class AnnotationOut(BaseModel):
    id: int
    item_id: int
    schema_id: int
    payload_json: str
    annotator: str

    class Config:
        from_attributes = True


class ExportRow(BaseModel):
    item_id: int
    external_id: str
    text: str
    meta: dict[str, Any]
    annotation: SuggestionPayload | None
