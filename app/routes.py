# app/routes.py
from __future__ import annotations

import json
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import JSONResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.exc import IntegrityError

from app.db import get_session
from app.schemas import (
    ProjectCreate,
    ProjectOut,
    LabelSchemaCreate,
    LabelSchemaOut,
    ItemCreate,
    ItemOut,
    SuggestionOut,
    AnnotationUpsert,
    AnnotationOut,
    ExportRow,
    SuggestionPayload,
)
from app.services import (
    create_project,
    list_projects,
    create_schema,
    list_schemas,
    create_item,
    list_items,
    suggest_for_item,
    upsert_annotation,
    get_annotation,
)

router = APIRouter(prefix="/api")


@router.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@router.get("/projects", response_model=list[ProjectOut])
async def projects(session: AsyncSession = Depends(get_session)) -> list[ProjectOut]:
    return await list_projects(session)


@router.post("/projects", response_model=ProjectOut)
async def projects_create(body: ProjectCreate, session: AsyncSession = Depends(get_session)) -> ProjectOut:
    try:
        return await create_project(session, name=body.name, description=body.description)
    except IntegrityError as e:
        raise HTTPException(status_code=409, detail="Project name already exists") from e


@router.get("/projects/{project_id}/schemas", response_model=list[LabelSchemaOut])
async def schemas(project_id: int, session: AsyncSession = Depends(get_session)) -> list[LabelSchemaOut]:
    return await list_schemas(session, project_id=project_id)


@router.post("/projects/{project_id}/schemas", response_model=LabelSchemaOut)
async def schemas_create(project_id: int, body: LabelSchemaCreate, session: AsyncSession = Depends(get_session)) -> LabelSchemaOut:
    try:
        return await create_schema(session, project_id=project_id, name=body.name, labels=body.labels, guidelines=body.guidelines)
    except IntegrityError as e:
        raise HTTPException(status_code=409, detail="Schema name already exists for project") from e


@router.get("/projects/{project_id}/items", response_model=list[ItemOut])
async def items(
    project_id: int,
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    session: AsyncSession = Depends(get_session),
) -> list[ItemOut]:
    return await list_items(session, project_id=project_id, limit=limit, offset=offset)


@router.post("/projects/{project_id}/items", response_model=ItemOut)
async def items_create(project_id: int, body: ItemCreate, session: AsyncSession = Depends(get_session)) -> ItemOut:
    return await create_item(session, project_id=project_id, external_id=body.external_id, text=body.text, meta=body.meta)


@router.post("/suggestions")
async def create_suggestion(
    item_id: int = Query(..., ge=1),
    schema_id: int = Query(..., ge=1),
    task: str = Query(default="classification", pattern="^(classification|spans)$"),
    session: AsyncSession = Depends(get_session),
) -> SuggestionOut:
    sug = await suggest_for_item(session, item_id=item_id, schema_id=schema_id, task=task)
    return sug


@router.get("/annotations", response_model=AnnotationOut)
async def read_annotation(
    item_id: int = Query(..., ge=1),
    schema_id: int = Query(..., ge=1),
    session: AsyncSession = Depends(get_session),
) -> AnnotationOut:
    ann = await get_annotation(session, item_id=item_id, schema_id=schema_id)
    if ann is None:
        raise HTTPException(status_code=404, detail="not found")
    return ann


@router.get("/annotations", response_model=AnnotationOut)
async def read_annotation(
    item_id: int = Query(..., ge=1),
    schema_id: int = Query(..., ge=1),
    session: AsyncSession = Depends(get_session),
) -> AnnotationOut:
    ann = await get_annotation(session, item_id=item_id, schema_id=schema_id)
    if ann is None:
        raise HTTPException(status_code=404, detail="not found")
    return ann


@router.get("/export")
async def export_project(
    project_id: int = Query(..., ge=1),
    schema_id: int = Query(..., ge=1),
    limit: int = Query(default=1000, ge=1, le=10000),
    offset: int = Query(default=0, ge=0),
    session: AsyncSession = Depends(get_session),
) -> list[ExportRow]:
    items_ = await list_items(session, project_id=project_id, limit=limit, offset=offset)
    out: list[ExportRow] = []
    for it in items_:
        meta = json.loads(it.meta_json or "{}")
        ann = await get_annotation(session, item_id=it.id, schema_id=schema_id)
        payload: SuggestionPayload | None = None
        if ann is not None:
            payload = SuggestionPayload.model_validate(json.loads(ann.payload_json))
        out.append(
            ExportRow(
                item_id=it.id,
                external_id=it.external_id,
                text=it.text,
                meta=meta,
                annotation=payload,
            )
        )
    return out
