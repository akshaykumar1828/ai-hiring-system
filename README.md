# 🤖 Autonomous Hiring System
**Stack: FastAPI · LangChain · FAISS · sentence-transformers · scikit-learn · pandas**
**All APIs used are 100% FREE — no credit card required**

---

## Free APIs Used

| API | Purpose | Limit | Signup |
|-----|---------|-------|--------|
| **Groq** (LLaMA 3.3 70B) | Email generation, insights | 1000 req/day free | console.groq.com |
| **Google Gemini** (Flash) | Fallback LLM | 1000 req/day free | aistudio.google.com |
| **HuggingFace** | Embeddings (anti-cheat + RAG) | Free tier | huggingface.co |
| **Gmail OAuth** | Send/read emails | Free (your Gmail) | Google Cloud Console |

---

## Project Structure

```
hiring_system/
├── main.py                  ← FastAPI app — run this
├── config.py                ← reads .env
├── database.py              ← SQLAlchemy models
├── llm_client.py            ← unified Groq/Gemini client (same openai SDK)
├── generate_data.py         ← generates 50 dummy candidates
├── .env                     ← YOUR API KEYS (fill in)
├── requirements.txt
│
├── core/
│   ├── scorer.py            ← Component 2: scoring & ranking
│   ├── anticheat.py         ← Component 4: HF embeddings + Groq baseline
│   └── self_learning.py     ← Component 5: LangChain + FAISS + Groq
│
└── emails/
    └── email_engine.py      ← Component 3: Gmail + Groq email conversations
```

---

## Setup in VS Code

### Step 1: Open VS Code terminal
`Ctrl + `` ` `` `

### Step 2: Create virtual environment
```bash
python -m venv venv
```

### Step 3: Activate virtual environment
```bash
# Windows
venv\Scripts\activate

# Mac / Linux
source venv/bin/activate
```
You should see `(venv)` in your terminal prompt.

### Step 4: Install dependencies
```bash
pip install -r requirements.txt
```
> Takes 3–5 minutes first time.

### Step 5: Get your FREE API keys (takes ~5 minutes total)

#### Groq (fastest — 30 seconds)
1. Go to https://console.groq.com
2. Sign up with Google
3. Click **API Keys** → **Create API Key**
4. Copy the key → paste into `.env` as `GROQ_API_KEY=gsk_...`

#### Google Gemini (30 seconds)
1. Go to https://aistudio.google.com/apikey
2. Sign in with Google → **Create API key**
3. Copy → paste into `.env` as `GEMINI_API_KEY=AIza...`

#### HuggingFace (1 minute)
1. Go to https://huggingface.co/join
2. Sign up → go to https://huggingface.co/settings/tokens
3. **New token** → name it anything → **Read** → **Create**
4. Copy → paste into `.env` as `HUGGINGFACE_API_KEY=hf_...`

#### Gmail (only needed for Component 3 — email sending)
1. Go to https://console.cloud.google.com
2. Create project → name "Hiring System"
3. **APIs & Services** → **Library** → search "Gmail API" → **Enable**
4. **APIs & Services** → **Credentials** → **Create Credentials** → **OAuth 2.0 Client ID**
5. Application type: **Desktop App** → **Create** → **Download JSON**
6. Rename downloaded file to `credentials.json`
7. Place `credentials.json` in the project root folder
8. First run of `/emails/send-round1` will open browser for Google login → auto-creates `token.json`

### Step 6: Generate dummy data
```bash
python generate_data.py
```

### Step 7: Start the server
```bash
uvicorn main:app --reload --port 8080
```

### Step 8: Load data into database
```bash
# Option A — browser
# Open http://localhost:8080/docs → /load-data → Execute

# Option B — terminal
curl -X POST http://localhost:8080/load-data
```

### Step 9: Open Swagger UI
```
http://localhost:8080/docs
```

---

## What works WITHOUT any API keys

These work immediately with zero setup:
- ✅ `/load-data` — load candidates
- ✅ `/candidates` — list, filter, paginate
- ✅ `/stats` — score distribution
- ✅ `/leaderboard` — top candidates
- ✅ `/flags/ai` — AI phrase detection
- ✅ `/flags/copyring` — copy-ring detection
- ✅ `/export/json` — full export

## What needs API keys

| Feature | Needs |
|---------|-------|
| `/anticheat/run` (embedding similarity) | HuggingFace key |
| `/emails/send-round1` | Groq key + Gmail credentials.json |
| `/learn/trigger` (insights) | Groq key |
| `/learn/ask` (RAG Q&A) | HuggingFace key + Groq key |

---

## All API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/` | System status |
| POST | `/load-data` | Load dummy candidates into DB |
| GET | `/stats` | Score stats, tier distribution |
| GET | `/leaderboard?n=10` | Top N candidates |
| GET | `/candidates` | All candidates |
| GET | `/candidates?tier=fast-track` | Filter by tier |
| GET | `/candidates?min_score=40` | Filter by score |
| GET | `/candidates?q=rahul` | Search name/email |
| GET | `/candidates/{id}` | Single candidate |
| POST | `/candidates` | Score + add one |
| POST | `/candidates/batch` | Score + add many |
| DELETE | `/candidates/{id}` | Remove |
| GET | `/flags/ai` | AI-generated flags |
| GET | `/flags/copyring` | Copy-ring clusters |
| POST | `/anticheat/run` | Full embedding anti-cheat |
| GET | `/emails/{id}` | Email thread |
| POST | `/emails/send-round1` | Send Round 1 via Gmail |
| POST | `/learn/ask` | RAG question over learnings |
| POST | `/learn/trigger` | Force learning cycle |
| GET | `/learn/history` | Past insights |
| GET | `/export/json` | Full JSON export |
| GET | `/logs` | Interaction log |

---

## Example — Score your own profile (from your resume)

```bash
curl -X POST http://localhost:8080/candidates \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Kumbarthi Akshay Kumar",
    "email": "kumbarthiakshaykumar@gmail.com",
    "college": "ABV-IIITM Gwalior",
    "cgpa": 8.24,
    "github": "https://github.com/your-github",
    "skills": "Python, SQL, FastAPI, LangChain, FAISS, RAG, sentence-transformers, TensorFlow, Keras, ResNet50, TFLite, scikit-learn, PostgreSQL, Docker, Hugging Face, Git",
    "answer_1": "Built a RAG system using LangChain + FAISS for multi-PDF Q&A. FastAPI backend, Streamlit UI. Deployed on Render. Also built stacking ensemble (ROC-AUC 0.89) on YouTube trending dataset across 8 countries.",
    "answer_2": "Hardest bug: TFLite model predictions wrong in prod, fine in Colab. Root cause was PIL vs OpenCV color channel order (RGB vs BGR). Fixed with explicit channel conversion.",
    "response_time_min": 45
  }'
```

---

## Switch to PostgreSQL (production)
Your resume lists PostgreSQL. Change one line in `.env`:
```
DATABASE_URL=postgresql://postgres:yourpassword@localhost:5432/hiring_db
```
SQLAlchemy auto-creates all tables on next startup.
