"""
main.py — FastAPI Application
===============================
Run: uvicorn main:app --reload --port 8080
Docs: http://localhost:8080/docs

FREE APIs used throughout:
  Groq    → LLM (email generation, insights)    https://console.groq.com
  Gemini  → Fallback LLM                         https://aistudio.google.com
  HuggingFace → Embeddings for anti-cheat + RAG  https://huggingface.co/settings/tokens
  Gmail   → Send/read emails (OAuth)             Google Cloud Console
"""

from fastapi import FastAPI, HTTPException, Depends, Query, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from typing import Optional
from collections import defaultdict
from datetime import datetime
import json, math

from db.database import init_db, get_db, Candidate, EmailThread, InteractionLog, Learning
from core.scorer import score_candidate, assign_tier
from app.config import APP_NAME, APP_VERSION

# ── App ──────────────────────────────────────────────────────────

app = FastAPI(
    title="Autonomous Hiring System",
    description=f"""
## 🤖 Autonomous Hiring System

**Stack:** FastAPI · SQLAlchemy · LangChain · FAISS · sentence-transformers · scikit-learn · pandas

**Free APIs used (no credit card):**
| API | Used for | Get key |
|-----|----------|---------|
| **Groq** (LLaMA 3.3 70B) | Email generation, insights | console.groq.com |
| **Google Gemini** (Flash) | Fallback LLM | aistudio.google.com |
| **HuggingFace** | Embeddings for anti-cheat + RAG | huggingface.co/settings/tokens |
| **Gmail OAuth** | Send/read emails | Google Cloud Console |

### Tiers: `fast-track` ≥70 · `standard` 50–69 · `review` 30–49 · `reject` <30
    """,
    version="1.0.0",
)

app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

# ── Startup ──────────────────────────────────────────────────────

@app.on_event("startup")
def startup():
    init_db()
    print(f"\n  🚀 {APP_NAME} v{APP_VERSION}")
    print("  📄 Swagger: http://localhost:8080/docs\n")

# ── Schemas ──────────────────────────────────────────────────────

class CandidateIn(BaseModel):
    name:              str            = Field(..., example="Rahul Verma")
    email:             str            = Field(..., example="rahul@example.com")
    phone:             Optional[str]  = None
    college:           Optional[str]  = Field(None, example="IIT Delhi")
    cgpa:              Optional[float]= Field(None, ge=0, le=10, example=8.4)
    github:            Optional[str]  = Field(None, example="https://github.com/rahul-codes")
    skills:            Optional[str]  = Field(None, example="Python, FastAPI, LangChain, FAISS")
    answer_1:          Optional[str]  = Field(None, example="Built RAG pipeline with LangChain+FAISS. PDF search time: 3hrs → 10 seconds.")
    answer_2:          Optional[str]  = Field(None, example="Fixed PostgreSQL race condition using SELECT FOR UPDATE.")
    cover_letter:      Optional[str]  = None
    response_time_min: Optional[int]  = Field(None, example=45)

class BatchIn(BaseModel):
    candidates: list[CandidateIn]

class AskIn(BaseModel):
    question: str = Field(..., example="Which candidates showed the most original thinking?")

# ── Helpers ──────────────────────────────────────────────────────

def to_dict(c: Candidate) -> dict:
    return {
        "id": c.id, "name": c.name, "email": c.email, "phone": c.phone,
        "college": c.college, "cgpa": c.cgpa, "github": c.github,
        "skills": c.skills, "answer_1": c.answer_1, "answer_2": c.answer_2,
        "applied_at": c.applied_at, "response_time_min": c.response_time_min,
        "final_score": c.final_score or 0, "tier": c.tier or "—",
        "tier_slug": c.tier_slug or "—",
        "score_technical": c.score_technical or 0,
        "score_answer_quality": c.score_answer_quality or 0,
        "score_github": c.score_github or 0,
        "ai_penalty": c.ai_penalty or 0, "red_flag_penalty": c.red_flag_penalty or 0,
        "tech_keywords": json.loads(c.tech_keywords or "[]"),
        "ai_flags": json.loads(c.ai_flags or "[]"),
        "red_flags": json.loads(c.red_flags or "[]"),
        "answer_quality_note": c.answer_quality_note or "",
        "ai_strike_count": c.ai_strike_count or 0,
        "eliminated": c.eliminated or False,
        "elimination_reason": c.elimination_reason,
        "email_status": c.email_status or "pending",
        "current_round": c.current_round or 0,
        "group_label": c.group_label,
        "created_at": c.created_at.isoformat() if c.created_at else None,
    }


