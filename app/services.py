# app/services.py
from __future__ import annotations

import json
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.llm import get_structured_suggestion
from app.models import Project, LabelSchema, Item, Suggestion, Annotation
from app.schemas import SuggestionPayload


def _labels_from_schema(schema: LabelSchema) -> list[str]:
    raw = schema.labels or ""
    labels = []
    for line in raw.splitlines():
        s = line.strip()
        if not s:
            continue
        labels.append(s)
    return labels


def _parse_payload_json(payload_json: str) -> SuggestionPayload:
    obj = json.loads(payload_json)
    return SuggestionPayload.model_validate(obj)


async def create_project(session: AsyncSession, *, name: str, description: str) -> Project:
    p = Project(name=name, description=description)
    session.add(p)
    await session.commit()
    await session.refresh(p)
    return p


async def list_projects(session: AsyncSession) -> list[Project]:
    res = await session.execute(select(Project).order_by(Project.id.desc()))
    return list(res.scalars().all())


async def create_schema(session: AsyncSession, *, project_id: int, name: str, labels: str, guidelines: str) -> LabelSchema:
    s = LabelSchema(project_id=project_id, name=name, labels=labels, guidelines=guidelines)
    session.add(s)
    await session.commit()
    await session.refresh(s)
    return s


async def list_schemas(session: AsyncSession, *, project_id: int) -> list[LabelSchema]:
    res = await session.execute(select(LabelSchema).where(LabelSchema.project_id == project_id).order_by(LabelSchema.id.desc()))
    return list(res.scalars().all())


async def create_item(session: AsyncSession, *, project_id: int, external_id: str, text: str, meta: dict[str, Any]) -> Item:
    it = Item(project_id=project_id, external_id=external_id, text=text, meta_json=json.dumps(meta, ensure_ascii=False))
    session.add(it)
    await session.commit()
    await session.refresh(it)
    return it


async def list_items(session: AsyncSession, *, project_id: int, limit: int = 50, offset: int = 0) -> list[Item]:
    res = await session.execute(
        select(Item).where(Item.project_id == project_id).order_by(Item.id.desc()).limit(limit).offset(offset)
    )
    return list(res.scalars().all())


async def suggest_for_item(session: AsyncSession, *, item_id: int, schema_id: int, task: str) -> Suggestion:
    item = (await session.execute(select(Item).where(Item.id == item_id))).scalar_one()
    schema = (await session.execute(select(LabelSchema).where(LabelSchema.id == schema_id))).scalar_one()

    label_list = _labels_from_schema(schema)
    meta = json.loads(item.meta_json or "{}")

    llm_res = await get_structured_suggestion(task=task, label_list=label_list, guidelines=schema.guidelines or "", text=item.text, metadata=meta)
    payload_json = llm_res.content.strip()

    # validate and normalize
    payload = _parse_payload_json(payload_json)
    payload_json = payload.model_dump_json()

    sug = Suggestion(item_id=item.id, schema_id=schema.id, payload_json=payload_json, model=llm_res.model)
    session.add(sug)
    await session.commit()
    await session.refresh(sug)
    return sug


async def upsert_annotation(session: AsyncSession, *, item_id: int, schema_id: int, payload: SuggestionPayload, annotator: str) -> Annotation:
    res = await session.execute(select(Annotation).where(Annotation.item_id == item_id, Annotation.schema_id == schema_id))
    ann = res.scalar_one_or_none()
    if ann is None:
        ann = Annotation(item_id=item_id, schema_id=schema_id, payload_json=payload.model_dump_json(), annotator=annotator)
        session.add(ann)
    else:
        ann.payload_json = payload.model_dump_json()
        ann.annotator = annotator

    await session.commit()
    await session.refresh(ann)
    return ann


async def get_annotation(session: AsyncSession, *, item_id: int, schema_id: int) -> Annotation | None:
    res = await session.execute(select(Annotation).where(Annotation.item_id == item_id, Annotation.schema_id == schema_id))
    return res.scalar_one_or_none()
