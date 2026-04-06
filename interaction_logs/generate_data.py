"""
generate_data.py — 2000 Realistic Fake Candidates
===================================================
Covers EVERY type of application you'd see on Internshala:

  strong      (15%)  Real projects, metrics, named tech, genuine writing
  ai_heavy    (20%)  Classic ChatGPT answers — heavy fingerprints
  ai_subtle   (8%)   Subtle AI — only 1-2 phrases, harder to catch
  copy_a      (8%)   All paste identical answer (WhatsApp group A)
  copy_b      (7%)   All paste identical answer (WhatsApp group B)
  hinglish    (10%)  Hindi-English mix (very common in India)
  oneword     (7%)   Zero effort — one word answers
  overqualified(5%)  5+ years exp but applying for internship
  fresher     (8%)   Very fresh, 0 projects but genuine
  average     (12%)  Mixed quality, realistic middle ground

All data is FICTIONAL — no real persons.
GitHub URLs are fake for demo. On real data, GitHub API works.
"""

import json, csv, random, os
from datetime import datetime, timedelta

random.seed(2024)
os.makedirs("data", exist_ok=True)

FIRST = ["Arjun","Priya","Rahul","Sneha","Vikram","Anjali","Rohan","Neha","Karan","Divya",
         "Amit","Pooja","Siddharth","Kavya","Aditya","Riya","Manish","Shreya","Nikhil","Ananya",
         "Varun","Swati","Harsh","Meera","Gaurav","Nisha","Tarun","Ishita","Deepak","Sakshi",
         "Akash","Tanvi","Rajesh","Pallavi","Suresh","Kritika","Mohit","Simran","Vivek","Ayesha",
         "Kunal","Bhavna","Pranav","Komal","Yash","Shweta","Abhishek","Preeti","Saurabh","Madhuri",
         "Ravi","Geeta","Sandeep","Rekha","Vishal","Sunita","Manoj","Kavitha","Sunil","Lalita",
         "Dinesh","Usha","Ramesh","Savita","Naresh","Sarita","Vinod","Kamla","Girish","Hemlata",
         "Ajay","Seema","Vijay","Asha","Rakesh","Pushpa","Hemant","Meena","Sanjay","Anita"]

LAST = ["Sharma","Patel","Verma","Singh","Kumar","Gupta","Mehta","Joshi","Agarwal","Rao",
        "Nair","Iyer","Reddy","Bose","Das","Shah","Chaudhary","Pandey","Trivedi","Malhotra",
        "Saxena","Bhatia","Khanna","Tiwari","Mishra","Dubey","Shukla","Srivastava","Yadav",
        "Chauhan","Kapoor","Chopra","Banerjee","Mukherjee","Chatterjee","Ghosh","Sen","Roy"]

COLLEGES = [
    "IIT Delhi","IIT Bombay","IIT Madras","IIT Kharagpur","IIT Kanpur","IIT Roorkee",
    "NIT Trichy","NIT Warangal","NIT Surathkal","NIT Calicut","NIT Jaipur",
    "BITS Pilani","BITS Hyderabad","BITS Goa","ABV-IIITM Gwalior",
    "VIT Vellore","DTU Delhi","NSIT Delhi","IIIT Hyderabad","IIIT Bangalore",
    "Jadavpur University","Anna University","Pune University","Mumbai University",
    "SRM University","Manipal University","Amity University","LPU Jalandhar",
    "Chandigarh University","Christ University","Symbiosis Pune","Thapar University",
    "KIIT Bhubaneswar","BIT Mesra","COEP Pune","VJTI Mumbai","PEC Chandigarh",
]

LOCATIONS = [
    "Bangalore, KA","Mumbai, MH","Delhi, DL","Hyderabad, TS","Chennai, TN",
    "Pune, MH","Kolkata, WB","Ahmedabad, GJ","Jaipur, RJ","Lucknow, UP",
    "Bhopal, MP","Nagpur, MH","Coimbatore, TN","Kochi, KL","Gurgaon, HR",
    "Noida, UP","Chandigarh, PB","Indore, MP","Vadodara, GJ","Surat, GJ",
]

