from __future__ import annotations

from dataclasses import dataclass
from typing import Any, TypedDict

from .schemas import GuidanceEvent, GuidanceItem, SongIdeaIn
from .openai_guidance import generate_ableton_guidance
from .taste_profile import build_taste_profile as build_taste_profile_from_idea
from .discovery import google_cse_search, youtube_search
from .db import SqliteStore
import hashlib

from .embeddings import cosine_similarity, embed_text, embed_texts
from .audio_analysis import analyze_audio_rhythm

from langgraph.graph import END, StateGraph


class GraphState(TypedDict, total=False):
    idea: SongIdeaIn
    taste_profile: dict[str, Any]
    memory: dict[str, Any]
    audio_analysis: dict[str, Any]
    discovered_refs: list[dict[str, Any]]
    ranked_refs: list[dict[str, Any]]
    stage_plan: dict[str, Any]
    guidance: list[GuidanceItem]
    guidance_immediate: list[GuidanceItem]
    guidance_refined: list[GuidanceItem]


@dataclass
class GraphDeps:
    openai_api_key: str | None
    openai_model: str
    langfuse: Any | None
    youtube_api_key: str | None
    google_cse_api_key: str | None
    google_cse_cx: str | None
    store: SqliteStore
    allowed_audio_root: str


def _trace_span(langfuse: Any, name: str, input_data: Any):
    if not langfuse:
        return None
    try:
        trace = langfuse.client.trace(name="epoch-engine", input=input_data)
        return trace.span(name=name)
    except Exception:
        return None


def taste_profile_builder(state: GraphState, deps: GraphDeps) -> GraphState:
    idea = state["idea"]
    profile = build_taste_profile_from_idea(deps, idea.one_liner, idea.stage)

    # Merge any explicitly provided hints from the UI.
    if idea.vibe_words:
        profile.setdefault("mood_palette", [])
        profile["mood_palette"] = list({*profile.get("mood_palette", []), *idea.vibe_words})
    if idea.constraints:
        profile.setdefault("avoid", [])
        profile["avoid"] = list({*profile.get("avoid", []), *idea.constraints})
    if idea.reference_queries:
        profile.setdefault("search_queries", [])
        profile["search_queries"] = list({*profile.get("search_queries", []), *idea.reference_queries})

    return {**state, "taste_profile": profile}


def user_rag_worker(state: GraphState) -> GraphState:
    # Deprecated: use user_rag_worker_with_deps
    return state


def user_rag_worker_with_deps(state: GraphState, deps: GraphDeps) -> GraphState:
    idea = state["idea"]
    taste = state.get("taste_profile") or {}
    query = "\n".join(
        [
            f"Idea: {idea.one_liner}",
            f"Stage: {idea.stage}",
            f"Taste: {taste}",
        ]
    )

    span = _trace_span(
        deps.langfuse,
        name="user_rag_worker",
        input_data={"query": query},
    )

    candidates = deps.store.list_recent(kind="memory", limit=200)
    if not candidates:
        return {**state, "memory": {"top": [], "summary": "No prior history yet."}}

    embedded = embed_text(deps, query)
    if not embedded:
        # No embeddings: fall back to recency.
        top = candidates[:5]
        if span:
            try:
                span.end(output={"mode": "recency", "count": len(top)})
            except Exception:
                pass
        return {**state, "memory": {"top": top, "summary": "Retrieved recent history (no embeddings available)."}}

    q_vec, q_norm = embedded
    scored: list[tuple[float, dict[str, Any]]] = []
    for doc in candidates:
        vec = doc.get("embedding")
        norm = doc.get("embedding_norm")
        if not vec or not norm:
            scored.append((-1.0, doc))
            continue
        scored.append((cosine_similarity(q_vec, q_norm, vec, float(norm)), doc))

    scored.sort(key=lambda t: t[0], reverse=True)
    top_docs = [d for _, d in scored[:5]]
    if span:
        try:
            span.end(output={"mode": "cosine", "count": len(top_docs)})
        except Exception:
            pass
    return {
        **state,
        "memory": {
            "top": top_docs,
            "summary": "Retrieved relevant history from local memory.",
        },
    }


def reference_ranker_worker(state: GraphState) -> GraphState:
    # Deprecated: use reference_ranker_worker_with_deps
    return state


