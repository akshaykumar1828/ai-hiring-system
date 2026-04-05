"""
core/self_learning.py — Component 5: Self-Learning (RAG)
=========================================================
FREE APIs used:
  - Groq (free) → LLM for generating insights
  - HuggingFace embeddings (free) → power the FAISS vector store
  - FAISS (local) → vector search over learnings

Stack: LangChain + FAISS + HuggingFace embeddings + Groq LLM
(matches Akshay's resume: LangChain, RAG, FAISS, LLM Agents)
"""

import json, os
from datetime import datetime
from typing import Optional

from langchain_community.vectorstores import FAISS
from langchain_community.embeddings import HuggingFaceInferenceAPIEmbeddings
from langchain_openai import ChatOpenAI          # works with Groq (OpenAI-compatible)
from langchain.chains import RetrievalQA
from langchain.prompts import PromptTemplate
from langchain.schema import Document

import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from app.config import GROQ_API_KEY, HUGGINGFACE_API_KEY, LEARNING_TRIGGER, get_llm_config

FAISS_PATH = "data/faiss_learnings"
os.makedirs("data", exist_ok=True)
os.makedirs(FAISS_PATH, exist_ok=True)


# ── Free Embeddings via HuggingFace API ─────────────────────────

def get_embeddings():
    """HuggingFace free Inference API embeddings — no local model needed."""
    return HuggingFaceInferenceAPIEmbeddings(
        api_key=HUGGINGFACE_API_KEY,
        model_name="sentence-transformers/all-MiniLM-L6-v2",
    )


# ── Free LLM via Groq (OpenAI-compatible) ───────────────────────

def get_llm():
    """Groq LLM via OpenAI-compatible SDK — free."""
    cfg = get_llm_config("groq")
    return ChatOpenAI(
        model=cfg["model"],
        openai_api_key=cfg["api_key"],
        openai_api_base=cfg["base_url"],
        max_tokens=600,
        temperature=0.3,
    )


# ── FAISS Knowledge Base ─────────────────────────────────────────

class LearningKnowledgeBase:
    """FAISS vector store of all insights. Powered by free HF embeddings."""

    def __init__(self):
        self.embeddings  = get_embeddings()
        self.vectorstore = None
        self._load()

    def _load(self):
        idx = os.path.join(FAISS_PATH, "index.faiss")
        if os.path.exists(idx):
            print("  Loading FAISS knowledge base...")
            self.vectorstore = FAISS.load_local(
                FAISS_PATH, self.embeddings, allow_dangerous_deserialization=True
            )
        else:
            print("  FAISS knowledge base empty — will be created after first learning cycle.")

    def add(self, text: str, metadata: dict = None):
        doc = Document(page_content=text, metadata={**(metadata or {}), "ts": datetime.utcnow().isoformat()})
        if self.vectorstore is None:
            self.vectorstore = FAISS.from_documents([doc], self.embeddings)
        else:
            self.vectorstore.add_documents([doc])
        self.vectorstore.save_local(FAISS_PATH)

    def search(self, query: str, k: int = 3) -> list[str]:
        if not self.vectorstore:
            return ["No learnings yet — process more candidates first."]
        return [d.page_content for d in self.vectorstore.similarity_search(query, k=k)]

    def qa_chain(self):
        """LangChain RAG chain over learnings — Groq LLM + FAISS retriever."""
        if not self.vectorstore:
            return None
        prompt = PromptTemplate(
            input_variables=["context","question"],
            template="""You are analyzing autonomous hiring system data.
Use the context from previous learning cycles to answer the question.

Context:
{context}

Question: {question}

Answer concisely based on the data:"""
        )
        return RetrievalQA.from_chain_type(
            llm=get_llm(),
            chain_type="stuff",
            retriever=self.vectorstore.as_retriever(search_kwargs={"k": 4}),
            chain_type_kwargs={"prompt": prompt},
        )


# ── Stats + Insight Generation ───────────────────────────────────

def collect_stats(db_session) -> dict:
    from db.database import Candidate
    from collections import Counter
    candidates = db_session.query(Candidate).all()
    if not candidates: return {}
    scores = [c.final_score or 0 for c in candidates]
    tiers  = Counter(c.tier_slug or "unknown" for c in candidates)
    approaches = []
    for c in candidates:
        ans = (c.answer_1 or "").lower()
        for tech in ["langchain","faiss","rag","selenium","fastapi","pytorch","tensorflow","transformers"]:
            if tech in ans: approaches.append(tech)
    return {
        "total":             len(candidates),
        "avg_score":         round(sum(scores)/len(scores),2),
        "top_score":         max(scores),
        "tier_distribution": dict(tiers),
        "ai_flagged":        sum(1 for c in candidates if (c.ai_penalty or 0) > 0),
        "eliminated":        sum(1 for c in candidates if c.eliminated),
        "top_approaches":    dict(Counter(approaches).most_common(5)),
        "collected_at":      datetime.utcnow().isoformat(),
    }


def generate_insights(stats: dict) -> str:
    """Use Groq (free) to generate human-readable insights."""
    from services.llm_client import chat_with_fallback
    return chat_with_fallback(
        prompt=f"""Analyze this hiring system data and give 3-5 specific insights:

{json.dumps(stats, indent=2)}

Focus on:
- Which answer patterns predict quality candidates
- AI detection patterns
- Score distribution observations
- Recommendations to improve scoring weights

Be specific and data-driven.""",
        system="You are a data analyst reviewing hiring system metrics. Be concise and specific.",
        max_tokens=600,
    )


# ── Main Engine ──────────────────────────────────────────────────

class SelfLearningEngine:
    def __init__(self):
        self.kb    = LearningKnowledgeBase()
        self.count = 0

    def log(self, db_session, candidate_id: int, event_type: str, data: dict):
        from db.database import InteractionLog
        db_session.add(InteractionLog(
            candidate_id=candidate_id,
            event_type=event_type,
            event_data=json.dumps(data, default=str),
        ))
        db_session.commit()
        self.count += 1
        self.maybe_learn(db_session)

    def maybe_learn(self, db_session):
        if self.count == 0 or self.count % LEARNING_TRIGGER != 0: return
        print(f"\n  🧠 Learning triggered at {self.count} candidates...")
        stats    = collect_stats(db_session)
        insights = generate_insights(stats)
        self.kb.add(f"[After {self.count} candidates]\n{insights}", {"trigger": self.count})
        from db.database import Learning
        db_session.add(Learning(trigger_count=self.count, insight=insights, raw_stats=json.dumps(stats)))
        db_session.commit()
        print(f"  Insight: {insights[:150]}...")

    def ask(self, question: str) -> str:
        chain = self.kb.qa_chain()
        if not chain: return "No learnings yet. Process more candidates first."
        return chain.invoke({"query": question}).get("result","Could not answer.")

    def all_insights(self) -> list[str]:
        return self.kb.search("hiring patterns candidate quality insights", k=10)