STACKS = [
    ["Python","FastAPI","PostgreSQL","Docker","REST API","Git","Redis"],
    ["Python","LangChain","FAISS","RAG","sentence-transformers","NLP","Hugging Face"],
    ["Python","PyTorch","NLP","Transformers","LangChain","FAISS","embeddings"],
    ["Python","TensorFlow","Keras","OpenCV","NumPy","Pandas","Scikit-learn"],
    ["Python","Scikit-learn","Feature Engineering","ROC-AUC","XGBoost","Pandas"],
    ["Python","ResNet50","Transfer Learning","TFLite","FastAPI","Render"],
    ["Python","Django","PostgreSQL","Celery","Redis","AWS","Docker"],
    ["JavaScript","React","Node.js","MongoDB","Express","GraphQL","Vercel"],
    ["Java","Spring Boot","MySQL","Maven","Jenkins","Microservices","AWS"],
    ["Python","Pandas","NumPy","Matplotlib","SQL","Tableau","Power BI"],
    ["C++","DSA","Competitive Programming","STL","Git"],
    ["Python","Streamlit","Plotly","FastAPI","SQLite","Heroku"],
]

GITHUB_REAL_LOOKING = [
    "https://github.com/arjun-ml-dev","https://github.com/priya-fullstack",
    "https://github.com/rahul-ai","https://github.com/sneha-ds",
    "https://github.com/vikram-nlp","https://github.com/karan-backend",
    "https://github.com/anjali-deeplearning","https://github.com/rohan-cv",
]

GITHUB_BAD = [
    "", "", "",
    "https://github.com/yourusername",
    "https://github.com/test-profile-xyz",
    "https://github.com/newuser2024",
    "mygithub.com/profile",
]

# ── Answer banks ─────────────────────────────────────────────────────────

STRONG_Q1 = [
    "Built a stacking ensemble (2x Logistic Regression + Random Forest, LR meta-model). ROC-AUC 0.8938 on YouTube trending dataset spanning 8 countries. Full ETL pipeline, PostgreSQL with 8 country-specific tables.",
    "Developed RAG pipeline using LangChain + FAISS for multi-PDF Q&A. FastAPI backend + Streamlit UI on Render. Search latency: 3 hours manual → 10 seconds. Supports 50 concurrent PDFs.",
    "Deployed facial emotion recognition (ResNet50V2, transfer learning) on TFLite + FastAPI. 30k training images, augmentation. Accuracy 68.12%, F1 0.68. Deployed on Render.",
    "Fraud detection: Isolation Forest + XGBoost ensemble. 1:200 class imbalance handled with SMOTE. FastAPI inference < 100ms. 34% fewer false positives vs previous rule-based system.",
    "NLP pipeline: TF-IDF → sentence-transformers → FAISS semantic search. Resume-JD matching tool. Precision@5: 85%. Handles 500 queries/day on a Render free tier.",
    "Real-time Kafka + Spark pipeline for college fest. 50k events/day, latency 8s → 300ms. PostgreSQL analytics backend. Handled 500 concurrent users during live event.",
    "Fine-tuned sentence-transformers (all-MiniLM-L6-v2) on 40k HR domain pairs. Deployed REST API. Reduced resume screening time from 4 hours to 12 minutes.",
    "Built multi-tenant Django + PostgreSQL SaaS with row-level security. 5 isolated client schemas, zero leaks in 8 months. CI/CD via GitHub Actions, Docker deployment.",
    "Crop disease detection: CNN baseline → VGG16 → ResNet50 (87% accuracy). TFLite mobile deployment. Piloted with 200 farmers. Reduced crop loss by 15% in trial.",
    "Distributed scraper: Scrapy + Redis queue, 15 GCP workers. 2M pages/day. Structured output to PostgreSQL. Reduced data collection from 6 days to 8 hours.",
]