def reference_ranker_worker_with_deps(state: GraphState, deps: GraphDeps) -> GraphState:
    refs = state.get("discovered_refs") or []
    if not refs:
        return {**state, "ranked_refs": []}

    idea = state["idea"]
    taste = state.get("taste_profile") or {}
    query = "\n".join(
        [
            f"Idea: {idea.one_liner}",
            f"Stage: {idea.stage}",
            f"Taste: {taste}",
        ]
    )

    span = _trace_span(
        deps.langfuse,
        name="reference_ranker_worker",
        input_data={"query": query, "candidates": len(refs)},
    )

    embedded = embed_text(deps, query)
    if not embedded:
        # Heuristic: prioritize youtube results and keep first N.
        sorted_refs = sorted(refs, key=lambda r: 0 if r.get("source") == "youtube" else 1)
        if span:
            try:
                span.end(output={"mode": "heuristic", "count": len(sorted_refs[:10])})
            except Exception:
                pass
        ranked = sorted_refs[:10]
        return {**state, "ranked_refs": ranked, "discovered_refs": ranked}

    q_vec, q_norm = embedded

    ref_texts: list[str] = []
    ref_rows: list[dict[str, Any]] = []
    for r in refs[:25]:
        text = "\n".join(
            [
                str(r.get("title") or ""),
                str(r.get("snippet") or ""),
                str(r.get("channel") or ""),
            ]
        ).strip()
        if not text:
            continue
        ref_rows.append(r)
        ref_texts.append(text)

    embedded_refs = embed_texts(deps, ref_texts)
    if embedded_refs is None:
        sorted_refs = sorted(refs, key=lambda r: 0 if r.get("source") == "youtube" else 1)
        if span:
            try:
                span.end(output={"mode": "heuristic", "count": len(sorted_refs[:10])})
            except Exception:
                pass
        ranked = sorted_refs[:10]
        return {**state, "ranked_refs": ranked, "discovered_refs": ranked}

    scored: list[tuple[float, dict[str, Any]]] = []
    for r, (r_vec, r_norm) in zip(ref_rows, embedded_refs):
        scored.append((cosine_similarity(q_vec, q_norm, r_vec, r_norm), r))

    scored.sort(key=lambda t: t[0], reverse=True)
    ranked = [r for _, r in scored[:10]]
    if span:
        try:
            span.end(output={"mode": "cosine", "count": len(ranked)})
        except Exception:
            pass
    return {**state, "ranked_refs": ranked, "discovered_refs": ranked}


def audio_analysis_worker_with_deps(state: GraphState, deps: GraphDeps) -> GraphState:
    idea = state["idea"]
    if not idea.audio_path:
        return {**state, "audio_analysis": {"ok": False, "error": "No audio_path provided."}}

    span = _trace_span(
        deps.langfuse,
        name="audio_analysis_worker",
        input_data={"audio_path": idea.audio_path},
    )
    result = analyze_audio_rhythm(deps, idea.audio_path, allowed_root=deps.allowed_audio_root)
    if span:
        try:
            span.end(output={"ok": result.get("ok")})
        except Exception:
            pass
    return {**state, "audio_analysis": result}


def persist_run_worker_with_deps(state: GraphState, deps: GraphDeps) -> GraphState:
    """Persist this run into the local SQLite store so future RAG has memory."""

    idea = state["idea"]
    top_guidance = state.get("guidance") or []
    text = "\n".join(
        [
            f"Stage: {idea.stage}",
            f"Idea: {idea.one_liner}",
            "Guidance:",
            *[f"- {g.title}: {g.why}" for g in top_guidance[:5]],
        ]
    )

    emb = embed_text(deps, text)
    vec = emb[0] if emb else None
    norm = emb[1] if emb else None

    stable_id = hashlib.sha256(text.encode("utf-8")).hexdigest()[:24]
    span = _trace_span(
        deps.langfuse,
        name="persist_run_worker",
        input_data={"stage": idea.stage},
    )

    deps.store.upsert_document(
        doc_id=f"run:{idea.stage}:{stable_id}",
        kind="memory",
        text=text,
        metadata={"stage": idea.stage},
        embedding=vec,
        embedding_norm=norm,
    )
    if span:
        try:
            span.end(output={"stored": True})
        except Exception:
            pass
    return state


def internet_discovery_worker(state: GraphState) -> GraphState:
    # Deprecated: use internet_discovery_worker_with_deps
    return state


def internet_discovery_worker_with_deps(state: GraphState, deps: GraphDeps) -> GraphState:
    taste = state.get("taste_profile") or {}
    idea = state["idea"]
    queries = (taste.get("search_queries") or []) or idea.reference_queries or [idea.one_liner]

    span = _trace_span(
        deps.langfuse,
        name="internet_discovery_worker",
        input_data={"queries": queries},
    )

    discovered: list[dict[str, Any]] = []

    # Key-gated, official APIs only (no HTML scraping).
    try:
        if deps.youtube_api_key:
            for q in queries[:2]:
                discovered.extend(youtube_search(deps.youtube_api_key, str(q), max_results=5))
    except Exception:
        pass

    try:
        if deps.google_cse_api_key and deps.google_cse_cx:
            for q in queries[:2]:
                discovered.extend(google_cse_search(deps.google_cse_api_key, deps.google_cse_cx, str(q), num=5))
    except Exception:
        pass

    if not discovered:
        discovered = [{"source": "stub", "title": f"Reference candidate for: {q}", "url": ""} for q in queries[:5]]

    if span:
        try:
            span.end(output={"count": len(discovered)})
        except Exception:
            pass

    return {**state, "discovered_refs": discovered}


