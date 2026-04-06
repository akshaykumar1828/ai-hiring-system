"""
emails/email_engine.py — Automated Email System
=================================================
AI IS USED HERE:
  Groq (free LLaMA 3.3 70B) generates ALL email content.
  Each email is personalized — references the candidate's actual
  project, technology, or answer. Not templates.

Sends to: fast-track, standard, review ONLY.
Reject tier does NOT receive emails (as per your requirement).

Email types:
  fast-track → Excited shortlisting + technical deep-dive question
  standard   → Positive follow-up + clarifying technical question
  review     → Neutral clarification request
"""

import os, base64, json, time
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime
from typing import Optional

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from config import GMAIL_CREDENTIALS, GMAIL_TOKEN, GMAIL_SENDER
from llm_client import chat_with_fallback

SCOPES = [
    "https://www.googleapis.com/auth/gmail.send",
    "https://www.googleapis.com/auth/gmail.readonly",
    "https://www.googleapis.com/auth/gmail.modify",
]

SYSTEM_FAST_TRACK = """You are a recruiter at a fast-growing AI startup.
The candidate has been SHORTLISTED. Write a short excited email.
Rules:
- First name only
- Reference ONE specific project or metric from their application
- Ask ONE deep technical question about it (not generic)
- Under 150 words. Genuine engineer tone.
- End: — Hiring Team"""

SYSTEM_STANDARD = """You are a recruiter at a tech startup.
Write a short positive follow-up email to a promising candidate.
Rules:
- First name only
- Acknowledge something specific they mentioned
- Ask ONE clarifying technical question
- Under 130 words. Professional but warm.
- End: — Hiring Team"""

SYSTEM_REVIEW = """You are a recruiter at a tech startup.
Write a short neutral email asking for more information.
Rules:
- First name only
- Mention their application was received
- Ask them to share more details about one specific thing
- Under 110 words. Polite and clear.
- End: — Hiring Team"""

SYSTEM_FOLLOWUP = """You are a recruiter doing an email-based technical screen.
Candidate replied. Write a SHORT contextual follow-up.
Rules:
- Reference something SPECIFIC from their reply
- If technical → ask to go deeper on a specific edge case
- If vague → ask a concrete follow-up to test real knowledge
- Under 120 words. Engineer tone.
- End: — Hiring Team"""


def get_gmail_service():
    creds = None
    if os.path.exists(GMAIL_TOKEN):
        creds = Credentials.from_authorized_user_file(GMAIL_TOKEN, SCOPES)
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow  = InstalledAppFlow.from_client_secrets_file(GMAIL_CREDENTIALS, SCOPES)
            creds = flow.run_local_server(port=0)
        with open(GMAIL_TOKEN,"w") as f: f.write(creds.to_json())
    return build("gmail","v1",credentials=creds)


def _parse_kw(kw):
    if isinstance(kw, list): return kw
    try:
        import json as _j; return _j.loads(kw)
    except: return []


def generate_email_body(candidate: dict) -> tuple[str, str, str]:
    """
    Generate email content based on tier.
    Returns (subject, body, email_type)
    Only for fast-track, standard, review.
    """
    tier   = candidate.get("tier_slug","review")
    name   = candidate.get("name","").split()[0]
    kw     = _parse_kw(candidate.get("tech_keywords",[]))
    prompt = f"""Candidate first name: {name}
Tier: {tier}
College: {candidate.get('college','')}  CGPA: {candidate.get('cgpa','')}
Skills: {candidate.get('skills','')}
Project answer: {str(candidate.get('answer_1',''))[:500]}
Technical answer: {str(candidate.get('answer_2',''))[:400]}
Tech keywords detected: {', '.join(kw[:8])}
Score: {candidate.get('final_score',0):.0f}/100"""

    if tier == "fast-track":
        subject    = f"🎯 You've been shortlisted! — Quick technical question"
        system     = SYSTEM_FAST_TRACK
        email_type = "shortlisted"
    elif tier == "standard":
        subject    = f"Your application — we'd like to know more"
        system     = SYSTEM_STANDARD
        email_type = "follow_up"
    else:  # review
        subject    = f"Your application — quick clarification needed"
        system     = SYSTEM_REVIEW
        email_type = "clarification"

    body = chat_with_fallback(prompt, system=system, max_tokens=280)
    return subject, body, email_type


def send_email(service, to: str, subject: str, body: str, thread_id: Optional[str]=None) -> dict:
    msg = MIMEMultipart("alternative")
    msg["To"] = to; msg["From"] = GMAIL_SENDER; msg["Subject"] = subject
    msg.attach(MIMEText(body,"plain"))
    raw     = base64.urlsafe_b64encode(msg.as_bytes()).decode()
    payload = {"raw":raw}
    if thread_id: payload["threadId"] = thread_id
    sent = service.users().messages().send(userId="me",body=payload).execute()
    return {"message_id":sent["id"],"thread_id":sent.get("threadId","")}


