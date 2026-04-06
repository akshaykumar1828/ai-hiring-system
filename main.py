"""
main.py — FastAPI Application
==============================
Run:  uvicorn main:app --reload --port 8080
UI:   http://localhost:8080   (login page → dashboard)

SECURITY MODEL:
  All /api/* routes require Authorization: Bearer <token>
  Token obtained from POST /auth/login
  Only users listed in RECRUITER_ACCOUNTS in .env can log in

RESET BEHAVIOR:
  POST /api/reset  → wipes entire database
  POST /api/load-data → loads fresh 2000 candidates

WHERE AI IS USED:
  1. Scoring (core/scorer.py)      — AI phrase detection (40+ patterns)
  2. Emails (emails/email_engine)  — Groq generates personalized emails
  3. Insights (/api/learn/trigger) — Groq analyzes hiring patterns
"""

from fastapi import FastAPI, HTTPException, Depends, Query, BackgroundTasks, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse
from fastapi.security import OAuth2PasswordRequestForm
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from typing import Optional
from collections import defaultdict
from datetime import datetime
import json, math

from route.database import init_db, wipe_db, get_db, Candidate, EmailLog, InteractionLog, Learning
from core.scorer import score_candidate
from auth.security import authenticate_user, create_token, get_current_user
from route.config import PORT

APP_VERSION = "1.0.0"

app = FastAPI(
    title="HireBot — Autonomous Hiring System",
    description="""
## 🤖 HireBot — Autonomous Hiring System

**Security:** JWT Authentication required for all API routes.
Login at `POST /auth/login` to get your token.

**AI Integration:**
- Scoring: AI phrase detection (40+ ChatGPT patterns)
- Emails: Groq LLaMA 3.3 70B generates personalized content
- Insights: AI analyzes hiring patterns after each batch

**Free APIs:** Groq (LLaMA 3.3 70B) + Gemini 2.0 Flash
    """,
    version="1.0.0",
)

app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])
app.mount("/static", StaticFiles(directory="static"), name="static")


@app.on_event("startup")
def startup():
    init_db()
    print("\n  🚀 HireBot running")
    print("  UI:   http://localhost:8080")
    print("  Docs: http://localhost:8080/docs\n")


# ── Serve UI ─────────────────────────────────────────────────────

import os

@app.get("/", response_class=HTMLResponse)
async def serve_ui():
    try:
        base_dir = os.path.dirname(os.path.abspath(__file__))
        file_path = os.path.join(base_dir, "static", "index.html")

        print("Loading UI from:", file_path)  # debug

        with open(file_path, encoding="utf-8") as f:
            content = f.read()

        return HTMLResponse(content=content)

    except Exception as e:
        print("ERROR:", str(e))  # 🔥 VERY IMPORTANT
        return HTMLResponse(content=f"<h1>ERROR: {str(e)}</h1>")


# ── AUTH ROUTES (public — no token needed) ────────────────────────

class LoginResponse(BaseModel):
    access_token: str
    token_type: str
    username: str
    message: str


@app.post("/auth/login", response_model=LoginResponse, tags=["Auth"],
          summary="Login — returns JWT token")
def login(form: OAuth2PasswordRequestForm = Depends()):
    """
    Login with username + password from RECRUITER_ACCOUNTS in .env
    Returns a JWT token. Include in all requests as:
      Authorization: Bearer <token>
    """
    username = authenticate_user(form.username, form.password)
    if not username:
        raise HTTPException(status_code=401, detail="Invalid username or password")
    token = create_token(username)
    return {
        "access_token": token,
        "token_type":   "bearer",
        "username":     username,
        "message":      f"Welcome, {username}!",
    }


@app.get("/auth/me", tags=["Auth"], summary="Get current logged-in user")
def me(current_user: str = Depends(get_current_user)):
    return {"username": current_user, "status": "authenticated"}


# ── Schemas ──────────────────────────────────────────────────────

class CandidateIn(BaseModel):
    name:              str            = Field(..., example="Rahul Verma")
    email:             str            = Field(..., example="rahul@example.com")
    phone:             Optional[str]  = None
    college:           Optional[str]  = None
    cgpa:              Optional[float]= Field(None, ge=0, le=10)
    github:            Optional[str]  = None
    skills:            Optional[str]  = None
    answer_1:          Optional[str]  = None
    answer_2:          Optional[str]  = None
    cover_letter:      Optional[str]  = None
    response_time_min: Optional[int]  = None

class AskIn(BaseModel):
    question: str = Field(..., example="Which candidates showed the most original thinking?")


# ── Helpers ──────────────────────────────────────────────────────

