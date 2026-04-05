"""core/scorer.py — Component 2: Scoring & Ranking"""
import re, json, time, requests
import numpy as np
import pandas as pd
from typing import Optional

TECH_KEYWORDS = [
    "python","sql","java","c++","javascript","typescript","go","rust",
    "machine learning","deep learning","neural network","cnn","rnn","lstm","transformer",
    "transfer learning","fine-tuning","feature engineering","cross-validation",
    "roc-auc","f1-score","stacking ensemble","random forest","logistic regression","xgboost",
    "gradient boosting","isolation forest","smote",
    "tensorflow","keras","pytorch","tflite","resnet","vgg16","yolo",
    "nlp","tokenization","tf-idf","word embeddings","sentence transformers",
    "semantic similarity","sentiment analysis","langchain","rag","faiss",
    "vector store","embeddings","llm","prompt engineering",
    "pandas","numpy","scikit-learn","matplotlib","scipy",
    "fastapi","django","flask","streamlit","rest api","model deployment","render","docker",
    "postgresql","mongodb","redis","mysql","sqlite","etl","sqlalchemy",
    "git","jupyter","hugging face","kafka","spark","linux","aws","gcp",
]

AI_PHRASES = [
    "i'd be happy to help","i would be happy to","here's a comprehensive overview",
    "in today's rapidly evolving","in today's fast-paced","leverage my skills",
    "harnessing the power of","delve into","it is important to note",
    "with that being said","rest assured","cutting-edge solutions",
    "robust and scalable","seamlessly integrate","transformative impact",
    "innovative solutions","keen eye for detail","go above and beyond",
    "results-driven","dynamic environment","proven track record",
    "i am excited about the opportunity","i am confident that",
    "i am a quick learner","i am well-versed","in the realm of",
    "multifaceted","i am deeply passionate","at the end of the day",
    "without further ado","needless to say","absolutely","certainly",
    "of course","ultimately","as we navigate","in essence",
]

FILLER_PHRASES = [
    "i am a hard worker","team player","good communication skills",
    "fast learner","looking forward to","feel free to contact me",
]

def check_github(url: str) -> dict:
    if not url or pd.isna(url) or str(url).strip() == "":
        return {"score": 0, "reason": "no GitHub link"}
    url = str(url).strip()
    m = re.search(r"github\.com/([a-zA-Z0-9\-_]+)", url)
    if not m or m.group(1).lower() in ["features","topics","explore"]:
        return {"score": 0, "reason": "invalid URL"}
    if any(x in url.lower() for x in ["yourusername","example","placeholder","fake","test-account"]):
        return {"score": 0, "reason": "placeholder URL"}
    username = m.group(1)
    try:
        r = requests.get(f"https://api.github.com/users/{username}", timeout=6,
                         headers={"Accept":"application/vnd.github+json"})
        time.sleep(0.3)
        if r.status_code == 404: return {"score": 0, "reason": f"user '{username}' not found"}
        if r.status_code != 200: return {"score": 5, "reason": f"API error {r.status_code}"}
        d = r.json()
        repos, followers, bio = d.get("public_repos",0), d.get("followers",0), d.get("bio") or ""
        score = (0 if repos==0 else 5 if repos<3 else 10 if repos<10 else 15)
        if followers > 10: score += 3
        elif followers > 2: score += 1
        if bio: score += 2
        return {"score": min(score,20), "reason": f"{repos} repos, {followers} followers"}
    except requests.RequestException as e:
        return {"score": 5, "reason": f"unreachable: {str(e)[:50]}"}

def score_technical(text: str) -> dict:
    if not text or pd.isna(text): return {"score": 0, "found": []}
    tl = str(text).lower()
    found = list(set(k for k in TECH_KEYWORDS if k in tl))
    n = len(found)
    score = 0 if n==0 else (8 if n<=2 else (15 if n<=5 else (20 if n<=10 else 25)))
    return {"score": score, "found": found[:12]}

def score_answer_quality(text: str) -> dict:
    if not text or pd.isna(text): return {"score": 0, "reason": "blank"}
    text = str(text).strip(); words = text.split(); wc = len(words); score = 0; reasons = []
    if wc < 10:    score += 0;  reasons.append(f"too short ({wc}w)")
    elif wc < 30:  score += 5;  reasons.append(f"brief ({wc}w)")
    elif wc < 100: score += 12; reasons.append(f"good ({wc}w)")
    elif wc < 300: score += 18; reasons.append(f"detailed ({wc}w)")
    else:          score += 12; reasons.append(f"very long ({wc}w)")
    patterns = [r"\d+\.?\d*\s*%", r"roc.?auc|f1.?score|accuracy", r"\d+[kK]\+?\s*(images|samples|rows)",
                r"i built|i created|i implemented|i deployed|i trained|i designed",
                r"github\.com", r"\d+\s*(ms|seconds|minutes)\s*(faster|latency|inference)",
                r"(ResNet|BERT|LLaMA|FAISS|LangChain|TFLite|Transformer)"]
    hits = sum(1 for p in patterns if re.search(p, text, re.IGNORECASE))
    if hits >= 3:   score += 7; reasons.append("highly specific")
    elif hits >= 1: score += 3; reasons.append("some specifics")
    else:           reasons.append("vague/generic")
    return {"score": min(score, 25), "reason": " | ".join(reasons)}

