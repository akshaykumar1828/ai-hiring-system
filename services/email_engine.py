"""
emails/email_engine.py — Component 3: Multi-Round Email Conversations
======================================================================
FREE APIs used:
  - Groq (free) → generates contextual email replies using LLaMA 3.3 70B
  - Gmail API (free OAuth) → sends and reads emails

Flow:
  1. Score candidates → send Round 1 emails to Fast-Track + Standard
  2. Poll inbox every 5 min for replies
  3. Groq generates contextual follow-up (references specific things they said)
  4. Track thread IDs → all emails stay in one Gmail thread
"""

import os, base64, json, time, re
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
from app.config import GMAIL_CREDENTIALS, GMAIL_TOKEN, GMAIL_SENDER, EMAIL_SUBJECT_PREFIX
from services.llm_client import chat_with_fallback

SCOPES = [
    "https://www.googleapis.com/auth/gmail.send",
    "https://www.googleapis.com/auth/gmail.readonly",
    "https://www.googleapis.com/auth/gmail.modify",
]

ROUND1_SYSTEM = """You are a recruiter at a fast-growing AI startup.
Write a SHORT genuine email to a candidate who applied for an ML/software internship.
Rules:
- Address by first name only
- Reference ONE specific thing from their application (a project, metric, or technology)
- Ask ONE technical follow-up question about what they built
- Under 150 words. Sound like a real human engineer, not HR.
- Do NOT use: "I hope this email finds you well", "Dear candidate", generic openers
- End with: — Hiring Team"""

FOLLOWUP_SYSTEM = """You are a recruiter conducting a technical interview over email.
The candidate just replied. Write a SHORT contextual response.
Rules:
- Reference something SPECIFIC they said in their reply
- If they mentioned a technique → ask them to go deeper ("how did you handle X?")
- If their answer was vague → ask a pointed follow-up to test real knowledge
- If they gave a great answer → acknowledge briefly and ask the next question
- Under 120 words. Sound like a thoughtful engineer.
- End with: — Hiring Team"""


def get_gmail_service():
    """Gmail OAuth2 — first run opens browser, then auto-refreshes."""
    creds = None
    if os.path.exists(GMAIL_TOKEN):
        creds = Credentials.from_authorized_user_file(GMAIL_TOKEN, SCOPES)
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(GMAIL_CREDENTIALS, SCOPES)
            creds = flow.run_local_server(port=0)
        with open(GMAIL_TOKEN,"w") as f: f.write(creds.to_json())
    return build("gmail","v1",credentials=creds)


def generate_round1(candidate: dict) -> str:
    """Generate personalized Round 1 email using Groq (free LLaMA 3.3 70B)."""
    keywords = candidate.get("tech_keywords", [])
    if isinstance(keywords, str):
        import json as _json
        try: keywords = _json.loads(keywords)
        except: keywords = []

    return chat_with_fallback(
        prompt=f"""Candidate: {candidate.get('name')}
Skills: {candidate.get('skills','')}
Project answer: {candidate.get('answer_1','')}
Technical answer: {candidate.get('answer_2','')}
GitHub: {candidate.get('github','')}
Tech found: {', '.join(keywords)}
Score: {candidate.get('final_score',0):.0f}/100

Write the Round 1 email.""",
        system=ROUND1_SYSTEM,
        max_tokens=300,
    )


def generate_followup(candidate: dict, reply: str, round_num: int) -> str:
    """Generate contextual follow-up using Groq (references candidate's actual words)."""
    return chat_with_fallback(
        prompt=f"""Candidate: {candidate.get('name')}
Their skills: {candidate.get('skills','')}
Round: {round_num}
Their reply:
---
{reply}
---
Write the follow-up email.""",
        system=FOLLOWUP_SYSTEM,
        max_tokens=250,
    )


def send_email(service, to: str, subject: str, body: str, thread_id: Optional[str] = None) -> dict:
    msg = MIMEMultipart("alternative")
    msg["To"] = to; msg["From"] = GMAIL_SENDER
    msg["Subject"] = f"{EMAIL_SUBJECT_PREFIX} {subject}"
    msg.attach(MIMEText(body,"plain"))
    raw = base64.urlsafe_b64encode(msg.as_bytes()).decode()
    payload = {"raw": raw}
    if thread_id: payload["threadId"] = thread_id
    sent = service.users().messages().send(userId="me", body=payload).execute()
    return {"message_id": sent["id"], "thread_id": sent.get("threadId","")}


