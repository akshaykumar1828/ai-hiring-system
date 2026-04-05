"""
core/anticheat.py — Component 4: Anti-Cheat Detection
=======================================================
FREE APIs used:
  - HuggingFace Inference API (free) → sentence-transformers embeddings
    No local model download needed — runs on HF servers
  - Groq (free) → generates LLM baseline for comparison
  - Fallback: local sentence-transformers if HF API fails

Methods:
  1. Embedding similarity — candidate answer vs Groq-generated baseline
  2. Cross-candidate copy ring — all vs all cosine similarity
  3. Timing analysis — suspicious response speed
  Strike system: 3 strikes → auto-eliminated
"""

import json, re, requests, numpy as np
from itertools import combinations
from typing import Optional
from sklearn.metrics.pairwise import cosine_similarity

import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from app.config import HUGGINGFACE_API_KEY
from services.llm_client import chat_with_fallback

HF_API_URL = "https://api-inference.huggingface.co/pipeline/feature-extraction/sentence-transformers/all-MiniLM-L6-v2"
HF_HEADERS = {"Authorization": f"Bearer {HUGGINGFACE_API_KEY}"}

# ── Embeddings via HuggingFace FREE API ─────────────────────────

def get_embeddings_hf(texts: list[str]) -> Optional[np.ndarray]:
    """
    Get sentence embeddings using HuggingFace Inference API (FREE).
    Same model as sentence-transformers/all-MiniLM-L6-v2 but runs on HF servers.
    No GPU needed, no local download.
    """
    try:
        response = requests.post(
            HF_API_URL,
            headers=HF_HEADERS,
            json={"inputs": texts, "options": {"wait_for_model": True}},
            timeout=30,
        )
        if response.status_code == 200:
            return np.array(response.json())
        else:
            print(f"  HF API error {response.status_code}. Falling back to local model.")
            return None
    except Exception as e:
        print(f"  HF API failed: {e}. Falling back to local model.")
        return None


def get_embeddings_local(texts: list[str]) -> np.ndarray:
    """Fallback: local sentence-transformers if HF API is unavailable."""
    from sentence_transformers import SentenceTransformer
    model = SentenceTransformer("all-MiniLM-L6-v2")
    return model.encode(texts)


def get_embeddings(texts: list[str]) -> np.ndarray:
    """Try HF API first (free, no local download), fall back to local."""
    if HUGGINGFACE_API_KEY and not HUGGINGFACE_API_KEY.startswith("hf_REPLACE"):
        result = get_embeddings_hf(texts)
        if result is not None:
            return result
    return get_embeddings_local(texts)


# ── Method 1: AI Detection via Embedding Similarity ─────────────

def detect_ai_by_embedding(candidate_answer: str, question: str, threshold: float = 0.80) -> dict:
    """
    Compare candidate answer vs a Groq-generated baseline using cosine similarity.
    High similarity = likely AI-generated.
    Uses: Groq free API + HuggingFace free embeddings API
    """
    # Generate LLM baseline using Groq (free)
    baseline = chat_with_fallback(
        prompt=f"Answer this job application question in 3-4 sentences: {question}",
        system="You are a job applicant. Answer naturally and concisely.",
        max_tokens=200,
    )

    # Get embeddings from HF free API
    embeddings = get_embeddings([candidate_answer, baseline])
    sim = float(cosine_similarity([embeddings[0]], [embeddings[1]])[0][0])
    is_ai = sim >= threshold

    return {
        "is_ai":       is_ai,
        "similarity":  round(sim, 4),
        "threshold":   threshold,
        "explanation": f"{sim:.1%} similarity to AI baseline — {'likely AI-generated' if is_ai else 'appears human-written'}",
        "baseline":    baseline[:100] + "...",
    }


# ── Method 2: Cross-Candidate Copy Ring ─────────────────────────