def stage_planner_worker(state: GraphState) -> GraphState:
    stage = state["idea"].stage
    return {
        **state,
        "stage_plan": {
            "stage": stage,
            "focus": {
                "production": "arrangement, groove, sound design",
                "mixing": "balance, translation, depth, width",
                "mastering": "loudness, dynamics, consistency",
            }[stage],
        },
    }


def ableton_guidance_worker(state: GraphState, deps: GraphDeps) -> GraphState:
    # Legacy fallback (no-key mode) lives in openai_guidance.
    return {**state, "guidance": generate_ableton_guidance(deps, state)}


def guidance_immediate_worker(state: GraphState, deps: GraphDeps) -> GraphState:
    out = ableton_guidance_worker(state, deps)
    return {**out, "guidance_immediate": out.get("guidance") or []}


def guidance_refined_worker(state: GraphState, deps: GraphDeps) -> GraphState:
    out = ableton_guidance_worker(state, deps)
    return {**out, "guidance_refined": out.get("guidance") or []}


def build_guidance_graph(deps: GraphDeps):
    graph: StateGraph = StateGraph(GraphState)

    graph.add_node("taste_profile_builder", lambda s: taste_profile_builder(s, deps))
    graph.add_node("user_rag_worker", lambda s: user_rag_worker_with_deps(s, deps))
    graph.add_node("audio_analysis_worker", lambda s: audio_analysis_worker_with_deps(s, deps))
    graph.add_node("stage_planner_worker", stage_planner_worker)
    graph.add_node("guidance_immediate_worker", lambda s: guidance_immediate_worker(s, deps))
    graph.add_node("internet_discovery_worker", lambda s: internet_discovery_worker_with_deps(s, deps))
    graph.add_node("reference_ranker_worker", lambda s: reference_ranker_worker_with_deps(s, deps))
    graph.add_node("guidance_refined_worker", lambda s: guidance_refined_worker(s, deps))
    graph.add_node("persist_run_worker", lambda s: persist_run_worker_with_deps(s, deps))

    graph.set_entry_point("taste_profile_builder")
    graph.add_edge("taste_profile_builder", "user_rag_worker")

    def audio_branch(state: GraphState) -> str:
        idea = state.get("idea")
        if idea and getattr(idea, "audio_path", None):
            return "audio_analysis_worker"
        return "stage_planner_worker"

    graph.add_conditional_edges(
        "user_rag_worker",
        audio_branch,
        {
            "audio_analysis_worker": "audio_analysis_worker",
            "stage_planner_worker": "stage_planner_worker",
        },
    )

    graph.add_edge("audio_analysis_worker", "stage_planner_worker")
    graph.add_edge("stage_planner_worker", "guidance_immediate_worker")
    graph.add_edge("guidance_immediate_worker", "internet_discovery_worker")
    graph.add_edge("internet_discovery_worker", "reference_ranker_worker")
    graph.add_edge("reference_ranker_worker", "guidance_refined_worker")
    graph.add_edge("guidance_refined_worker", "persist_run_worker")
    graph.add_edge("persist_run_worker", END)

    return graph.compile()


def iter_guidance_events(deps: GraphDeps, idea: SongIdeaIn):
    """Runs the orchestrator and yields SSE-ready events.

    This is intentionally a small scaffold: it establishes the LangGraph-style
    separation of concerns and *streaming output*, without yet requiring
    networked discovery or audio analysis.
    """

    yield GuidanceEvent(type="status", message="Starting guidance run")

    compiled = build_guidance_graph(deps)
    initial: GraphState = {"idea": idea}

    yielded_refine_status = False
    for update in compiled.stream(initial, stream_mode="updates"):
        # update is like: {node_name: {state_delta}}
        if not isinstance(update, dict):
            continue

        if "guidance_immediate_worker" in update:
            delta = update["guidance_immediate_worker"]
            items = delta.get("guidance_immediate") or []
            yield GuidanceEvent(type="guidance", pass_name="immediate", items=items)

        if "internet_discovery_worker" in update and not yielded_refine_status:
            yielded_refine_status = True
            yield GuidanceEvent(type="status", message="Refining with discovery results")

        if "guidance_refined_worker" in update:
            delta = update["guidance_refined_worker"]
            items = delta.get("guidance_refined") or []
            yield GuidanceEvent(type="guidance", pass_name="refined", items=items)

