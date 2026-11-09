from __future__ import annotations

import json
from typing import Any

from openai import OpenAI

from .schemas import GuidanceItem


def _pack_memory(memory: dict[str, Any]) -> dict[str, Any]:
    top = memory.get("top") or []
    packed: list[dict[str, Any]] = []
    for row in top[:5]:
        if not isinstance(row, dict):
            continue
        text = str(row.get("text") or "")
        packed.append(
            {
                "id": row.get("id"),
                "stage": (row.get("metadata") or {}).get("stage"),
                "text": text[:800],
                "created_at": row.get("created_at"),
            }
        )
    return {"summary": memory.get("summary"), "top": packed}


def _pack_discovery(discovered: list[dict[str, Any]]) -> list[dict[str, Any]]:
    packed: list[dict[str, Any]] = []
    for r in discovered[:10]:
        if not isinstance(r, dict):
            continue
        packed.append(
            {
                "source": r.get("source"),
                "title": str(r.get("title") or "")[:200],
                "channel": str(r.get("channel") or "")[:120],
                "url": r.get("url"),
            }
        )
    return packed


def _fallback_guidance(state: dict[str, Any]) -> list[GuidanceItem]:
    stage = state["idea"].stage
    focus = state.get("stage_plan", {}).get("focus", "")

    if stage == "production":
        return [
            GuidanceItem(
                title="Lock the groove early",
                why=f"Your idea suggests {focus}. Commit a simple drum + bass pocket before adding layers.",
                ableton_where="Live: Clip View → (optional) Groove Pool, then Drum Rack for a minimal kit; keep an 8-bar loop focused.",
            ),
            GuidanceItem(
                title="Pick one signature texture",
                why="A single memorable sound reduces decision fatigue and makes the track marketable (clear ‘hook’).",
                ableton_where="Live: Add Wavetable/Operator on a new MIDI track → resample to audio once it feels right.",
            ),
        ]
    if stage == "mixing":
        return [
            GuidanceItem(
                title="Establish headroom + balance",
                why=f"Mixing quality jumps when gain staging is consistent before heavy processing ({focus}).",
                ableton_where="Live: Track faders + Utility for trims; keep master peak around -6 dBFS pre-master.",
            ),
            GuidanceItem(
                title="Make low end mono + intentional",
                why="Translation issues commonly come from low-end phase/width conflicts.",
                ableton_where="Live: Utility on bass group → Width 0% below ~120 Hz; check in mono on master Utility.",
            ),
        ]

    return [
        GuidanceItem(
            title="Define a loudness target",
            why=f"Mastering is decision-making under constraints ({focus}); pick a target before limiting.",
            ableton_where="Live: Add Limiter last on Master; compare to 1–2 reference tracks at matched loudness.",
        ),
        GuidanceItem(
            title="Do translation checks",
            why="A master that only works on one system won’t retain listeners.",
            ableton_where="Live: Reference on headphones + small speakers; quick mono check; trim harshness with gentle EQ if needed.",
        ),
    ]


def _trace_span(langfuse: Any, name: str, input_data: Any):
    if not langfuse:
        return None
    try:
        trace = langfuse.client.trace(name="epoch-engine", input=input_data)
        return trace.span(name=name)
    except Exception:
        return None


def generate_ableton_guidance(deps: Any, state: dict[str, Any]) -> list[GuidanceItem]:
    """Generate guidance with OpenAI when a key is available.

    This is the first worker intended to be “powered up” with LLM output.
    When no API key is configured, it falls back to deterministic suggestions.
    """

    if not deps.openai_api_key:
        return _fallback_guidance(state)

    idea = state["idea"]
    memory = state.get("memory", {})
    discovered = state.get("discovered_refs", [])
    stage_plan = state.get("stage_plan", {})
    audio_analysis = state.get("audio_analysis")

    prompt = {
        "task": "Generate actionable Ableton Live guidance for the user’s current stage.",
        "stage": idea.stage,
        "idea": idea.one_liner,
        "taste_profile": state.get("taste_profile", {}),
        "retrieved_memory": _pack_memory(memory) if isinstance(memory, dict) else {"summary": "", "top": []},
        "discovery_results": _pack_discovery(discovered) if isinstance(discovered, list) else [],
        "audio_analysis": audio_analysis,
        "stage_plan": stage_plan,
        "output_schema": {
            "items": [
                {
                    "title": "short action title",
                    "why": "1-2 sentences, grounded in the idea/context",
                    "ableton_where": "Where to do it in Ableton Live (device/menu/track area)"
                }
            ]
        },
        "constraints": [
            "Return 3 to 7 items.",
            "Be specific and practical. Avoid generic advice.",
            "Mention exact Ableton Live devices/features when possible (EQ Eight, Utility, Drum Rack, Wavetable, Glue Compressor, Limiter, etc.).",
            "Do not include external links.",
            "If audio_analysis.ok is true, use BPM/groove hints in your suggestions.",
            "Output must be valid JSON with top-level key: items."
        ],
    }

    span = _trace_span(deps.langfuse, name="ableton_guidance_worker", input_data=prompt)
    try:
        client = OpenAI(api_key=deps.openai_api_key)

        resp = client.chat.completions.create(
            model=str(getattr(deps, "openai_model", "gpt-4o-mini")),
            messages=[
                {
                    "role": "system",
                    "content": "You are a music production assistant specialized in Ableton Live. Respond ONLY with JSON.",
                },
                {"role": "user", "content": json.dumps(prompt)},
            ],
            response_format={"type": "json_object"},
            temperature=0.4,
        )
        content = resp.choices[0].message.content or "{}"
        data = json.loads(content)
        raw_items = data.get("items") or []
        items: list[GuidanceItem] = []
        for raw in raw_items[:7]:
            if not isinstance(raw, dict):
                continue
            title = str(raw.get("title") or "").strip()
            why = str(raw.get("why") or "").strip()
            where = str(raw.get("ableton_where") or "").strip()
            if not (title and why and where):
                continue
            items.append(GuidanceItem(title=title, why=why, ableton_where=where))

        if not items:
            return _fallback_guidance(state)

        if span:
            try:
                span.end(output={"count": len(items)})
            except Exception:
                pass
        return items
    except Exception:
        return _fallback_guidance(state)