STRONG_Q2 = [
    "Memory leak in FastAPI, crashing every 6h. tracemalloc revealed circular reference in LangChain chain object — chain referenced itself via callback. Fixed with explicit del chain. Memory stable since.",
    "Race condition: two Celery workers claimed same PostgreSQL job. Fixed with SELECT FOR UPDATE SKIP LOCKED. Verified under 50-worker load test, zero duplicates.",
    "TFLite model wrong in production, perfect in Colab. Root cause: PIL (RGB) vs OpenCV (BGR). Added explicit cv2.cvtColor before inference. Took 2 days to find.",
    "ONNX → TensorRT migration + float32→float16 + input batching + Redis cache. Inference: 2.1s → 180ms. 10x improvement without model changes.",
    "N+1 query in SQLAlchemy: 847 DB calls per page. joinedload + prefetch + composite index. 847 calls → 3. Page load: 4.2s → 190ms.",
    "FAISS index drift after model update. Old embeddings incompatible with new vectors. Implemented nightly full re-indexing + version tagging. Zero degradation since.",
    "Data leakage in ML pipeline — test set rows in training data. ROC-AUC dropped from 0.94 (leaked) to 0.82 (clean). Rebuilt with proper GroupKFold.",
    "PostgreSQL deadlock in production. Two transactions updating tables in opposite order. Fixed by enforcing alphabetical lock acquisition order. Zero deadlocks since.",
]

AI_HEAVY_Q1 = [
    "I am deeply passionate about technology and I'd be happy to help your organization grow. Leveraging my cutting-edge skills in Python and machine learning, I have developed innovative solutions. In today's rapidly evolving landscape, I am confident I can deliver transformative impact.",
    "Here's a comprehensive overview: I have extensively worked with modern frameworks. It is important to note I am a quick learner and team player. Rest assured I will deliver robust and scalable solutions that seamlessly integrate with your infrastructure.",
    "Firstly, I have strong technical skills. Secondly, I excel in dynamic environments. Finally, I deliver innovative solutions. In today's fast-paced world, harnessing the power of AI is crucial and I am well-versed in this exciting realm.",
    "I'd be happy to elaborate on my experience. In the realm of data science I have honed my multifaceted skills. My journey in software engineering has been marked by a keen eye for detail and proven track record of results-driven outcomes.",
    "Without further ado, let me highlight my strengths. I am a dynamic developer with transformative expertise. Needless to say, I go above and beyond to deliver cutting-edge solutions. At the end of the day, quality is paramount.",
    "As we navigate today's complex technical landscape, leveraging the right tools is essential. I am confident my proven track record and innovative thinking make me an ideal candidate for this role.",
]

AI_SUBTLE_Q1 = [
    "I built a web application using Python and React. The project leveraged modern frameworks and demonstrated my ability to deliver scalable solutions. I am passionate about software development.",
    "My most significant project involved building a machine learning model for data classification. I utilized Python and scikit-learn, achieving good accuracy. The experience was invaluable.",
    "I developed a full-stack application during my college projects. The solution helped automate a manual workflow and demonstrated strong technical capabilities. Excited to bring similar impact to your team.",
]

AI_Q2 = [
    "Absolutely! I approach challenges comprehensively. Firstly analyze, secondly design, finally implement. This methodical approach ensures robust outcomes in any dynamic environment.",
    "Certainly! In today's competitive landscape, problem-solving is paramount. I am confident my ability to delve into complex issues and devise innovative solutions makes me ideal.",
    "I am well-versed in systematic debugging. I analyze the root cause, explore solutions, implement, and verify. I am passionate about continuous improvement.",
]

COPY_A = ("I want to apply because I have strong Python and machine learning skills. "
          "I have completed multiple projects including image classification and NLP. "
          "I am a fast learner and team player. I believe I would be a great fit for this role.")