def to_dict(c: Candidate) -> dict:
    return {
        "id": c.id, "name": c.name, "email": c.email, "phone": c.phone,
        "college": c.college, "cgpa": c.cgpa, "github": c.github,
        "skills": c.skills, "answer_1": c.answer_1, "answer_2": c.answer_2,
        "cover_letter": c.cover_letter, "applied_at": c.applied_at,
        "response_time_min": c.response_time_min, "location": c.location if hasattr(c,'location') else None,
        "years_experience": c.years_experience if hasattr(c,'years_experience') else 0,
        "final_score": round(c.final_score or 0, 1),
        "tier": c.tier or "—", "tier_slug": c.tier_slug or "—",
        "score_technical": c.score_technical or 0,
        "score_answer_quality": c.score_answer_quality or 0,
        "score_github": c.score_github or 0,
        "ai_penalty": c.ai_penalty or 0,
        "red_flag_penalty": c.red_flag_penalty or 0,
        "tech_keywords": json.loads(c.tech_keywords or "[]"),
        "ai_flags": json.loads(c.ai_flags or "[]"),
        "red_flags": json.loads(c.red_flags or "[]"),
        "answer_quality_note": c.answer_quality_note or "",
        "ai_strike_count": c.ai_strike_count or 0,
        "eliminated": c.eliminated or False,
        "elimination_reason": c.elimination_reason,
        "email_status": c.email_status or "pending",
        "email_type": c.email_type,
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


# ── SYSTEM ROUTES ────────────────────────────────────────────────

@app.get("/api/status", tags=["System"])
def status(db: Session = Depends(get_db), user: str = Depends(get_current_user)):
    return {
        "status": "running", "user": user,
        "candidates": db.query(Candidate).count(),
        "ai_integration": {
            "scoring":  "AI phrase detection (40+ ChatGPT patterns)",
            "emails":   "Groq LLaMA 3.3 70B (personalized content)",
            "insights": "Groq LLaMA 3.3 70B (pattern analysis)",
        }
    }


@app.post("/api/reset", tags=["System"],
          summary="Wipe entire database (called automatically on page reload)")
def reset_database(db: Session = Depends(get_db), user: str = Depends(get_current_user)):
    """
    Drops all tables and recreates them.
    Called from the frontend whenever the page loads.
    After reset, POST /api/load-data to repopulate.
    """
    wipe_db()
    return {"message": "Database wiped. POST /api/load-data to reload candidates.", "wiped_by": user}


@app.post("/api/load-data", tags=["System"],
          summary="Load data/candidates.json into fresh database")
def load_data(db: Session = Depends(get_db), user: str = Depends(get_current_user)):
    """
    Loads 2000 candidates from data/candidates.json.
    Scores each one immediately.
    Assumes database is already reset (fresh start).
    """
    import os
    if not os.path.exists("data/candidates.json"):
        raise HTTPException(400, detail="Run: python generate_data.py first")
    with open("data/candidates.json") as f:
        candidates = json.load(f)
    existing = {c.email for c in db.query(Candidate.email).all()}
    added = 0
    for c in candidates:
        if c["email"] not in existing:
            save_candidate(c, db); added += 1
    db.add(InteractionLog(event_type="data_loaded", actor=user,
        event_data=json.dumps({"count":added})))
    db.commit()
    return {"message": f"Loaded and scored {added} candidates", "total": db.query(Candidate).count(), "loaded_by": user}


# ── ANALYTICS ROUTES ─────────────────────────────────────────────

@app.get("/api/stats", tags=["Analytics"])
def stats(db: Session = Depends(get_db), user: str = Depends(get_current_user)):
    all_c = db.query(Candidate).all()
    if not all_c: return {"total":0}
    scores = [c.final_score or 0 for c in all_c]
    tiers  = defaultdict(int)
    estatus= defaultdict(int)
    groups = defaultdict(int)
    for c in all_c:
        tiers[c.tier_slug or "unknown"] += 1
        estatus[c.email_status or "pending"] += 1
        groups[c.group_label or "unknown"] += 1
    return {
        "total": len(all_c),
        "average_score": round(sum(scores)/len(scores),1),
        "top_score": round(max(scores),1),
        "bottom_score": round(min(scores),1),
        "tier_distribution": dict(tiers),
        "email_status": dict(estatus),
        "group_distribution": dict(groups),
        "ai_flagged": sum(1 for c in all_c if (c.ai_penalty or 0) > 0),
        "eliminated": sum(1 for c in all_c if c.eliminated),
        "no_github": sum(1 for c in all_c if not (c.github or "").strip()),
        "emails_sent": sum(1 for c in all_c if c.email_status != "pending"),
    }


@app.get("/api/leaderboard", tags=["Analytics"])
def leaderboard(n: int = Query(20, ge=1, le=200),
                db: Session = Depends(get_db),
                user: str = Depends(get_current_user)):
    top    = db.query(Candidate).order_by(Candidate.final_score.desc()).limit(n).all()
    result = [to_dict(c) for c in top]
    for i,c in enumerate(result): c["rank"] = i+1
    return {"count":len(result),"leaderboard":result}


# ── CANDIDATE ROUTES ──────────────────────────────────────────────

@app.get("/api/candidates", tags=["Candidates"])
def list_candidates(
    tier:      Optional[str]   = Query(None),
    min_score: Optional[float] = Query(None, ge=0, le=100),
    q:         Optional[str]   = Query(None),
    sort:      str             = Query("final_score"),
    order:     str             = Query("desc"),
    page:      int             = Query(1, ge=1),
    per_page:  int             = Query(50, ge=1, le=200),
    db:        Session         = Depends(get_db),
    user:      str             = Depends(get_current_user),
):
    query = db.query(Candidate)
    if tier:      query = query.filter(Candidate.tier_slug == tier.lower())
    if min_score: query = query.filter(Candidate.final_score >= min_score)
    if q:         query = query.filter(Candidate.name.ilike(f"%{q}%") | Candidate.email.ilike(f"%{q}%"))
    col   = getattr(Candidate, sort, Candidate.final_score)
    query = query.order_by(col.desc() if order=="desc" else col.asc())
    total = query.count()
    data  = query.offset((page-1)*per_page).limit(per_page).all()
    result = [to_dict(c) for c in data]
    for i,c in enumerate(result): c["rank"] = (page-1)*per_page+i+1
    return {"total":total,"page":page,"per_page":per_page,
            "total_pages":math.ceil(total/per_page) if total else 1,"candidates":result}


@app.get("/api/candidates/{cid}", tags=["Candidates"])
def get_candidate(cid: int, db: Session = Depends(get_db), user: str = Depends(get_current_user)):
    c = db.query(Candidate).filter(Candidate.id==cid).first()
    if not c: raise HTTPException(404,"Not found")
    return to_dict(c)


@app.post("/api/candidates", tags=["Candidates"], status_code=201)
def add_candidate(payload: CandidateIn, db: Session = Depends(get_db), user: str = Depends(get_current_user)):
    if db.query(Candidate).filter(Candidate.email==payload.email).first():
        raise HTTPException(400,"Email already exists")
    c = save_candidate(payload.model_dump(), db)
    return {"message":"Scored and added","candidate":to_dict(c)}


@app.delete("/api/candidates/{cid}", tags=["Candidates"])
def delete_candidate(cid: int, db: Session = Depends(get_db), user: str = Depends(get_current_user)):
    c = db.query(Candidate).filter(Candidate.id==cid).first()
    if not c: raise HTTPException(404,"Not found")
    db.delete(c); db.commit()
    return {"message":f"Candidate {cid} deleted","deleted_by":user}


# ── ANTI-CHEAT ROUTES ─────────────────────────────────────────────

@app.get("/api/flags/ai", tags=["Anti-Cheat"])
def flagged_ai(min_penalty: int = Query(5),
               db: Session = Depends(get_db),
               user: str = Depends(get_current_user)):
    flagged = db.query(Candidate).filter(Candidate.ai_penalty >= min_penalty).all()
    return {"count":len(flagged),"candidates":[{
        "id":c.id,"name":c.name,"email":c.email,
        "final_score":c.final_score,"ai_penalty":c.ai_penalty,
        "ai_flags":json.loads(c.ai_flags or "[]"),
        "tier_slug":c.tier_slug,
    } for c in flagged]}


@app.get("/api/flags/copyring", tags=["Anti-Cheat"])
def copy_ring(threshold: float = Query(0.65),
              db: Session = Depends(get_db),
              user: str = Depends(get_current_user)):
    from itertools import combinations
    all_c = db.query(Candidate).all()
    def jaccard(a,b):
        sa=set((a or "").lower().split()); sb=set((b or "").lower().split())
        return len(sa&sb)/len(sa|sb) if sa and sb else 0.0
    suspects = defaultdict(set)
    for i,j in combinations(range(len(all_c)),2):
        if jaccard(all_c[i].answer_1, all_c[j].answer_1) >= threshold:
            suspects[all_c[i].id].add(all_c[j].id)
            suspects[all_c[j].id].add(all_c[i].id)
    visited, clusters = set(), []
    for cid, peers in suspects.items():
        if cid in visited: continue
        cluster = {cid}|peers; visited |= cluster
        members = [c for c in all_c if c.id in cluster]
        if len(members) >= 2:
            clusters.append({"size":len(members),"members":[
                {"id":m.id,"name":m.name,"email":m.email,"score":m.final_score} for m in members]})
    return {"clusters_found":len(clusters),"threshold":threshold,"clusters":clusters}


# ── EMAIL ROUTES ──────────────────────────────────────────────────

@app.post("/api/emails/send", tags=["Emails"],
          summary="Send emails to fast-track, standard, review ONLY (not reject)")
def send_emails(bt: BackgroundTasks,
                db: Session = Depends(get_db),
                user: str = Depends(get_current_user)):
    def _run():
        from emails.email_engine import EmailOrchestrator
        eligible = db.query(Candidate).filter(
            Candidate.tier_slug.in_(["fast-track","standard","review"]),
            Candidate.email_status == "pending"
        ).all()
        if not eligible:
            print("  No eligible candidates to email.")
            return
        orch = EmailOrchestrator(db); orch.connect()
        stats = orch.send_to_qualified([to_dict(c) for c in eligible])
        db.add(InteractionLog(event_type="email_campaign",actor=user,
            event_data=json.dumps(stats)))
        db.commit()
        print(f"  Email campaign done: {stats}")
    bt.add_task(_run)
    return {"message":"Email campaign started. Sending to fast-track/standard/review only.","triggered_by":user}


@app.get("/api/emails/{cid}", tags=["Emails"])
def get_emails(cid: int, db: Session = Depends(get_db), user: str = Depends(get_current_user)):
    logs = db.query(EmailLog).filter(EmailLog.candidate_id==cid).order_by(EmailLog.sent_at).all()
    return {"candidate_id":cid,"count":len(logs),"emails":[{
        "direction":e.direction,"round":e.round_number,"type":e.email_type,
        "subject":e.subject,"body":e.body,
        "sent_at":e.sent_at.isoformat() if e.sent_at else None,
    } for e in logs]}


# ── LEARNING ROUTES ───────────────────────────────────────────────

@app.post("/api/learn/trigger", tags=["Learning"],
          summary="AI generates insights from hiring data (uses Groq)")
def trigger_learning(db: Session = Depends(get_db), user: str = Depends(get_current_user)):
    """
    AI IS USED HERE:
    Groq LLaMA 3.3 70B analyzes score distributions, AI flagging rates,
    tier distributions, and generates specific actionable insights.
    """
    from interaction_logs.llm_client import chat_with_fallback
    all_c  = db.query(Candidate).all()
    scores = [c.final_score or 0 for c in all_c]
    tiers  = defaultdict(int)
    groups = defaultdict(int)
    for c in all_c: tiers[c.tier_slug or "?"]+= 1; groups[c.group_label or "?"]+= 1
    stats  = {
        "total": len(all_c),
        "avg_score": round(sum(scores)/len(scores),1) if scores else 0,
        "tier_distribution": dict(tiers),
        "group_distribution": dict(groups),
        "ai_flagged": sum(1 for c in all_c if (c.ai_penalty or 0) > 0),
        "eliminated": sum(1 for c in all_c if c.eliminated),
        "emails_sent": sum(1 for c in all_c if c.email_status != "pending"),
    }
    insights = chat_with_fallback(
        prompt=f"Analyze this hiring data. Give 4-5 specific actionable insights:\n{json.dumps(stats,indent=2)}",
        system="You are a data analyst for a hiring system. Be specific and data-driven. No fluff.",
        max_tokens=600,
    )
    db.add(Learning(trigger_count=len(all_c), insight=insights, raw_stats=json.dumps(stats), generated_by=user))
    db.commit()
    return {"insights":insights,"stats":stats,"generated_by":user}


@app.get("/api/learn/history", tags=["Learning"])
def learning_history(db: Session = Depends(get_db), user: str = Depends(get_current_user)):
    ls = db.query(Learning).order_by(Learning.created_at.desc()).all()
    return {"count":len(ls),"learnings":[{
        "id":l.id,"trigger_count":l.trigger_count,"insight":l.insight,
        "generated_by":l.generated_by,
        "created_at":l.created_at.isoformat() if l.created_at else None,
    } for l in ls]}


# ── EXPORT ───────────────────────────────────────────────────────

@app.get("/api/export", tags=["Export"])
def export_json(db: Session = Depends(get_db), user: str = Depends(get_current_user)):
    all_c  = db.query(Candidate).order_by(Candidate.final_score.desc()).all()
    result = [to_dict(c) for c in all_c]
    for i,c in enumerate(result): c["rank"] = i+1
    return result


@app.get("/api/logs", tags=["Export"])
def get_logs(limit: int = Query(100), db: Session = Depends(get_db), user: str = Depends(get_current_user)):
    logs = db.query(InteractionLog).order_by(InteractionLog.created_at.desc()).limit(limit).all()
    return {"count":len(logs),"logs":[{
        "id":l.id,"event_type":l.event_type,"actor":l.actor,
        "event_data":l.event_data,"created_at":l.created_at.isoformat() if l.created_at else None,
    } for l in logs]}