# app/llm.py
from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any, Optional

import httpx

from app.config import settings


@dataclass(frozen=True)
class LLMResult:
    model: str
    content: str


class OpenAICompatClient:
    def __init__(self, base_url: str, api_key: str, timeout_s: float = 30.0) -> None:
        self._base_url = base_url.rstrip("/")
        self._api_key = api_key
        self._timeout = timeout_s

    async def chat_completions(self, *, model: str, messages: list[dict[str, Any]], temperature: float, top_p: float, max_tokens: int) -> LLMResult:
        url = f"{self._base_url}/chat/completions"
        headers = {"Content-Type": "application/json"}
        if self._api_key:
            headers["Authorization"] = f"Bearer {self._api_key}"

        payload: dict[str, Any] = {
            "model": model,
            "messages": messages,
            "temperature": temperature,
            "top_p": top_p,
            "max_tokens": max_tokens,
        }

        async with httpx.AsyncClient(timeout=self._timeout) as client:
            resp = await client.post(url, headers=headers, json=payload)
            resp.raise_for_status()
            data = resp.json()

        choice = data["choices"][0]
        content = choice["message"]["content"]
        used_model = data.get("model", model)
        return LLMResult(model=used_model, content=content)


def _fallback_json(task: str, labels: list[str], text: str) -> str:
    if task == "classification":
        best = labels[0] if labels else "UNLABELED"
        return json.dumps({"task": "classification", "labels": [best], "spans": [], "rationale": "fallback"}, ensure_ascii=False)
    if task == "spans":
        spans = []
        if labels and text:
            needle = labels[0]
            idx = text.lower().find(needle.lower())
            if idx != -1:
                spans.append({"label": labels[0], "start": idx, "end": idx + len(needle), "text": text[idx : idx + len(needle)]})
        return json.dumps({"task": "spans", "labels": [], "spans": spans, "rationale": "fallback"}, ensure_ascii=False)
    return json.dumps({"task": "classification", "labels": ["UNLABELED"], "spans": [], "rationale": "fallback"}, ensure_ascii=False)


async def get_structured_suggestion(
    *,
    task: str,
    label_list: list[str],
    guidelines: str,
    text: str,
    metadata: Optional[dict[str, Any]] = None,
) -> LLMResult:
    metadata = metadata or {}

    if not settings.llm_api_key:
        return LLMResult(model="fallback", content=_fallback_json(task, label_list, text))

    system = (
        "You are an annotation assistant. "
        "Return ONLY valid minified JSON (no markdown, no code fences). "
        "Schema:\n"
        '{"task":"classification|spans","labels":[...],"spans":[{"label":str,"start":int,"end":int,"text":str}],"rationale":str}\n'
        "Rules:\n"
        "- For classification: put 1..N labels in labels; spans must be empty.\n"
        "- For spans: labels must be empty; spans must contain 0..N spans with character offsets into the given text.\n"
        "- Use only labels from the provided label set.\n"
        "- If uncertain, prefer fewer outputs.\n"
        "- Ensure offsets are within bounds and start<end.\n"
    )

    user = {
        "task": task,
        "labels_allowed": label_list,
        "guidelines": guidelines,
        "metadata": metadata,
        "text": text,
    }

    client = OpenAICompatClient(settings.llm_base_url, settings.llm_api_key)
    res = await client.chat_completions(
        model=settings.llm_model,
        messages=[
            {"role": "system", "content": system},
            {"role": "user", "content": json.dumps(user, ensure_ascii=False)},
        ],
        temperature=settings.suggestion_temperature,
        top_p=settings.suggestion_top_p,
        max_tokens=settings.suggestion_max_tokens,
    )
    return res
