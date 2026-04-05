"""generate_data.py — Generate 50 dummy candidates"""
import json, csv, random, os
from datetime import datetime, timedelta
random.seed(42)
os.makedirs("data", exist_ok=True)

FIRST = ["Arjun","Priya","Rahul","Sneha","Vikram","Anjali","Rohan","Neha","Karan","Divya",
         "Amit","Pooja","Siddharth","Kavya","Aditya","Riya","Manish","Shreya","Nikhil","Ananya",
         "Varun","Swati","Harsh","Meera","Gaurav","Nisha","Tarun","Ishita","Deepak","Sakshi",
         "Akash","Tanvi","Rajesh","Pallavi","Suresh","Kritika","Mohit","Simran","Vivek","Ayesha",
         "Kunal","Bhavna","Pranav","Komal","Yash","Shweta","Abhishek","Preeti","Saurabh","Madhuri"]
LAST  = ["Sharma","Patel","Verma","Singh","Kumar","Gupta","Mehta","Joshi","Agarwal","Rao",
         "Nair","Iyer","Reddy","Bose","Das","Shah","Chaudhary","Pandey","Trivedi","Malhotra"]
COLLEGES = ["IIT Delhi","IIT Bombay","NIT Trichy","BITS Pilani","VIT Vellore","DTU Delhi",
            "IIIT Hyderabad","ABV-IIITM Gwalior","NIT Warangal","Anna University",
            "Jadavpur University","Pune University","SRM University","Manipal University"]
