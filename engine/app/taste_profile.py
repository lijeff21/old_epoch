from __future__ import annotations

import json
from typing import Any

from openai import OpenAI


def _trace_span(langfuse: Any, name: str, input_data: Any):
    if not langfuse:
        return None
    try:
        trace = langfuse.client.trace(name="epoch-engine", input=input_data)
        return trace.span(name=name)
    except Exception:
        return None


def build_taste_profile(deps: Any, idea_one_liner: str, stage: str) -> dict[str, Any]:
    """Turn a short idea into a structured taste/profile object.

    This is designed to improve:
    - internet discovery queries
    - personalization
    - downstream guidance quality
    """

    # Deterministic fallback (no-key mode)
    if not deps.openai_api_key:
        q = idea_one_liner.strip()
        return {
            "intent_summary": q[:200],
            "stage": stage,
            "search_queries": [q] if q else [],
            "keywords": [w for w in q.replace(",", " ").split()[:12]],
        }

    prompt = {
        "task": "Extract a structured taste/profile from a user's one-line song idea.",
        "idea_one_liner": idea_one_liner,
        "stage": stage,
        "output_schema": {
            "intent_summary": "short paraphrase",
            "genre_neighborhood": ["tags"],
            "mood_palette": ["adjectives"],
            "rhythm_descriptors": ["groove keywords"],
            "instrumentation": ["likely instruments / roles"],
            "mixing_priorities": ["if stage is mixing/mastering, what to focus"],
            "search_queries": [
                "3-8 queries suitable for YouTube/Google search, mixing artist+genre+tempo+vibe"
            ],
            "avoid": ["things to avoid"],
        },
        "constraints": [
            "Return valid JSON only.",
            "Keep arrays short (<= 10 items).",
            "Make search_queries practical and diverse.",
        ],
    }

    span = _trace_span(deps.langfuse, name="taste_profile_builder", input_data=prompt)
    try:
        client = OpenAI(api_key=deps.openai_api_key)
        resp = client.chat.completions.create(
            model=str(getattr(deps, "openai_model", "gpt-4o-mini")),
            messages=[
                {
                    "role": "system",
                    "content": "You are a music taste profiler. Respond ONLY with JSON.",
                },
                {"role": "user", "content": json.dumps(prompt)},
            ],
            response_format={"type": "json_object"},
            temperature=0.2,
        )
        content = resp.choices[0].message.content or "{}"
        data = json.loads(content)
        if span:
            try:
                span.end(output={"ok": True})
            except Exception:
                pass
        return data
    except Exception:
        return {
            "intent_summary": idea_one_liner[:200],
            "stage": stage,
            "search_queries": [idea_one_liner],
            "keywords": [w for w in idea_one_liner.replace(",", " ").split()[:12]],
        }