def detect_ai(text: str) -> dict:
    if not text or pd.isna(text): return {"penalty": 0, "flags": []}
    tl = str(text).lower(); flags = []
    for p in AI_PHRASES:
        if p in tl: flags.append(f'AI phrase: "{p}"')
    for p in FILLER_PHRASES:
        if p in tl: flags.append(f'filler: "{p}"')
    if re.search(r"\bfirstly\b.*\bsecondly\b.*\bfinally\b", tl, re.DOTALL):
        flags.append("AI structure: Firstly/Secondly/Finally")
    paras = [p.strip() for p in text.split("\n\n") if p.strip()]
    if len(paras) >= 3:
        lens = [len(p.split()) for p in paras]; avg = sum(lens)/len(lens)
        var  = sum((l-avg)**2 for l in lens)/len(lens)
        if var < 20 and avg > 30: flags.append("uniform paragraph lengths (AI)")
    n = len(flags)
    penalty = 0 if n==0 else (5 if n==1 else (12 if n==2 else (20 if n==3 else 30)))
    return {"penalty": penalty, "flags": flags[:6]}

def detect_red_flags(row) -> dict:
    flags = []; penalty = 0
    for col in ["answer_1","answer_2","cover_letter"]:
        val = str(row.get(col,"")).strip() if row.get(col) else ""
        if 0 < len(val.split()) <= 2:
            flags.append(f"one/two-word answer in {col}"); penalty += 5
    if not str(row.get("email","")).strip():
        flags.append("missing email"); penalty += 10
    github = str(row.get("github","")).strip()
    if github and any(x in github.lower() for x in ["example","test","placeholder","yourusername","fake"]):
        flags.append("placeholder GitHub"); penalty += 10
    return {"penalty": min(penalty,20), "flags": flags}

def assign_tier(score: float) -> tuple:
    if score >= 70: return "🟢 Fast-Track", "fast-track"
    if score >= 50: return "🔵 Standard",   "standard"
    if score >= 30: return "🟡 Review",     "review"
    return "🔴 Reject", "reject"

def score_candidate(c: dict, check_github_api: bool = False) -> dict:
    all_text = " ".join(str(c.get(k,"")) for k in ["skills","answer_1","answer_2","cover_letter"])
    tech    = score_technical(all_text)
    quality = score_answer_quality(all_text)
    ai      = detect_ai(all_text)
    rf      = detect_red_flags(c)
    gh      = check_github(c.get("github","")) if check_github_api else {"score":0,"reason":"skipped"}
    final   = max(0.0, min(100.0, float(tech["score"]+quality["score"]+gh["score"]-ai["penalty"]-rf["penalty"])))
    tier, slug = assign_tier(final)
    return {
        "score_technical":      tech["score"],
        "tech_keywords":        tech["found"],
        "score_answer_quality": quality["score"],
        "answer_quality_note":  quality["reason"],
        "score_github":         gh["score"],
        "github_note":          gh["reason"],
        "ai_penalty":           ai["penalty"],
        "ai_flags":             ai["flags"],
        "red_flag_penalty":     rf["penalty"],
        "red_flags":            rf["flags"],
        "final_score":          final,
        "tier":                 tier,
        "tier_slug":            slug,
    }

def score_all(path: str, check_github_api: bool = False) -> pd.DataFrame:
    df = pd.read_json(path) if path.endswith(".json") else pd.read_csv(path)
    df.columns = [c.lower().strip().replace(" ","_") for c in df.columns]
    results = []
    print(f"\n  Scoring {len(df)} candidates...")
    for i, row in df.iterrows():
        s = score_candidate(row.to_dict(), check_github_api)
        results.append(s)
        print(f"  [{i+1:3d}] {str(row.get('name','?'))[:35]:<35} {s['final_score']:5.1f}  {s['tier']}")
    out = pd.concat([df.reset_index(drop=True), pd.DataFrame(results)], axis=1)
    out = out.sort_values("final_score",ascending=False).reset_index(drop=True)
    out.insert(0,"rank",range(1,len(out)+1))
    return out

if __name__ == "__main__":
    import sys
    path = sys.argv[1] if len(sys.argv)>1 else "data/candidates.json"
    df = score_all(path)
    df.to_excel("data/scored_candidates.xlsx",index=False)
    print(f"\nSaved → data/scored_candidates.xlsx")