TECH_STACKS = [
    ["Python","FastAPI","PostgreSQL","Docker","REST API","Git","Redis"],
    ["Python","LangChain","FAISS","RAG","sentence-transformers","Embeddings","NLP"],
    ["Python","PyTorch","NLP","Transformers","LangChain","FAISS","Hugging Face"],
    ["Python","TensorFlow","Keras","OpenCV","NumPy","Pandas","Scikit-learn"],
    ["Python","Scikit-learn","Feature Engineering","ROC-AUC","Stacking Ensembles","Pandas"],
    ["Python","ResNet50","Transfer Learning","TFLite","FastAPI","Model Deployment"],
    ["Python","Sentence Transformers","Semantic Similarity","FAISS","Embeddings"],
    ["JavaScript","React","Node.js","MongoDB","Express","GraphQL","Vercel"],
]
GITHUB_URLS = [
    "https://github.com/arjun-builds","https://github.com/priya-ml-dev",
    "https://github.com/rahul-codes","https://github.com/vikram-ai",
    "https://github.com/sneha-devops","","","",
    "https://github.com/nonexistent-xyz-fake-999","https://github.com/yourusername",
]
STRONG_Q1 = [
    "Built a stacking ensemble (2x LogReg + RandomForest meta-model) on YouTube trending dataset spanning 8 countries. ROC-AUC: 0.89. Full ETL pipeline with PostgreSQL backend storing 8 country-specific tables.",
    "Developed a RAG pipeline using LangChain + FAISS for multi-document Q&A. FastAPI backend, Streamlit UI. Search time went from hours to 10 seconds. Deployed on Render.",
    "Deployed facial emotion recognition (ResNet50V2) on TFLite + FastAPI. Trained on 30k images with augmentation, achieved 68% accuracy. Benchmarked against VGG16 and basic CNN first.",
    "Fine-tuned sentence-transformers on domain-specific pairs for semantic similarity. Used cosine similarity for resume-JD matching. Precision: 85% on held-out set.",
    "Built fraud detection model: Isolation Forest + XGBoost ensemble. Handled 1:200 class imbalance with SMOTE. Deployed via FastAPI, sub-100ms inference time.",
    "Created distributed web scraper using Scrapy + Redis queue. Scales horizontally across 15 workers. Crawling 2M pages/day, structured output to PostgreSQL.",
    "Implemented full NLP pipeline: TF-IDF → Sentence Transformers → FAISS index for semantic search. Used in an internal document retrieval tool with 92% recall@5.",
    "Built a real-time event pipeline with Kafka + Spark for college fest platform. 50k events/day. Latency reduced from 8s to 300ms. PostgreSQL for analytics.",
]
STRONG_Q2 = [
    "Hardest bug: memory leak in FastAPI app. Used tracemalloc to profile — found circular reference in LangChain chain object. Fixed by explicitly closing chain after each request.",
    "Race condition in PostgreSQL: two workers claimed same job. Fixed with SELECT FOR UPDATE to lock rows during processing. Tested under concurrent load with 50 workers.",
    "Reduced TFLite inference from 2.1s to 180ms: switched float32→float16, batched inputs, added Redis prediction cache for repeat queries.",
    "TFLite predictions were wrong in production, fine in Colab. Root cause: PIL vs OpenCV color channel order difference (RGB vs BGR). Added explicit channel conversion.",
    "N+1 query problem in SQLAlchemy — 150 DB calls per request. Used joinedload and added composite indexes. Down to 3 calls per request. Page load: 4s → 200ms.",
    "My sentence-transformer embeddings were drifting over time in prod. Implemented periodic re-indexing of the FAISS store every 24 hours. Problem solved.",
]
AI_Q1 = [
    "I am deeply passionate about technology and I would be happy to contribute. Leveraging my skills in Python and machine learning, I have developed cutting-edge solutions in today's rapidly evolving landscape. I am confident I can deliver transformative impact.",
    "Here's a comprehensive overview: I have worked extensively with modern frameworks. It is important to note I am a quick learner and team player. Rest assured I will deliver robust and scalable solutions that seamlessly integrate with your infrastructure.",
    "Firstly, I have strong Python skills. Secondly, I have experience with machine learning. Finally, I am passionate about innovative solutions. In today's fast-paced environment harnessing the power of AI is crucial and I am well-versed in doing exactly that.",
    "I'd be happy to discuss my experience. In the realm of data science I have honed my multifaceted skill set. My journey in the field of software engineering has been marked by a keen eye for detail and a proven track record of results-driven outcomes.",
    "Without further ado, let me highlight my key strengths. I am a dynamic developer with transformative technology expertise. Needless to say I can go above and beyond to deliver cutting-edge solutions. At the end of the day quality is my priority.",
]
AI_Q2 = [
    "Absolutely! I approach challenges comprehensively. Firstly I analyze requirements, secondly I design the architecture, finally I implement. Certainly this methodical approach ensures robust outcomes in any dynamic environment.",
    "Certainly this is a great question. In today's competitive landscape it is important to note that problem-solving skills are paramount. I am confident that my ability to delve into complex problems makes me an ideal candidate.",
]
HINGLISH_Q1 = [
    "Mujhe Python aur ML mein 1.5 saal ka experience hai. Maine ek sentiment analysis project banaya with scikit-learn. GitHub pe code hai. Accuracy 82% thi.",
    "Main basically data science karta hoon. Pandas, NumPy, Matplotlib sab use kiya hai college projects mein. Kaggle pe 2 competitions submit kiye.",
    "Final year project CNN se crop disease detection tha. 87% accuracy mili. TensorFlow use kiya. Advisor ne bola good work.",
    "RAG project kiya tha college mein. LangChain aur FAISS use kiya. PDF se questions answer karta tha. NLP mein interested hoon.",
]
ONE_WORD = ["Yes","No","OK","Sure","Good","Interested","Noted","Fine","Done","Yes sir"]
COPY_ANS = ("I want to apply because I have strong Python and machine learning skills. "
            "I have worked on multiple projects including image classification and NLP. "
            "I am a fast learner and a team player. I believe I would be a great fit.")

def rand_email(name):
    return f"{name.lower().replace(' ','.')}{random.choice(['','123','_ml','_dev'])}@{random.choice(['gmail.com','outlook.com','yahoo.com'])}"