def get_unread_replies(service) -> list:
    results = service.users().messages().list(userId="me",q="is:unread label:INBOX",maxResults=50).execute()
    emails  = []
    for m in results.get("messages",[]):
        msg     = service.users().messages().get(userId="me",id=m["id"],format="full").execute()
        headers = {h["name"]:h["value"] for h in msg["payload"]["headers"]}
        body    = _extract_body(msg["payload"])
        emails.append({"message_id":msg["id"],"thread_id":msg.get("threadId",""),
                        "from":headers.get("From",""),"subject":headers.get("Subject",""),"body":body})
        service.users().messages().modify(userId="me",id=m["id"],body={"removeLabelIds":["UNREAD"]}).execute()
    return emails


def _extract_body(payload):
    if payload.get("mimeType") == "text/plain":
        data = payload.get("body",{}).get("data","")
        return base64.urlsafe_b64decode(data+"==").decode("utf-8",errors="ignore")
    for part in payload.get("parts",[]): 
        r = _extract_body(part)
        if r: return r
    return ""


class EmailOrchestrator:
    """
    Manages emails for fast-track, standard, review candidates only.
    Reject tier is excluded entirely.
    """
    def __init__(self, db_session, poll_seconds=300):
        self.db = db_session; self.poll = poll_seconds
        self.service = None; self._thread_map = {}

    def connect(self):
        self.service = get_gmail_service()
        print("  ✅ Gmail connected")
        from database import EmailLog
        for t in self.db.query(EmailLog).all():
            if t.gmail_thread_id:
                self._thread_map[t.gmail_thread_id] = t.candidate_id

    def send_to_qualified(self, candidates: list) -> dict:
        """
        Send emails ONLY to fast-track, standard, review.
        Reject tier is completely skipped.
        """
        from database import EmailLog, InteractionLog, Candidate as DbC

        # Filter: exclude reject, exclude already emailed
        eligible = [c for c in candidates
                    if c.get("tier_slug") in ("fast-track","standard","review")
                    and c.get("email_status") == "pending"]

        print(f"\n  Sending to {len(eligible)} qualified candidates (fast-track/standard/review)...")
        print(f"  Skipping reject tier entirely.")

        stats = {"sent":0,"failed":0}
        for i, c in enumerate(eligible):
            try:
                subject, body, email_type = generate_email_body(c)
                sent = send_email(self.service, c["email"], subject, body)

                self.db.add(EmailLog(
                    candidate_id=c["id"], gmail_thread_id=sent["thread_id"],
                    gmail_msg_id=sent["message_id"], direction="sent",
                    subject=subject, body=body, round_number=1, email_type=email_type,
                ))
                db_c = self.db.query(DbC).filter(DbC.id==c["id"]).first()
                if db_c:
                    db_c.email_status="sent"; db_c.current_round=1
                    db_c.email_type=email_type; db_c.last_emailed_at=datetime.utcnow()
                self.db.add(InteractionLog(
                    candidate_id=c["id"], event_type=f"email_sent_{email_type}",
                    event_data=json.dumps({"tier":c.get("tier_slug")}),
                ))
                self.db.commit()
                self._thread_map[sent["thread_id"]] = c["id"]
                stats["sent"] += 1
                print(f"  [{i+1:4d}] ✉  {c['name']:<30} ({c.get('tier_slug')}) → sent")
                time.sleep(0.8)

            except Exception as e:
                stats["failed"] += 1
                print(f"  [{i+1:4d}] ✗  {c.get('name','?')}: {str(e)[:60]}")

        return stats

    def process_replies(self):
        from database import EmailLog, InteractionLog, Candidate as DbC
        print(f"\n  [{datetime.now().strftime('%H:%M:%S')}] Polling inbox...")
        for reply in get_unread_replies(self.service):
            cid = self._thread_map.get(reply["thread_id"])
            if not cid: continue
            candidate = self.db.query(DbC).filter(DbC.id==cid).first()
            if not candidate or candidate.eliminated: continue
            self.db.add(EmailLog(
                candidate_id=cid, gmail_thread_id=reply["thread_id"],
                gmail_msg_id=reply["message_id"], direction="received",
                subject=reply["subject"], body=reply["body"],
                round_number=candidate.current_round,
            ))
            next_round = candidate.current_round + 1
            if candidate.tier_slug in ("fast-track","standard") and next_round <= 3:
                followup = chat_with_fallback(
                    f"Candidate: {candidate.name}\nRound: {next_round}\nTheir reply:\n{reply['body'][:800]}",
                    system=SYSTEM_FOLLOWUP, max_tokens=250,
                )
                sent = send_email(self.service, candidate.email,
                    f"Re: {reply['subject']}", followup, thread_id=reply["thread_id"])
                self.db.add(EmailLog(
                    candidate_id=cid, gmail_thread_id=reply["thread_id"],
                    gmail_msg_id=sent["message_id"], direction="sent",
                    subject=f"Re: {reply['subject']}", body=followup, round_number=next_round,
                ))
                candidate.current_round=next_round; candidate.email_status="replied"
                candidate.last_emailed_at=datetime.utcnow()
                print(f"  ✉  Round {next_round} → {candidate.name}")
            elif next_round > 3:
                candidate.email_status="completed"
            self.db.add(InteractionLog(
                candidate_id=cid, event_type="candidate_replied",
                event_data=json.dumps({"round":candidate.current_round}),
            ))
            self.db.commit()

    def start(self):
        print(f"  Email loop started (poll every {self.poll}s)")
        while True:
            try: self.process_replies()
            except Exception as e: print(f"  Loop error: {e}")
            time.sleep(self.poll)