def save_candidate(data: dict, db: Session) -> Candidate:
    scores = score_candidate(data, check_github_api=False)
    c = Candidate(
        name=data.get("name",""), email=data.get("email",""),
        phone=data.get("phone"), college=data.get("college"),
        cgpa=data.get("cgpa"), github=data.get("github"),
        skills=data.get("skills"), answer_1=data.get("answer_1"),
        answer_2=data.get("answer_2"), cover_letter=data.get("cover_letter"),
        applied_at=data.get("applied_at"), response_time_min=data.get("response_time_min"),
        group_label=data.get("group_label"),
        score_technical=scores["score_technical"],
        score_answer_quality=scores["score_answer_quality"],
        score_github=scores.get("score_github",0),
        ai_penalty=scores["ai_penalty"], red_flag_penalty=scores["red_flag_penalty"],
        final_score=scores["final_score"], tier=scores["tier"], tier_slug=scores["tier_slug"],
        tech_keywords=json.dumps(scores["tech_keywords"]),
        ai_flags=json.dumps(scores["ai_flags"]),
        red_flags=json.dumps(scores["red_flags"]),
        answer_quality_note=scores["answer_quality_note"],
    )
    db.add(c); db.commit(); db.refresh(c)
    return c


def ranked(items: list[dict]) -> list[dict]:
    for i, c in enumerate(items): c["rank"] = i + 1
    return items

# ── Routes: System ────────────────────────────────────────────────

@app.get("/", tags=["System"])
def root(db: Session = Depends(get_db)):
    return {"system": APP_NAME, "version": APP_VERSION, "status": "running",
            "candidates": db.query(Candidate).count(), "docs": "/docs",
            "free_apis": {"llm": "Groq (LLaMA 3.3 70B)", "fallback": "Gemini 2.0 Flash",
                          "embeddings": "HuggingFace sentence-transformers", "email": "Gmail OAuth"}}


@app.post("/load-data", tags=["System"], summary="Load data/candidates.json into DB")
def load_data(db: Session = Depends(get_db)):
    import os
    if not os.path.exists("data/candidates.json"):
        raise HTTPException(400, detail="Run: python generate_data.py first")
    with open("data/candidates.json") as f: candidates = json.load(f)
    existing = {c.email for c in db.query(Candidate.email).all()}
    added = 0
    for c in candidates:
        if c["email"] not in existing:
            save_candidate(c, db); added += 1
    return {"message": f"Loaded {added} candidates ({len(candidates)-added} already existed)"}

# ── Routes: Analytics ────────────────────────────────────────────

@app.get("/stats", tags=["Analytics"], summary="Aggregate statistics")
def stats(db: Session = Depends(get_db)):
    all_c = db.query(Candidate).all()
    if not all_c: return {"message": "No candidates. POST /load-data first."}
    scores = [c.final_score or 0 for c in all_c]
    tiers  = defaultdict(int)
    for c in all_c: tiers[c.tier_slug or "unknown"] += 1
    return {
        "total": len(all_c), "average_score": round(sum(scores)/len(scores),2),
        "top_score": max(scores), "bottom_score": min(scores),
        "tier_distribution": dict(tiers),
        "ai_flagged": sum(1 for c in all_c if (c.ai_penalty or 0) > 0),
        "eliminated": sum(1 for c in all_c if c.eliminated),
        "no_github":  sum(1 for c in all_c if not (c.github or "").strip()),
        "generated_at": datetime.utcnow().isoformat(),
    }


@app.get("/leaderboard", tags=["Analytics"], summary="Top N candidates")
def leaderboard(n: int = Query(10, ge=1, le=100), db: Session = Depends(get_db)):
    top = db.query(Candidate).order_by(Candidate.final_score.desc()).limit(n).all()
    return {"count": len(top), "leaderboard": ranked([to_dict(c) for c in top])}

# ── Routes: Candidates ────────────────────────────────────────────