def rand_phone(): return f"+91 {random.randint(7000000000,9999999999)}"
def rand_applied():
    base = datetime(2024,11,1)
    return (base + timedelta(days=random.randint(0,60), hours=random.randint(0,23))).strftime("%Y-%m-%d %H:%M")
def rand_rt():
    r = random.random()
    return random.randint(1,3) if r<0.15 else (random.randint(15,240) if r<0.70 else random.randint(250,1440))

def generate(n=50):
    candidates, used = [], set()
    groups = ([("strong",i) for i in range(10)] + [("ai",i) for i in range(12)] +
              [("copy",i) for i in range(5)] + [("hinglish",i) for i in range(5)] +
              [("oneword",i) for i in range(5)] + [("average",i) for i in range(13)])
    random.shuffle(groups)
    for group, _ in groups:
        while True:
            name = f"{random.choice(FIRST)} {random.choice(LAST)}"
            if name not in used: used.add(name); break
        stack = random.choice(TECH_STACKS)
        if group == "strong":
            a1,a2,github,skills,rt,cgpa = (random.choice(STRONG_Q1), random.choice(STRONG_Q2),
                random.choice([u for u in GITHUB_URLS if u.startswith("https://github.com/") and "fake" not in u and "you" not in u]),
                ", ".join(random.choice(TECH_STACKS)), random.randint(20,180), round(random.uniform(7.5,9.8),2))
        elif group == "ai":
            a1,a2,github,skills,rt,cgpa = (random.choice(AI_Q1), random.choice(AI_Q2),
                random.choice(GITHUB_URLS), ", ".join(stack[:3])+", team player, fast learner",
                random.randint(1,4), round(random.uniform(5.5,8.5),2))
        elif group == "copy":
            a1,a2,github,skills,rt,cgpa = COPY_ANS,COPY_ANS,"","Python, ML",random.randint(2,10),round(random.uniform(6.0,7.5),2)
        elif group == "hinglish":
            a1,a2,github,skills,rt,cgpa = (random.choice(HINGLISH_Q1),random.choice(HINGLISH_Q1),
                random.choice(GITHUB_URLS),", ".join(stack[:4]),random.randint(30,300),round(random.uniform(6.5,8.5),2))
        elif group == "oneword":
            a1,a2,github,skills,rt,cgpa = random.choice(ONE_WORD),random.choice(ONE_WORD),"",random.choice(["Python","ML","yes"]),random.randint(1,5),round(random.uniform(5.0,7.0),2)
        else:
            a1 = (random.choice(STRONG_Q1) if random.random()>0.5
                  else f"I have worked with {', '.join(stack[:3])} for about {random.randint(1,2)} years in college projects.")
            a2 = f"I usually Google the error and check Stack Overflow. Fixed a {random.choice(['FastAPI','Django','TensorFlow'])} bug once that took 2 days."
            a1,a2,github,skills,rt,cgpa = a1,a2,random.choice(GITHUB_URLS),", ".join(stack),random.randint(15,400),round(random.uniform(6.0,8.5),2)
        candidates.append({"id":len(candidates)+1,"name":name,"email":rand_email(name),"phone":rand_phone(),
            "college":random.choice(COLLEGES),"cgpa":cgpa,"github":github,"skills":skills,"answer_1":a1,
            "answer_2":a2,"applied_at":rand_applied(),"response_time_min":rt,"group_label":group})
    return candidates

def main():
    data = generate(50)
    with open("data/candidates.json","w",encoding="utf-8") as f: json.dump(data,f,indent=2,ensure_ascii=False)
    keys = data[0].keys()
    with open("data/candidates.csv","w",newline="",encoding="utf-8") as f:
        w = csv.DictWriter(f,fieldnames=keys); w.writeheader(); w.writerows(data)
    from collections import Counter
    print(f"\n✅ Generated {len(data)} candidates → data/candidates.json + data/candidates.csv")
    for g,n in sorted(Counter(c["group_label"] for c in data).items()): print(f"  {g:<12} {n}")

if __name__ == "__main__": main()