def detect_copy_ring(candidates: list[dict], text_field: str = "answer_1", threshold: float = 0.75) -> list[dict]:
    """
    Detect candidates copying from each other using semantic similarity.
    Uses HuggingFace free API for batch embeddings.
    """
    texts = [str(c.get(text_field,"")) for c in candidates]
    cids  = [c["id"] for c in candidates]

    print(f"  Computing embeddings for {len(texts)} candidates via HF API...")
    embeddings = get_embeddings(texts)
    sim_matrix = cosine_similarity(embeddings)

    suspects = {}
    for i, j in combinations(range(len(candidates)), 2):
        if float(sim_matrix[i][j]) >= threshold:
            suspects.setdefault(cids[i], set()).add(cids[j])
            suspects.setdefault(cids[j], set()).add(cids[i])

    visited, clusters = set(), []
    for cid, peers in suspects.items():
        if cid in visited: continue
        cluster = {cid} | peers; visited |= cluster
        members = [c for c in candidates if c["id"] in cluster]
        if len(members) >= 2:
            clusters.append({
                "cluster_size": len(members),
                "threshold": threshold,
                "method": "HuggingFace sentence-transformers cosine similarity",
                "members": [{"id":m["id"],"name":m["name"],"email":m["email"],"score":m.get("final_score",0)} for m in members],
            })
    return clusters


# ── Method 3: Timing Analysis ────────────────────────────────────

def check_timing(response_time_min: int, answer_text: str) -> dict:
    if not response_time_min: return {"flag": False, "reason": "no timing data"}
    wc     = len(str(answer_text).split())
    fast   = response_time_min < 3
    long   = wc > 50
    if fast and long:
        return {"flag": True, "reason": f"Replied in {response_time_min}min with {wc}-word answer (suspicious)", "severity": "high"}
    if fast:
        return {"flag": True, "reason": f"Replied in only {response_time_min} minutes", "severity": "medium"}
    return {"flag": False, "reason": f"Normal timing ({response_time_min} min)"}


# ── Strike System ─────────────────────────────────────────────────

def compute_strikes(candidate: dict, emb_result: Optional[dict] = None) -> dict:
    strikes = []
    if (candidate.get("ai_penalty") or 0) >= 20:
        strikes.append({"source":"ai_phrase","reason":f"AI phrase penalty {candidate.get('ai_penalty')}pts"})
    if emb_result and emb_result.get("is_ai"):
        strikes.append({"source":"embedding","reason":emb_result["explanation"]})
    if candidate.get("copy_ring_flag"):
        strikes.append({"source":"copy_ring","reason":"Answer matches other candidates"})
    timing = check_timing(candidate.get("response_time_min",0), candidate.get("answer_1",""))
    if timing["flag"]:
        strikes.append({"source":"timing","reason":timing["reason"]})
    count = len(strikes)
    return {
        "strike_count":       count,
        "strikes":            strikes,
        "eliminated":         count >= 3,
        "elimination_reason": "; ".join(s["reason"] for s in strikes) if count >= 3 else None,
    }


def run_anticheat_batch(candidates: list[dict], use_embedding: bool = True, threshold: float = 0.75) -> list[dict]:
    print(f"\n  Running anti-cheat on {len(candidates)} candidates...")
    clusters      = detect_copy_ring(candidates, threshold=threshold)
    copy_ring_ids = {m["id"] for cl in clusters for m in cl["members"]}
    print(f"  Copy ring: {len(copy_ring_ids)} suspects in {len(clusters)} clusters")

    Q1 = "Tell us about a project you built and what problem it solved."
    for c in candidates:
        c["copy_ring_flag"] = c["id"] in copy_ring_ids
        emb = None
        if use_embedding and c.get("answer_1","").strip():
            try: emb = detect_ai_by_embedding(c["answer_1"], Q1)
            except Exception as e: print(f"    Embedding check failed for {c.get('name','?')}: {e}")
        strike_data = compute_strikes(c, emb)
        c.update(strike_data)
        if emb: c["embedding_similarity"] = emb.get("similarity")
        if strike_data["eliminated"]: print(f"  ❌ ELIMINATED: {c.get('name','?')} — {strike_data['strike_count']} strikes")
        elif strike_data["strike_count"]: print(f"  ⚠️  {c.get('name','?')} — {strike_data['strike_count']} strike(s)")
    eliminated = sum(1 for c in candidates if c.get("eliminated"))
    print(f"\n  Anti-cheat done: {eliminated}/{len(candidates)} eliminated")
    return candidates