def get_unread_replies(service) -> list[dict]:
    results = service.users().messages().list(userId="me", q="is:unread label:INBOX", maxResults=50).execute()
    emails  = []
    for m in results.get("messages",[]):
        msg     = service.users().messages().get(userId="me", id=m["id"], format="full").execute()
        headers = {h["name"]: h["value"] for h in msg["payload"]["headers"]}
        body    = _extract_body(msg["payload"])
        emails.append({
            "message_id": msg["id"], "thread_id": msg.get("threadId",""),
            "from": headers.get("From",""), "subject": headers.get("Subject",""), "body": body,
        })
        service.users().messages().modify(userId="me", id=m["id"], body={"removeLabelIds":["UNREAD"]}).execute()
    return emails


def _extract_body(payload: dict) -> str:
    if payload.get("mimeType") == "text/plain":
        data = payload.get("body",{}).get("data","")
        return base64.urlsafe_b64decode(data+"==").decode("utf-8",errors="ignore")
    for part in payload.get("parts",[]): 
        r = _extract_body(part)
        if r: return r
    return ""


class EmailOrchestrator:
    def __init__(self, db_session, poll_seconds: int = 300):
        self.db = db_session; self.poll = poll_seconds
        self.service = None; self._thread_map = {}

    def connect(self):
        self.service = get_gmail_service()
        print("  ✅ Gmail connected")
        # Load existing threads
        from db.database import EmailThread
        for t in self.db.query(EmailThread).all():
            if t.gmail_thread_id: self._thread_map[t.gmail_thread_id] = t.candidate_id

    def send_round1_batch(self, candidates: list[dict]) -> list[dict]:
        from db.database import EmailThread, InteractionLog, Candidate
        eligible = candidates[:1] 
        print(f"\n  Sending Round 1 to {len(eligible)} candidates...")
        results = []
        for c in eligible:
            try:
                body    = generate_round1(c)
                subject = "Your application — quick follow-up"
                TEST_EMAIL = "mlresearcher18@gmail.com"
                sent    = send_email(self.service, TEST_EMAIL, subject, body)
                self.db.add(EmailThread(candidate_id=c["id"], gmail_thread_id=sent["thread_id"],
                    gmail_msg_id=sent["message_id"], direction="sent", subject=subject, body=body, round_number=1))
                db_c = self.db.query(Candidate).filter(Candidate.id==c["id"]).first()
                if db_c: db_c.current_round=1; db_c.email_status="contacted"; db_c.last_emailed_at=datetime.utcnow()
                self.db.add(InteractionLog(candidate_id=c["id"], event_type="emailed_round_1",
                    event_data=json.dumps({"thread_id":sent["thread_id"]})))
                self.db.commit()
                self._thread_map[sent["thread_id"]] = c["id"]
                results.append({"id":c["id"],"name":c["name"],"status":"sent"})
                print(f"    ✉  {c['name']} ({c['email']})")
                time.sleep(1)
            except Exception as e:
                print(f"    ✗  {c.get('name','?')}: {e}")
                results.append({"id":c.get("id"),"name":c.get("name"),"status":"failed","error":str(e)})
        return results

    def process_replies(self):
        from db.database import EmailThread, InteractionLog, Candidate
        print(f"\n  [{datetime.now().strftime('%H:%M:%S')}] Checking inbox...")
        replies = get_unread_replies(self.service)
        if not replies: print("  No new replies."); return
        print(f"  {len(replies)} new replies")
        for reply in replies:
            cid = self._thread_map.get(reply["thread_id"])
            if not cid: continue
            candidate = self.db.query(Candidate).filter(Candidate.id==cid).first()
            if not candidate or candidate.eliminated: continue
            self.db.add(EmailThread(candidate_id=cid, gmail_thread_id=reply["thread_id"],
                gmail_msg_id=reply["message_id"], direction="received",
                subject=reply["subject"], body=reply["body"], round_number=candidate.current_round))
            next_round = candidate.current_round + 1
            if next_round > 3:
                candidate.email_status = "completed"
                print(f"  ✅ {candidate.name} — all 3 rounds complete")
            else:
                body = generate_followup(candidate.__dict__, reply["body"], next_round)
                sent = send_email(self.service, candidate.email,
                    "Re: Your application — follow-up", body, reply["thread_id"])
                self.db.add(EmailThread(candidate_id=cid, gmail_thread_id=reply["thread_id"],
                    gmail_msg_id=sent["message_id"], direction="sent",
                    subject="Re: Your application — follow-up", body=body, round_number=next_round))
                candidate.current_round=next_round; candidate.last_emailed_at=datetime.utcnow()
                self.db.add(InteractionLog(candidate_id=cid, event_type=f"emailed_round_{next_round}",
                    event_data=json.dumps({"thread_id":reply["thread_id"]})))
                print(f"  ✉  Round {next_round} → {candidate.name}")
            self.db.commit()

    def start(self):
        print(f"\n  Email loop running (every {self.poll}s)")
        while True:
            try: self.process_replies()
            except Exception as e: print(f"  Loop error: {e}")
            time.sleep(self.poll)