@app.get("/candidates", tags=["Candidates"], summary="List all — filter, sort, paginate")
def list_candidates(
    tier:      Optional[str]   = Query(None, description="fast-track|standard|review|reject"),
    min_score: Optional[float] = Query(None, ge=0, le=100),
    q:         Optional[str]   = Query(None, description="Search name/email"),
    sort:      str             = Query("final_score"),
    order:     str             = Query("desc"),
    page:      int             = Query(1, ge=1),
    per_page:  int             = Query(20, ge=1, le=100),
    db:        Session         = Depends(get_db),
):
    query = db.query(Candidate)
    if tier:      query = query.filter(Candidate.tier_slug == tier.lower())
    if min_score: query = query.filter(Candidate.final_score >= min_score)
    if q:         query = query.filter(Candidate.name.ilike(f"%{q}%") | Candidate.email.ilike(f"%{q}%"))
    col = getattr(Candidate, sort, Candidate.final_score)
    query = query.order_by(col.desc() if order=="desc" else col.asc())
    total = query.count()
    data  = query.offset((page-1)*per_page).limit(per_page).all()
    return {"total": total, "page": page, "per_page": per_page,
            "total_pages": math.ceil(total/per_page), "candidates": ranked([to_dict(c) for c in data])}


@app.get("/candidates/{cid}", tags=["Candidates"])
def get_candidate(cid: int, db: Session = Depends(get_db)):
    c = db.query(Candidate).filter(Candidate.id==cid).first()
    if not c: raise HTTPException(404, detail=f"Candidate {cid} not found")
    return to_dict(c)


@app.post("/candidates", tags=["Candidates"], status_code=201, summary="Score + add one candidate")
def add_candidate(payload: CandidateIn, db: Session = Depends(get_db)):
    if db.query(Candidate).filter(Candidate.email==payload.email).first():
        raise HTTPException(400, detail="Email already exists")
    c = save_candidate(payload.model_dump(), db)
    return {"message": "Scored and added", "candidate": to_dict(c)}


@app.post("/candidates/batch", tags=["Candidates"], status_code=201, summary="Score + add multiple")
def add_batch(payload: BatchIn, db: Session = Depends(get_db)):
    existing = {c.email for c in db.query(Candidate.email).all()}
    added, skipped = [], []
    for item in payload.candidates:
        if item.email in existing: skipped.append(item.email)
        else:
            c = save_candidate(item.model_dump(), db)
            added.append(to_dict(c)); existing.add(item.email)
    return {"added": len(added), "skipped": skipped, "candidates": added}


@app.delete("/candidates/{cid}", tags=["Candidates"])
def delete_candidate(cid: int, db: Session = Depends(get_db)):
    c = db.query(Candidate).filter(Candidate.id==cid).first()
    if not c: raise HTTPException(404, detail=f"Candidate {cid} not found")
    db.delete(c); db.commit()
    return {"message": f"Candidate {cid} deleted"}

# ── Routes: Anti-Cheat ────────────────────────────────────────────

@app.get("/flags/ai", tags=["Anti-Cheat"], summary="Candidates flagged for AI-generated answers")
def flagged_ai(min_penalty: int = Query(5, ge=0), db: Session = Depends(get_db)):
    flagged = db.query(Candidate).filter(Candidate.ai_penalty >= min_penalty).all()
    return {"count": len(flagged), "candidates": [{
        "id": c.id, "name": c.name, "email": c.email,
        "final_score": c.final_score, "ai_penalty": c.ai_penalty,
        "ai_flags": json.loads(c.ai_flags or "[]"),
    } for c in flagged]}


@app.get("/flags/copyring", tags=["Anti-Cheat"], summary="Copy-ring clusters (Jaccard word overlap)")
def copy_ring(threshold: float = Query(0.60, ge=0.1, le=1.0), db: Session = Depends(get_db)):
    from itertools import combinations
    all_c = db.query(Candidate).all()
    def jaccard(a,b):
        sa=set((a or "").lower().split()); sb=set((b or "").lower().split())
        return len(sa&sb)/len(sa|sb) if sa and sb else 0.0
    suspects = defaultdict(set)
    for i, j in combinations(range(len(all_c)),2):
        if jaccard(all_c[i].answer_1, all_c[j].answer_1) >= threshold:
            suspects[all_c[i].id].add(all_c[j].id); suspects[all_c[j].id].add(all_c[i].id)
    visited, clusters = set(), []
    for cid, peers in suspects.items():
        if cid in visited: continue
        cluster = {cid}|peers; visited |= cluster
        members = [c for c in all_c if c.id in cluster]
        if len(members) >= 2:
            clusters.append({"cluster_size": len(members),
                "members": [{"id":m.id,"name":m.name,"email":m.email,"score":m.final_score} for m in members]})
    return {"clusters_found": len(clusters), "threshold": threshold, "clusters": clusters}


