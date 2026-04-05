import pandas as pd
import json
import sys
import os

# ================= LOAD DATA =================

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
file_path = os.path.join(BASE_DIR, "backend", "applicants.json")

with open(file_path, "r", encoding="utf-8") as f:
    data = json.load(f)

df = pd.DataFrame(data).fillna("")


# ================= REQUIREMENTS =================

requirements = {}

if len(sys.argv) > 1:
    try:
        requirements = json.loads(sys.argv[1])
    except:
        requirements = {}

required_skills = [s.lower() for s in requirements.get("requiredSkills", [])]
min_exp = requirements.get("minExperience", 0)


# ================= HELPERS =================

AI_PATTERNS = [
    "i'd be happy to help",
    "comprehensive overview",
    "rapidly evolving",
    "in today's world"
]

def clean_text(text):
    return str(text).lower().strip()


# ================= SCORING =================

def score_github(link):
    if not link or "github.com" not in link:
        return -20
    if len(link.split("/")) <= 4:
        return -10
    return 15


def score_answer(ans):
    ans = clean_text(ans)
    score = 0

    if len(ans.split()) <= 2:
        return -15

    if len(ans) > 50:
        score += 10
    else:
        score -= 5

    for pattern in AI_PATTERNS:
        if pattern in ans:
            score -= 20

    if ans in ["yes", "no"]:
        score -= 10

    return score


def calculate_score(row):
    breakdown = {}

    skills = [s.lower() for s in row.get("skills", [])]

    # Skill matching
    skill_match = len(set(skills) & set(required_skills))
    breakdown["skill_match"] = skill_match * 25

    if required_skills:
        missing = len(required_skills) - skill_match
        breakdown["skill_penalty"] = -10 * missing
    else:
        breakdown["skill_penalty"] = 0

    # Experience
    exp = row.get("experience", 0)
    breakdown["experience"] = exp * 10

    if exp < min_exp:
        breakdown["exp_penalty"] = -20
    else:
        breakdown["exp_penalty"] = 0

    # GitHub
    breakdown["github"] = score_github(row.get("github", ""))

    # Answers
    ans_score = 0
    for ans in row.get("answers", {}).values():
        ans_score += score_answer(ans)

    breakdown["answers"] = ans_score

    total = sum(breakdown.values())

    return total, breakdown


# ================= APPLY =================

results = []

for _, row in df.iterrows():
    total, breakdown = calculate_score(row)

    if total >= 80:
        tier = "Fast-Track"
    elif total >= 50:
        tier = "Standard"
    elif total >= 20:
        tier = "Review"
    else:
        tier = "Reject"

    results.append({
        "id": row.get("id"),
        "name": row.get("name"),
        "score": total,
        "tier": tier,
        "breakdown": breakdown
    })


# ================= SORT =================

results = sorted(results, key=lambda x: x["score"], reverse=True)

# ================= OUTPUT =================

print(json.dumps(results))