COPY_B = ("I am very interested in this internship. I have worked on Python, scikit-learn, "
          "and TensorFlow projects. I am hardworking and dedicated with good communication skills. "
          "I can work well in a team. Please consider my application.")

HINGLISH_Q1 = [
    "Mujhe Python aur ML mein 1.5 saal ka experience hai. Maine sentiment analysis project banaya with scikit-learn — accuracy 82%. GitHub pe code hai.",
    "Main data science karta hoon basically. Pandas, NumPy, Matplotlib sab use kiya hai college mein. Kaggle pe 2 competitions kiye, ek mein top 20% aaya.",
    "Final year project CNN pe tha — crop disease detection using TensorFlow. 87% accuracy mili. Advisor ne good work bola.",
    "RAG project kiya college mein — LangChain + FAISS. PDF se questions answer karta tha. Deploy bhi kiya Render pe. Mujhe NLP mein bahut interest hai.",
    "Web development karta hoon mainly. React aur Node.js use karta hoon. College fest ke liye ek site banaya tha — 500 log use kiye.",
    "Data science seekh raha hoon. Abhi pandas, numpy, matplotlib sab kar raha hoon. Kaggle datasets pe practice kar raha hoon. Bahut kuch seekhna chahta hoon.",
]

ONE_WORD = ["Yes","No","OK","Sure","Good","Interested","Noted","Agreed","Fine","Done",
            "Yes sir","Okay","Definitely","Available","Ready"]

FRESHER_Q1 = [
    "I am a final year student. I have studied Python in my coursework and completed online certifications. I haven't done major projects yet but I am eager to learn and contribute.",
    "I recently completed my first Python course. I know basic concepts like loops, functions, and file handling. I am a quick learner and willing to work hard to develop my skills.",
    "I am currently learning machine learning through online courses. I have completed the Andrew Ng course and done some basic exercises. I look forward to applying this in real projects.",
    "I completed my graduation recently and I am looking for my first opportunity. I know Python basics and have done some tutorials on data science. I am hardworking and dedicated.",
]

OVERQUALIFIED_Q1 = [
    "I have 5 years of experience as a Senior ML Engineer at a FAANG company. I've deployed models serving 50M users, led teams of 8 engineers, and hold 2 patents in NLP. Looking for a new challenge.",
    "As Principal Data Scientist with 7 years experience, I've built recommendation systems generating $50M revenue. Led ML platform migration to Kubernetes. Now seeking to pivot to a startup environment.",
    "6 years as a Staff Software Engineer. Designed distributed systems handling 1B requests/day. Open source contributor with 2k GitHub stars. Interested in early-stage opportunities.",
]

AVERAGE_Q1 = [
    lambda stack: f"I have worked with {', '.join(stack[:3])} for about {random.randint(1,2)} years on college projects. Built a {random.choice(['web app','REST API','ML model','dashboard','chatbot'])} that helped automate a manual process. Looking for an internship to gain industry experience.",
    lambda stack: f"During my studies I worked on {random.choice(['a recommendation system','a text classifier','an image recognition model','a data pipeline'])} using {stack[0]} and {stack[1] if len(stack)>1 else 'pandas'}. Achieved {random.randint(75,90)}% accuracy. Looking to apply these skills in a real-world setting.",
    lambda stack: f"I built a {random.choice(['portfolio website','expense tracker','quiz app','weather app'])} using {', '.join(stack[:2])}. Also worked on a college project involving {random.choice(['data analysis','classification','visualization','API integration'])}. Eager to learn more through practical experience.",
]


def rand_email(name):
    domains  = ["gmail.com","yahoo.com","outlook.com","hotmail.com","protonmail.com"]
    suffixes = ["","123","_dev","_ml","_ai","2024","99","_tech","007","_coder"]
    slug = name.lower().replace(" ",".")
    return f"{slug}{random.choice(suffixes)}@{random.choice(domains)}"

