# 🤖 HireBot — Autonomous Hiring System

> An end-to-end automated recruitment pipeline that screens 2000+ candidates, detects AI-generated responses, scores applicants using machine learning, sends personalized emails via Gmail, and provides a secure recruiter dashboard — all powered by **free LLM APIs**.

---

## Table of Contents

1. [What This Project Does](#what-this-project-does)
2. [Project Structure](#project-structure)
3. [Tech Stack](#tech-stack)
4. [Where AI is Used](#where-ai-is-used)
5. [About the Generated Data](#about-the-generated-data)
6. [Free APIs Used](#free-apis-used)
7. [Security Model](#security-model)
8. [Setup — Step by Step](#setup--step-by-step)
9. [How to Get Free API Keys](#how-to-get-free-api-keys)
10. [How to Get Gmail Credentials](#how-to-get-gmail-credentials)
11. [Running the Project](#running-the-project)
12. [API Endpoints Reference](#api-endpoints-reference)
13. [Scoring System Explained](#scoring-system-explained)
14. [Email System Explained](#email-system-explained)
15. [Database Reset Behavior](#database-reset-behavior)
16. [Recruiter Accounts](#recruiter-accounts)
17. [Switching to PostgreSQL](#switching-to-postgresql)
18. [Common Errors and Fixes](#common-errors-and-fixes)

---

## What This Project Does

HireBot simulates a fully autonomous hiring system that a company would use to screen internship applicants at scale. Given 2000 applications, the system:

1. **Scores every candidate** automatically on 5 dimensions using rule-based ML
2. **Detects AI-generated answers** using 40+ known ChatGPT fingerprint phrases
3. **Identifies copy rings** — groups of candidates who pasted the same answer from WhatsApp groups
4. **Assigns tiers** — Fast-Track, Standard, Review, or Reject — based on score
5. **Sends personalized emails** to Fast-Track, Standard, and Review candidates using Groq (free LLM). Reject tier gets no email.
6. **Manages multi-round conversations** — reads replies and generates contextual follow-ups
7. **Learns from patterns** — Groq analyzes hiring data and generates actionable insights
8. **Protects all data** behind JWT authentication — only authorized recruiters can access anything

---

## Project Structure

```
hiring_system/
│
├── main.py                    ← FastAPI application — all API routes
│                                JWT auth required on every /api/* route
│
├── config.py                  ← Reads all settings from .env
│
├── database.py                ← SQLAlchemy ORM models
│                                Tables: candidates, email_logs,
│                                        interaction_logs, learnings
│
├── llm_client.py              ← Unified LLM client for Groq + Gemini
│                                Both use OpenAI-compatible API format
│                                Auto-fallback: Groq fails → Gemini
│
├── generate_data.py           ← Generates 2000 fictional candidates
│                                10 different applicant archetypes
│
├── .env                       ← Your API keys and config (fill this in)
├── requirements.txt           ← All Python dependencies
│
├── auth/
│   └── security.py            ← JWT token creation and validation
│                                bcrypt password hashing
│                                OAuth2 password flow
│
├── core/
│   └── scorer.py              ← Candidate scoring engine
│                                Technical keyword detection
│                                Answer quality analysis
│                                AI phrase detection (40+ patterns)
│                                GitHub profile validation
│
├── emails/
│   └── email_engine.py        ← Gmail OAuth2 integration
│                                Groq-powered email generation
│                                Multi-round conversation management
│                                Thread tracking (no mix-ups)
│
├── static/
│   └── index.html             ← Full recruiter dashboard UI
│                                Login page → JWT auth
│                                Dashboard, Candidates, Emails,
│                                Anti-Cheat, AI Insights tabs
│
└── data/
    ├── candidates.json        ← 2000 generated candidates (auto-created)
    └── candidates.csv         ← Same data in CSV format
```

---

## Tech Stack

| Layer | Technology | Why |
|-------|-----------|-----|
| API Framework | FastAPI 0.110 | Fast, async, auto Swagger docs |
| Data Validation | Pydantic v2 | Request/response schema validation |
| Database ORM | SQLAlchemy 2.0 | Works with SQLite (dev) and PostgreSQL (prod) |
| ML / Data | pandas, numpy, scikit-learn | Candidate scoring and analysis |
| LLM (Primary) | Groq — LLaMA 3.3 70B | Email generation, insights — free |
| LLM (Fallback) | Gemini 2.0 Flash | Auto-fallback if Groq rate-limits — free |
| Email | Gmail API (OAuth 2.0) | Send and read emails — free |
| Auth | JWT (python-jose) + bcrypt (passlib) | Secure token-based auth |
| Frontend | Vanilla HTML/CSS/JS | No framework needed, fast loading |
| Server | Uvicorn (ASGI) | Production-grade async server |

---

## Where AI is Used

This is a key question. Here are all 6 places AI plays a role:

### 1. AI Phrase Detection — `core/scorer.py`
The scorer contains 40+ known ChatGPT output phrases. When a candidate's answer contains phrases like *"I'd be happy to help"*, *"in today's rapidly evolving landscape"*, *"robust and scalable"*, or *"cutting-edge solutions"*, the system flags it and deducts penalty points. This is pattern-based ML — trained on real examples of what AI assistants write.

### 2. Structural AI Detection — `core/scorer.py`
Beyond phrases, the system checks for structural patterns that AI models follow:
- The "Firstly... Secondly... Finally..." structure
- Suspiciously uniform paragraph lengths (AI tends to write evenly-sized paragraphs)
- Missing specificity — no numbers, no project names, no real metrics

### 3. Personalized Email Generation — `emails/email_engine.py`
When sending Round 1 emails, the system calls Groq (LLaMA 3.3 70B) with the candidate's actual application data. Groq generates a short, personalized email that references a specific project or technology the candidate mentioned. Not a template — a unique email for each person.

### 4. Contextual Follow-up Generation — `emails/email_engine.py`
When a candidate replies, the system reads their response and sends it to Groq along with the conversation history. Groq generates a follow-up question that directly references what the candidate said — like a real human recruiter would.

### 5. Hiring Pattern Insights — `main.py /api/learn/trigger`
After candidates are loaded and scored, you can trigger a learning cycle. The system sends aggregate stats (tier distribution, AI flagging rate, score distributions, group breakdowns) to Groq, which analyzes the data and returns 4-5 specific actionable insights about the candidate pool.

### 6. Auto-Fallback Intelligence — `llm_client.py`
If Groq hits its daily rate limit (1000 req/day on free tier), the system automatically switches to Gemini 2.0 Flash and continues without interruption. No manual intervention needed.

---

## About the Generated Data

All 2000 candidates are **100% fictional**. No real person's data is used anywhere. Names, emails, phone numbers, and GitHub URLs are randomly generated.

The data covers 10 real-world applicant archetypes you would actually see on Internshala:

| Group | Count | Description |
|-------|-------|-------------|
| `strong` | 300 (15%) | Real project descriptions with metrics, named technologies, specific numbers |
| `ai_heavy` | 400 (20%) | Heavy ChatGPT fingerprints — multiple known AI phrases per answer |
| `ai_subtle` | 160 (8%) | Only 1-2 AI phrases — harder to catch, tests detection sensitivity |
| `copy_a` | 160 (8%) | All paste the exact same answer (simulates WhatsApp group A) |
| `copy_b` | 140 (7%) | All paste a different identical answer (WhatsApp group B) |
| `hinglish` | 200 (10%) | Hindi-English mix — common in Indian applications |
| `oneword` | 140 (7%) | Zero effort — "Yes", "OK", "Interested" as answers |
| `overqualified` | 100 (5%) | 5+ years experience applying for an internship |
| `fresher` | 160 (8%) | Genuinely new, no projects, eager to learn |
| `average` | 240 (12%) | Realistic mixed quality — some good answers, some generic |

### Why does AI/copy detection work on fake data?

The fake data is **designed** to match what the detectors look for:

- The `ai_heavy` group has ChatGPT fingerprint phrases hardcoded into their answers
- The `copy_a` and `copy_b` groups share word-for-word identical text — Jaccard similarity = 1.0
- The `strong` group has specific metrics, project names, and technology references that score high

On **real Internshala data**, the same detectors work because:
- Real ChatGPT users naturally write the same fingerprint phrases
- Real WhatsApp groups paste identical answers
- Real strong candidates mention actual projects with numbers

GitHub detection behaves differently on fake vs real data because fake GitHub URLs (like `github.com/arjun-ml-dev`) don't actually exist, so the API returns 404 and scores 0. On real data, the GitHub API accurately checks repos, followers, and bio.

---

## Free APIs Used

All external APIs in this project are completely free. No credit card required for any of them.

| API | Purpose | Free Limit | Get Key |
|-----|---------|-----------|---------|
| **Groq** | Primary LLM — LLaMA 3.3 70B | 1000 req/day, 30 req/min | console.groq.com |
| **Google Gemini** | Fallback LLM — Gemini 2.0 Flash | 1000 req/day | aistudio.google.com/apikey |
| **Gmail OAuth** | Send and read emails | Free (your Gmail account) | Google Cloud Console |

Groq runs LLaMA 3.3 70B — a model that matches GPT-4 quality on most tasks — completely free. Gemini 2.0 Flash is Google's fast model with one of the most generous free tiers available. The system uses Groq as primary and automatically falls back to Gemini if needed.

---

## Security Model

The database and all API routes are protected at multiple levels:

**Authentication flow:**
1. Recruiter visits `http://localhost:8080` and sees a login page
2. They enter username and password
3. The server verifies credentials against `RECRUITER_ACCOUNTS` in `.env`
4. Passwords are **bcrypt-hashed** — plain text is never stored or compared directly
5. On success, the server issues a **signed JWT token** (expires in 8 hours by default)
6. Every subsequent API call must include `Authorization: Bearer <token>`
7. If the token is missing, expired, or tampered with — the server returns 401

**What's protected:**
- Every `/api/*` route requires a valid token
- The database file (`hiring_system.db`) cannot be read through the API without authentication
- Deleted or expired tokens immediately lose access
- Each action is logged with the recruiter's username (`actor` field in interaction_logs)

**To add or remove recruiters:** Edit `RECRUITER_ACCOUNTS` in `.env` and restart the server. No database migration needed.

---

## Setup — Step by Step

### Step 0 — Prerequisites
Make sure you have Python 3.10 or higher installed. Check with:
```bash
python --version
```

### Step 1 — Open the project in VS Code
```
File → Open Folder → select the hiring_system folder
```

### Step 2 — Open the terminal
```
Ctrl + `  (backtick)
```

### Step 3 — Create a virtual environment
```bash
python -m venv venv
```

### Step 4 — Activate the virtual environment

**Windows:**
```bash
venv\Scripts\activate
```

**Mac / Linux:**
```bash
source venv/bin/activate
```

You will see `(venv)` appear at the start of your terminal prompt. This means it worked.

### Step 5 — Install all dependencies
```bash
pip install -r requirements.txt
```

This takes 2-4 minutes on first run. It installs FastAPI, SQLAlchemy, scikit-learn, Gmail API libraries, JWT tools, and more.

### Step 6 — Get your free API keys

See the next section for detailed steps. Once you have them, open `.env` and fill in the values.

### Step 7 — Generate the candidate data
```bash
python generate_data.py
```

This creates `data/candidates.json` and `data/candidates.csv` with 2000 fictional candidates.

### Step 8 — Start the server
```bash
uvicorn main:app --reload --port 8080
```

The `--reload` flag auto-restarts the server whenever you edit a Python file. Good for development.

### Step 9 — Open the dashboard
```
http://localhost:8080
```

Login with:
- Username: `admin`
- Password: `Admin@123`

(Change these in `.env` → `RECRUITER_ACCOUNTS`)

### Step 10 — Load the candidates
Click the **"Reset & Load Data"** button in the top bar. This wipes the database and loads all 2000 candidates, scoring each one immediately.

---

## How to Get Free API Keys

### Groq API Key (30 seconds)

1. Go to [console.groq.com](https://console.groq.com)
2. Click **Sign Up** (Google login works)
3. On the left sidebar, click **API Keys**
4. Click **Create API Key**
5. Give it any name, click Create
6. Copy the key (starts with `gsk_`)
7. Paste into `.env` as: `GROQ_API_KEY=gsk_your_key_here`

No credit card. No phone number. Completely instant.

### Gemini API Key (30 seconds)

1. Go to [aistudio.google.com/apikey](https://aistudio.google.com/apikey)
2. Sign in with your Google account
3. Click **Create API Key**
4. Select any Google Cloud project (or create one — it's free)
5. Copy the key (starts with `AIza`)
6. Paste into `.env` as: `GEMINI_API_KEY=AIza_your_key_here`

---

## How to Get Gmail Credentials

Gmail uses OAuth 2.0, which means users authorize the app to send emails on their behalf. This is more involved but still free.

**Step 1:** Go to [console.cloud.google.com](https://console.cloud.google.com)

**Step 2:** Click the project dropdown at the top → **New Project** → Name it "HireBot" → Create

**Step 3:** In the left menu go to **APIs & Services → Library**

**Step 4:** Search for **Gmail API** → Click it → Click **Enable**

**Step 5:** Go to **APIs & Services → Credentials**

**Step 6:** Click **Create Credentials → OAuth 2.0 Client ID**

**Step 7:** If asked, configure the OAuth consent screen first:
- User type: External
- App name: HireBot
- User support email: your email
- Developer contact: your email
- Click Save and Continue (skip the scopes section)
- Add your Gmail address as a test user
- Save

**Step 8:** Back in Credentials → Create OAuth 2.0 Client ID:
- Application type: **Desktop App**
- Name: HireBot Desktop
- Click **Create**

**Step 9:** Click **Download JSON** on the popup

**Step 10:** Rename the downloaded file to `credentials.json` and place it in the project root folder (same folder as `main.py`)

**Step 11:** In `.env`, set `GMAIL_SENDER_EMAIL=your-gmail@gmail.com`

**Step 12:** The first time you click "Send Emails" in the dashboard, a browser window will open asking you to log in with Google and authorize the app. After you do this once, a `token.json` file is created automatically and you never need to log in again.

---

## Running the Project

### Start the server
```bash
uvicorn main:app --reload --port 8080
```

### Open the recruiter dashboard
```
http://localhost:8080
```

### Open the auto-generated API docs (Swagger UI)
```
http://localhost:8080/docs
```

### Run data generation separately (optional)
```bash
python generate_data.py
```

### Score candidates from command line (optional)
```bash
python core/scorer.py data/candidates.json
```

---

## API Endpoints Reference

All `/api/*` routes require `Authorization: Bearer <your_token>`.

Get a token first:
```bash
curl -X POST http://localhost:8080/auth/login \
  -d "username=admin&password=Admin@123"
```

### Auth
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/auth/login` | Login, returns JWT token |
| GET | `/auth/me` | Check current user |

### System
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/status` | Server status and AI integration info |
| POST | `/api/reset` | Wipe entire database |
| POST | `/api/load-data` | Load candidates.json into DB and score all |

### Analytics
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/stats` | Tier distribution, score stats, email status counts |
| GET | `/api/leaderboard?n=20` | Top N candidates by score |

### Candidates
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/candidates` | List all (filter, sort, paginate) |
| GET | `/api/candidates?tier=fast-track` | Filter by tier |
| GET | `/api/candidates?min_score=50` | Filter by minimum score |
| GET | `/api/candidates?q=rahul` | Search by name or email |
| GET | `/api/candidates/{id}` | Single candidate full detail |
| POST | `/api/candidates` | Score and add one new candidate |
| DELETE | `/api/candidates/{id}` | Remove a candidate |

### Anti-Cheat
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/flags/ai?min_penalty=5` | Candidates flagged for AI-generated answers |
| GET | `/api/flags/copyring?threshold=0.65` | Copy ring clusters (Jaccard similarity) |

### Emails
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/emails/send` | Send emails to fast-track, standard, review only |
| GET | `/api/emails/{id}` | Full email thread for one candidate |

### Learning
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/learn/trigger` | Groq analyzes hiring data, generates insights |
| GET | `/api/learn/history` | All past AI-generated insights |

### Export
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/export` | All candidates as JSON (ranked) |
| GET | `/api/logs?limit=100` | Full audit trail of all system actions |

---

## Scoring System Explained

Every candidate receives a score from 0 to 100. Here is exactly how it is calculated:

### Points Added

**Technical Keywords (0–25 points)**
The system scans all text fields (skills, answer_1, answer_2, cover letter) for recognized technology keywords. The list includes programming languages, ML frameworks, deployment tools, databases, and cloud platforms. Finding 0 keywords gives 0 points. Finding 1-2 gives 8. Finding 3-5 gives 15. Finding 6-10 gives 20. Finding 11+ gives 25.

**Answer Quality (0–25 points)**
Evaluated on two axes: word count and specificity. A 30-100 word answer scores 12 base points. A 100-300 word detailed answer scores 18. Then specificity patterns are checked — things like percentages (`87% accuracy`), ML metrics (`ROC-AUC of 0.89`), dataset sizes (`30,000 images`), first-person action verbs (`I built`, `I deployed`), links to real work (`github.com`), and named technologies with context. Each specificity hit adds bonus points up to 7.

**GitHub Profile (0–20 points)**
The real GitHub API is called for every non-empty GitHub link. If the user doesn't exist: 0 points. Empty profile (0 repos): 0 points. 1-2 repos: 5 points. 3-9 repos: 10 points. 10+ repos: 15 points. Followers and bio add up to 5 more points.

### Points Deducted

**AI Penalty (0–30 points deducted)**
Checked against 40+ known ChatGPT phrases and structural patterns. 0 flags: no penalty. 1 flag: -5 points. 2 flags: -12 points. 3 flags: -20 points. 4+ flags: -30 points.

**Red Flag Penalty (0–20 points deducted)**
One-word or two-word answers deduct 5 points per field. Placeholder GitHub URLs (like `yourusername` or `example`) deduct 10 points.

### Tier Assignment

| Tier | Score Range | What it means |
|------|-------------|---------------|
| 🟢 Fast-Track | 70–100 | Strong candidate — interview immediately |
| 🔵 Standard | 50–69 | Good candidate — standard process |
| 🟡 Review | 30–49 | Borderline — needs human review |
| 🔴 Reject | 0–29 | Auto-rejected — does not proceed |

---

## Email System Explained

The email system sends to **Fast-Track, Standard, and Review** candidates only. Reject tier receives no email at all.

Each email type uses a different prompt sent to Groq:

**Fast-Track email** — Short, excited, references one specific thing from the application (a project, a metric, a technology), asks one deep technical question about it. Under 150 words.

**Standard email** — Positive, professional, acknowledges something specific they mentioned, asks one clarifying technical question. Under 130 words.

**Review email** — Neutral, polite, asks them to share more details about one specific aspect of their application. Under 110 words.

**Follow-up emails (Rounds 2 and 3)** — Generated by reading the candidate's actual reply and crafting a response that references what they specifically said. Not a template. Maximum 3 rounds of conversation per candidate.

All emails are sent through Gmail API and stay in a single email thread per candidate (no mix-ups with 50+ simultaneous conversations).

---

## Database Reset Behavior

**When you reload the page**, the frontend JavaScript automatically calls `POST /api/reset` followed by `POST /api/load-data`. This means:

- The entire database is dropped and recreated (all tables wiped)
- All 2000 candidates from `data/candidates.json` are re-scored and re-inserted
- Email history, interaction logs, and learning insights are all cleared
- Every session starts completely fresh

This behavior is intentional for demo purposes — it ensures the system is always in a predictable state. In a production system, you would remove the auto-reset from the frontend.

To manually reset without reloading the page, click the **"Reset & Load Data"** button in the top bar, or call the API directly:

```bash
curl -X POST http://localhost:8080/api/reset -H "Authorization: Bearer <token>"
curl -X POST http://localhost:8080/api/load-data -H "Authorization: Bearer <token>"
```

---

## Recruiter Accounts

Accounts are defined in `.env` under `RECRUITER_ACCOUNTS`. The format is comma-separated `username:password` pairs:

```
RECRUITER_ACCOUNTS=admin:Admin@123,recruiter1:Recruiter@456,hr_manager:HRManager@789
```

When the server starts, it bcrypt-hashes all passwords and stores the hashes in memory. Plain text passwords are never kept anywhere after startup.

To add a new recruiter, add them to `.env` and restart the server. To remove access, delete them from `.env` and restart.

**Change the default password before sharing the system with anyone.**

---

## Switching to PostgreSQL

The project uses SQLite by default (no setup needed). To switch to PostgreSQL for production:

**Step 1:** Install PostgreSQL on your machine or use a hosted service

**Step 2:** Create a database:
```sql
CREATE DATABASE hiring_db;
```

**Step 3:** Update `.env`:
```
DATABASE_URL=postgresql://postgres:yourpassword@localhost:5432/hiring_db
```

**Step 4:** Install the PostgreSQL driver:
```bash
pip install psycopg2-binary
```

**Step 5:** Restart the server. SQLAlchemy will create all tables automatically.

Everything else stays the same. SQLAlchemy's ORM abstracts the database completely.

---

## Common Errors and Fixes

**"ModuleNotFoundError: No module named 'fastapi'"**
You forgot to activate the virtual environment. Run `venv\Scripts\activate` (Windows) or `source venv/bin/activate` (Mac/Linux) and then retry.

**"data/candidates.json not found"**
Run `python generate_data.py` first before starting the server.

**"Invalid or expired token"**
Your JWT token expired (default: 8 hours). Log in again at `http://localhost:8080`.

**"LLM unavailable — check API keys in .env"**
Both Groq and Gemini failed. Check that your API keys in `.env` are correct and not expired. Groq keys start with `gsk_`, Gemini keys start with `AIza`.

**"credentials.json not found"**
You haven't set up Gmail OAuth yet. Follow the Gmail credentials section above. The email features will not work without this file.

**Email sends go to spam**
This is normal for new Gmail senders. Ask candidates to add your email to their contacts. In a production setup you would use a domain email with SPF/DKIM records.

**Server won't start on port 8080**
Something else is using that port. Change it in `.env` (`PORT=9000`) and restart with `uvicorn main:app --reload --port 9000`.

**"Database is locked" error**
SQLite has file locking. Make sure only one instance of the server is running. Kill any background processes and restart.

---

## Built With

This project was built as part of a hiring system application challenge, demonstrating autonomous candidate screening using only free-tier APIs and open-source Python libraries. All scoring logic, email generation, and AI integration was built from scratch without any paid services.

**Developer:** Kumbarthi Akshay Kumar  
**Institution:** ABV-IIITM Gwalior  
**Stack:** Python · FastAPI · LangChain · FAISS · sentence-transformers · scikit-learn · PostgreSQL