@app.post("/anticheat/run", tags=["Anti-Cheat"],
          summary="Full embedding anti-cheat via HuggingFace free API + Groq")
def run_anticheat(bt: BackgroundTasks, db: Session = Depends(get_db)):
    def _run():
        from core.anticheat import run_anticheat_batch
        all_c = db.query(Candidate).all()
        data  = [to_dict(c) for c in all_c]
        results = run_anticheat_batch(data, use_embedding=True)
        for r in results:
            c = db.query(Candidate).filter(Candidate.id==r["id"]).first()
            if c:
                c.ai_strike_count  = r.get("strike_count",0)
                c.eliminated       = r.get("eliminated",False)
                c.elimination_reason = r.get("elimination_reason")
                c.copy_ring_flag   = r.get("copy_ring_flag",False)
        db.commit(); print("  ✅ Anti-cheat complete")
    bt.add_task(_run)
    return {"message": "Anti-cheat running in background (HF embeddings + Groq baseline)"}

# ── Routes: Emails ────────────────────────────────────────────────

@app.get("/emails/{cid}", tags=["Emails"], summary="Email thread for a candidate")
def get_emails(cid: int, db: Session = Depends(get_db)):
    threads = db.query(EmailThread).filter(EmailThread.candidate_id==cid).order_by(EmailThread.sent_at).all()
    return {"candidate_id": cid, "count": len(threads), "threads": [{
        "direction": t.direction, "round": t.round_number,
        "subject": t.subject, "body": t.body,
        "sent_at": t.sent_at.isoformat() if t.sent_at else None,
    } for t in threads]}


@app.post("/emails/send-round1", tags=["Emails"],
          summary="Send Round 1 emails via Gmail + Groq — needs Gmail credentials.json")
def send_round1(bt: BackgroundTasks, db: Session = Depends(get_db)):
    def _run():
        from services.email_engine import EmailOrchestrator
        eligible = db.query(Candidate).all()
        orch = EmailOrchestrator(db); orch.connect()
        orch.send_round1_batch([to_dict(c) for c in eligible])
    bt.add_task(_run)
    return {"message": "Round 1 emails sending in background (Groq generates content, Gmail sends)"}

# ── Routes: Self-Learning ─────────────────────────────────────────

@app.post("/learn/ask", tags=["Self-Learning"],
          summary="RAG question over all learnings — LangChain + FAISS + Groq")
def ask_learning(payload: AskIn):
    """Uses LangChain RetrievalQA + FAISS + HuggingFace embeddings + Groq LLM (all free)."""
    from core.self_learning import SelfLearningEngine
    return {"question": payload.question, "answer": SelfLearningEngine().ask(payload.question)}


@app.post("/learn/trigger", tags=["Self-Learning"], summary="Force a learning analysis cycle")
def trigger_learning(db: Session = Depends(get_db)):
    from core.self_learning import collect_stats, generate_insights
    stats    = collect_stats(db)
    insights = generate_insights(stats)
    db.add(Learning(trigger_count=db.query(Candidate).count(), insight=insights, raw_stats=json.dumps(stats)))
    db.commit()
    return {"insights": insights, "stats": stats}


@app.get("/learn/history", tags=["Self-Learning"], summary="All past learning insights")
def learning_history(db: Session = Depends(get_db)):
    ls = db.query(Learning).order_by(Learning.created_at.desc()).all()
    return {"count": len(ls), "learnings": [{
        "id": l.id, "trigger_count": l.trigger_count,
        "insight": l.insight, "created_at": l.created_at.isoformat() if l.created_at else None,
    } for l in ls]}

# ── Routes: Export ────────────────────────────────────────────────

@app.get("/export/json", tags=["Export"])
def export_json(db: Session = Depends(get_db)):
    all_c = db.query(Candidate).order_by(Candidate.final_score.desc()).all()
    return ranked([to_dict(c) for c in all_c])


@app.get("/logs", tags=["Export"], summary="Interaction log")
def get_logs(limit: int = Query(50, ge=1, le=500), db: Session = Depends(get_db)):
    logs = db.query(InteractionLog).order_by(InteractionLog.created_at.desc()).limit(limit).all()
    return {"count": len(logs), "logs": [{
        "id": l.id, "candidate_id": l.candidate_id,
        "event_type": l.event_type, "event_data": l.event_data,
        "created_at": l.created_at.isoformat() if l.created_at else None,
    } for l in logs]}