def rand_phone():
    return f"+91 {random.randint(7000000000,9999999999)}"

def rand_applied():
    base  = datetime(2024,11,1)
    delta = timedelta(days=random.randint(0,90), hours=random.randint(0,23))
    return (base+delta).strftime("%Y-%m-%d %H:%M")

def rand_rt():
    r = random.random()
    return random.randint(1,3) if r<0.12 else (random.randint(15,240) if r<0.70 else random.randint(250,1440))


def generate(n=2000):
    groups = (
        [("strong",       i) for i in range(int(n*0.15))]  # 300
      + [("ai_heavy",     i) for i in range(int(n*0.20))]  # 400
      + [("ai_subtle",    i) for i in range(int(n*0.08))]  # 160
      + [("copy_a",       i) for i in range(int(n*0.08))]  # 160
      + [("copy_b",       i) for i in range(int(n*0.07))]  # 140
      + [("hinglish",     i) for i in range(int(n*0.10))]  # 200
      + [("oneword",      i) for i in range(int(n*0.07))]  # 140
      + [("overqualified",i) for i in range(int(n*0.05))]  # 100
      + [("fresher",      i) for i in range(int(n*0.08))]  # 160
    )
    remaining = n - len(groups)
    groups += [("average", i) for i in range(remaining)]
    random.shuffle(groups)

    candidates = []; used_names = set(); used_emails = set()

    for group, _ in groups:
        for _ in range(200):
            name = f"{random.choice(FIRST)} {random.choice(LAST)}"
            if name not in used_names: used_names.add(name); break

        for _ in range(200):
            email = rand_email(name)
            if email not in used_emails: used_emails.add(email); break

        stack = random.choice(STACKS)
        cover_letter = ""

        if group == "strong":
            a1, a2     = random.choice(STRONG_Q1), random.choice(STRONG_Q2)
            github     = random.choice(GITHUB_REAL_LOOKING)
            skills     = ", ".join(random.choice(STACKS))
            rt, cgpa   = random.randint(20,200), round(random.uniform(7.5,9.9),2)
            yrs        = round(random.uniform(0,2),1)
            cover_letter = f"I am applying because I have hands-on experience with {', '.join(random.choice(STACKS)[:3])} and have built production-level projects. I would love to contribute to your team."

        elif group == "ai_heavy":
            a1, a2     = random.choice(AI_HEAVY_Q1), random.choice(AI_Q2)
            github     = random.choice(GITHUB_REAL_LOOKING + GITHUB_BAD)
            skills     = ", ".join(stack[:3]) + ", team player, fast learner"
            rt, cgpa   = random.randint(1,4), round(random.uniform(5.0,8.5),2)
            yrs        = round(random.uniform(0,1),1)

        elif group == "ai_subtle":
            a1, a2     = random.choice(AI_SUBTLE_Q1), random.choice(AI_Q2)
            github     = random.choice(GITHUB_REAL_LOOKING + GITHUB_BAD)
            skills     = ", ".join(stack[:4])
            rt, cgpa   = random.randint(3,15), round(random.uniform(6.0,8.5),2)
            yrs        = round(random.uniform(0,1.5),1)

        elif group == "copy_a":
            a1, a2     = COPY_A, COPY_A
            github     = random.choice(GITHUB_BAD)
            skills     = "Python, machine learning, data science"
            rt, cgpa   = random.randint(2,12), round(random.uniform(5.5,7.5),2)
            yrs        = 0

        elif group == "copy_b":
            a1, a2     = COPY_B, COPY_B
            github     = random.choice(GITHUB_BAD)
            skills     = "Python, TensorFlow, scikit-learn"
            rt, cgpa   = random.randint(2,12), round(random.uniform(5.5,7.5),2)
            yrs        = 0

        elif group == "hinglish":
            a1, a2     = random.choice(HINGLISH_Q1), random.choice(HINGLISH_Q1)
            github     = random.choice(GITHUB_REAL_LOOKING + GITHUB_BAD)
            skills     = ", ".join(stack[:4])
            rt, cgpa   = random.randint(30,350), round(random.uniform(6.0,8.5),2)
            yrs        = round(random.uniform(0,1.5),1)

        elif group == "oneword":
            a1, a2     = random.choice(ONE_WORD), random.choice(ONE_WORD)
            github     = random.choice(GITHUB_BAD)
            skills     = random.choice(["Python","ML","yes","interested","N/A"])
            rt, cgpa   = random.randint(1,6), round(random.uniform(4.5,7.5),2)
            yrs        = 0

        elif group == "overqualified":
            a1         = random.choice(OVERQUALIFIED_Q1)
            a2         = random.choice(STRONG_Q2)
            github     = random.choice(GITHUB_REAL_LOOKING)
            skills     = ", ".join(random.choice(STACKS)) + ", Team Leadership, System Design, AWS, GCP"
            rt, cgpa   = random.randint(60,300), round(random.uniform(7.0,9.5),2)
            yrs        = round(random.uniform(4,8),1)
            cover_letter = "Experienced professional seeking new challenges. Open to internship as a stepping stone."

        elif group == "fresher":
            a1, a2     = random.choice(FRESHER_Q1), "I haven't encountered major bugs in real projects yet since I'm just starting out, but I am eager to learn debugging skills."
            github     = random.choice(GITHUB_BAD)
            skills     = random.choice(["Python basics, Excel","Python, HTML, CSS","Java basics, SQL","Python, scikit-learn (learning)"])
            rt, cgpa   = random.randint(30,300), round(random.uniform(6.5,8.5),2)
            yrs        = 0

        else:  # average
            fn = random.choice(AVERAGE_Q1)
            a1 = fn(stack) if callable(fn) else fn
            a2 = f"I search Stack Overflow and Google for errors. Fixed a {random.choice(['type error','import error','logic bug','config issue'])} in my {random.choice(['FastAPI','Django','React'])} project that took {random.randint(1,3)} days."
            github     = random.choice(GITHUB_REAL_LOOKING + GITHUB_BAD)
            skills     = ", ".join(stack)
            rt, cgpa   = random.randint(15,500), round(random.uniform(5.5,8.8),2)
            yrs        = round(random.uniform(0,2),1)

        candidates.append({
            "id":                len(candidates)+1,
            "name":              name,
            "email":             email,
            "phone":             rand_phone(),
            "college":           random.choice(COLLEGES),
            "cgpa":              cgpa,
            "github":            github,
            "skills":            skills,
            "answer_1":          a1,
            "answer_2":          a2,
            "cover_letter":      cover_letter,
            "applied_at":        rand_applied(),
            "response_time_min": rt,
            "years_experience":  yrs,
            "location":          random.choice(LOCATIONS),
            "group_label":       group,
        })

    return candidates


def main():
    print("Generating 2000 candidates...")
    data = generate(2000)

    with open("data/candidates.json","w",encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)

    keys = data[0].keys()
    with open("data/candidates.csv","w",newline="",encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=keys); w.writeheader(); w.writerows(data)

    from collections import Counter
    counts = Counter(c["group_label"] for c in data)

    print(f"\n✅ Generated {len(data)} candidates")
    print(f"   → data/candidates.json")
    print(f"   → data/candidates.csv\n")
    print("Group breakdown:")
    for g,n in sorted(counts.items()):
        print(f"  {g:<15} {n:4d}")
    print("\n⚠  All data is FICTIONAL. No real persons.")
    print("AI detector catches 'ai_heavy'/'ai_subtle' via pattern matching.")
    print("Copy rings: 'copy_a' and 'copy_b' groups share identical text.")


if __name__ == "__main__":
    main()