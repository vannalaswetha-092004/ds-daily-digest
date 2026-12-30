import os, json, time, smtplib, datetime, requests, urllib.parse
import xml.etree.ElementTree as ET
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

GEMINI_KEY = os.environ["GEMINI_API_KEY"].strip()
GMAIL_USER = os.environ["GMAIL_USER"].strip()
GMAIL_PASS = os.environ["GMAIL_APP_PASSWORD"].replace(" ", "").strip()
QUIZ_BASE_URL = os.environ["QUIZ_BASE_URL"].strip().rstrip("/")

# Paste your Google Form link here for public registrations
REGISTER_FORM_URL = "https://docs.google.com/forms/d/e/1FAIpQLSeL71KmJmNjGmbmlqgbPIvK0Q4cNxTkiiz_ogJece1R3nbT2g/viewform?usp=publish-editor"

# 1. Pick today's day number, topics, level, and scaling quiz counts
START_DATE = datetime.date(2026, 12, 30)
today = datetime.date.today()
day_index = max(0, (today - START_DATE).days)
day_num = day_index + 1

with open("syllabus.json", encoding="utf-8") as f:
    syllabus = json.load(f)

if day_index < len(syllabus):
    today_plan = syllabus[day_index]
    level = today_plan.get("level", "Foundation")
    day_title = f"Day {day_num}: {today_plan['title']}"
    today_topics = today_plan["topics"]
else:
    level = "Pro (Production DS, MLOps & System Design)"
    day_title = f"Day {day_num}: Applied Data Science, MLOps & Case Study"
    today_topics = [
        f"Real-World Data Science System Design & Architecture (Module {day_num})",
        f"Model Deployment, Monitoring & Data Drift Handling (Module {day_num})",
        f"End-to-End Business Case Study & Interview Thinking (Module {day_num})"
    ]

prev_topics = []
for prev in syllabus[:min(day_index, len(syllabus))]:
    prev_topics.extend(prev["topics"])

if day_num <= 15:
    total_q, today_q, rev_q = (15, 15, 0) if day_num == 1 else (15, 10, 5)
elif day_num <= 30:
    total_q, today_q, rev_q = (18, 12, 6)
else:
    total_q, today_q, rev_q = (20, 13, 7)

# 2. Fetch past 24 hours Data Science & AI news
rss_url = "https://news.google.com/rss/search?q=(Data+Science+OR+Machine+Learning+OR+AI)+when:1d&hl=en-IN&gl=IN&ceid=IN:en"
rss_resp = requests.get(rss_url, timeout=15)
root = ET.fromstring(rss_resp.content)
news_items = []
for item in root.findall("./channel/item")[:5]:
    news_items.append(f"- {item.find('title').text} ({item.find('link').text})")
news_text = "\n".join(news_items)

# 3. Generate detailed lessons + precautions + mini-project + scaling quiz
prompt = f"""
You are a patient, world-class Data Analytics & Data Science mentor teaching a B.Tech student who has ZERO practical experience.
Explain concepts like teaching an absolute beginner first (simple analogies, zero jargon without explaining it), and then gradually build up to professional industry thinking.

Today's Session: {day_title}
Current Level: {level}
Today's 3 Topics:
1. {today_topics[0]}
2. {today_topics[1]}
3. {today_topics[2]}

Past Topics Learned So Far (for cumulative revision):
{json.dumps(prev_topics[-18:])}

Past 24 Hours Raw News Headlines:
{news_text}

Return ONLY valid JSON with this exact structure:
{{
  "news_summary": [
    {{"title": "Short headline", "takeaway": "2-line crisp takeaway", "link": "url"}}
  ],
  "beginner_precautions": [
    "Practical precaution 1 for someone with zero hands-on experience on today's topics",
    "Practical precaution 2 (common beginner trap to avoid)",
    "How to think/manage this in a real company project"
  ],
  "mini_project": {{
    "title": "Small, practical hands-on mini-project title based on today's topics",
    "goal": "What you will build in 20-30 minutes",
    "steps": ["Step 1", "Step 2", "Step 3"]
  }},
  "lessons": [
    {{
      "topic": "Topic name",
      "intuition": "Explain from absolute scratch using a simple everyday analogy first, then build up to how Data Analysts/Scientists use it (HTML allowed: <p>, <ul>, <li>, <b>)",
      "illustration_svg": "A clean, simple, well-labeled inline <svg viewBox='0 0 640 220' xmlns='http://www.w3.org/2000/svg'>...</svg> diagram visually illustrating this concept. Use readable 12-14px text and soft colors (#eff6ff, #2563eb, #1e293b).",
      "when_to_use": "Exact real-world project use cases: where it works best and when NOT to use it (HTML allowed)",
      "code_example": "Clean, heavily commented beginner-friendly Python, SQL, or Excel formula example demonstrating this concept",
      "youtube_recommendation": {{
        "title": "Recommended YouTube video title/topic",
        "channel": "Trusted channel (e.g., Alex The Analyst, StatQuest, Luke Barousse, 3Blue1Brown, Corey Schafer)",
        "search_query": "Exact YouTube search query to find this video"
      }},
      "key_takeaways": ["Takeaway 1", "Takeaway 2", "Takeaway 3"]
    }}
  ],
  "quiz": [
    {{
      "tag": "Today's Topic / Past Revision / Code Challenge",
      "skill": "Short skill name (e.g., Data Basics, Excel, SQL, Python, NumPy, Pandas, EDA, Statistics, ML, Deep Learning)",
      "question": "Clear conceptual, scenario, or code question",
      "code": "Optional short Python/SQL snippet if it's a code question, else empty string ''",
      "options": ["Option A", "Option B", "Option C", "Option D"],
      "answer_index": 0,
      "explanation": "Clear 2-3 line explanation of why this option is correct"
    }}
  ]
}}

Strict Rules:
- "lessons" MUST have 3 detailed objects (one for each of today's 3 topics).
- "quiz" MUST have EXACTLY {total_q} questions total:
  - First {today_q} questions MUST be from today's 3 topics (tag them "Today's Topic" or "Code Challenge").
  - Remaining {rev_q} questions MUST revise the Past Topics Learned So Far (tag them "Past Revision").
  - Include at least 4 code/query questions where appropriate for the level.
- "news_summary" MUST have 4 items from the headlines above.
"""

models = ["gemini-2.5-flash", "gemini-2.5-flash-lite", "gemini-2.0-flash"]
payload = {
    "contents": [{"parts": [{"text": prompt}]}],
    "generationConfig": {
        "responseMimeType": "application/json",
        "maxOutputTokens": 16384
    }
}

res = None
for model in models:
    api_url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={GEMINI_KEY}"
    for attempt in range(3):
        r = requests.post(api_url, json=payload, timeout=90).json()
        if "candidates" in r:
            res = r
            print(f"Success using {model} (attempt {attempt + 1})")
            break
        print(f"{model} attempt {attempt + 1} failed:", r.get("error", {}).get("message", r))
        time.sleep(5)
    if res:
        break

if not res:
    raise Exception("All Gemini models failed - check logs above")

content = json.loads(res["candidates"][0]["content"]["parts"][0]["text"])

for lesson in content.get("lessons", []):
    yt = lesson.get("youtube_recommendation", {})
    q = urllib.parse.quote_plus(yt.get("search_query", lesson["topic"] + " explained simply"))
    yt["url"] = f"https://www.youtube.com/results?search_query={q}"

# Curated Top MNC Certifications & Forage Virtual Internships (High-Value Only)
career_data = {
    "mnc_certs": [
        {"name": "Google Data Analytics Professional Certificate", "org": "Google (Coursera)", "best_for": "Data Analyst Foundations (SQL, Spreadsheets, R, Tableau)", "url": "https://www.coursera.org/professional-certificates/google-data-analytics"},
        {"name": "Microsoft Certified: Power BI Data Analyst Associate (PL-300)", "org": "Microsoft", "best_for": "Industry-recognized BI & Dashboarding credential", "url": "https://learn.microsoft.com/en-us/credentials/certifications/data-analyst-associate/"},
        {"name": "IBM Data Science Professional Certificate", "org": "IBM (Coursera)", "best_for": "Python, SQL, Data Visualization & Intro to ML", "url": "https://www.coursera.org/professional-certificates/ibm-data-science"},
        {"name": "AWS Certified Machine Learning - Specialty / AI Practitioner", "org": "Amazon Web Services", "best_for": "Cloud ML & Production Deployment", "url": "https://aws.amazon.com/certification/"}
    ],
    "forage_sims": [
        {"name": "Data Visualisation: Empowering Business with Effective Insights", "org": "Tata Group (Forage)", "duration": "3–4 Hours (Free)", "url": "https://www.theforage.com/simulations/tata/data-visualisation-p5xo"},
        {"name": "Power BI Job Simulation", "org": "PwC Switzerland (Forage)", "duration": "3–4 Hours (Free)", "url": "https://www.theforage.com/simulations/pwc-ch/power-bi-cqxg"},
        {"name": "Data Science Job Simulation", "org": "BCG X (Forage)", "duration": "4–5 Hours (Free)", "url": "https://www.theforage.com/simulations/bcg/data-science-ccxo"},
        {"name": "Data Analytics and Visualization Job Simulation", "org": "Accenture North America (Forage)", "duration": "3–4 Hours (Free)", "url": "https://www.theforage.com/simulations/accenture-nam/data-analytics-mmlb"}
    ]
}

safe_json = json.dumps({
    "day_title": day_title,
    "level": level,
    "date": str(today),
    "total_q": total_q,
    "register_url": REGISTER_FORM_URL,
    "career": career_data,
    **content
}).replace("</", "<\\/")

# 4. Build Interactive Website Portal (Lessons + Precautions + Quiz + Dashboard + Career)
portal_html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{day_title} - DS Daily Portal</title>
<style>
  :root {{ --primary: #2563eb; --bg: #f8fafc; --card: #ffffff; --text: #0f172a; --muted: #475569; }}
  * {{ box-sizing: border-box; }}
  body {{ font-family: system-ui, -apple-system, sans-serif; background: var(--bg); color: var(--text); margin: 0; padding: 16px; line-height: 1.65; }}
  .container {{ max-width: 900px; margin: 0 auto; }}
  header {{ background: linear-gradient(135deg, #1d4ed8, #2563eb); color: #fff; padding: 22px; border-radius: 12px; margin-bottom: 18px; display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 14px; }}
  header h1 {{ margin: 0 0 6px; font-size: 1.4rem; }}
  header p {{ margin: 0; opacity: 0.92; font-size: 0.9rem; }}
  .reg-btn {{ background: #fff; color: #1d4ed8; padding: 10px 16px; border-radius: 8px; text-decoration: none; font-weight: 700; font-size: 0.9rem; white-space: nowrap; }}
  .tabs {{ display: flex; gap: 8px; flex-wrap: wrap; margin-bottom: 16px; }}
  .tab-btn {{ padding: 10px 14px; border: 1px solid #cbd5e1; background: #fff; border-radius: 8px; cursor: pointer; font-weight: 600; color: var(--muted); }}
  .tab-btn.active {{ background: var(--primary); color: #fff; border-color: var(--primary); }}
  .card {{ background: var(--card); padding: 24px; border-radius: 12px; box-shadow: 0 2px 10px rgba(0,0,0,0.06); margin-bottom: 16px; }}
  h2 {{ margin-top: 0; color: #1e293b; font-size: 1.3rem; }}
  h3 {{ color: var(--primary); font-size: 1.04rem; margin-top: 20px; }}
  .svg-box {{ background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 10px; padding: 12px; margin: 14px 0; text-align: center; overflow-x: auto; }}
  .svg-box svg {{ max-width: 100%; height: auto; }}
  .yt-box {{ display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 12px; background: #fef2f2; border: 1px solid #fecaca; padding: 14px 16px; border-radius: 10px; margin: 16px 0; }}
  .yt-btn {{ display: inline-block; padding: 9px 16px; background: #dc2626; color: #fff; text-decoration: none; border-radius: 6px; font-weight: 700; font-size: 0.9rem; }}
  .warn-box {{ background: #fffbeb; border: 1px solid #fde68a; padding: 16px; border-radius: 10px; margin-bottom: 16px; }}
  .proj-box {{ background: #f0fdf4; border: 1px solid #bbf7d0; padding: 16px; border-radius: 10px; }}
  .cert-card {{ border: 1px solid #e2e8f0; border-radius: 10px; padding: 14px 16px; margin-bottom: 12px; display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 10px; }}
  .cert-link {{ padding: 8px 14px; background: var(--primary); color: #fff; text-decoration: none; border-radius: 6px; font-weight: 600; font-size: 0.85rem; }}
  pre {{ background: #0f172a; color: #e2e8f0; padding: 14px; border-radius: 8px; overflow-x: auto; font-size: 0.88rem; }}
  .badge {{ display: inline-block; padding: 3px 10px; border-radius: 99px; font-size: 0.78rem; font-weight: 700; background: #dbeafe; color: #1d4ed8; margin-bottom: 8px; }}
  .timer-bar {{ display: flex; justify-content: space-between; align-items: center; background: #eff6ff; padding: 10px 14px; border-radius: 8px; margin-bottom: 14px; font-weight: 700; }}
  .timer-danger {{ background: #fee2e2; color: #b91c1c; }}
  .opt-btn {{ display: block; width: 100%; text-align: left; padding: 12px 14px; margin: 8px 0; border: 2px solid #e2e8f0; border-radius: 8px; background: #fff; cursor: pointer; font-size: 0.96rem; }}
  .opt-btn:hover:not(:disabled) {{ border-color: var(--primary); background: #f8fafc; }}
  .opt-btn.correct {{ background: #dcfce7; border-color: #16a34a; color: #14532d; }}
  .opt-btn.wrong {{ background: #fee2e2; border-color: #dc2626; color: #7f1d1d; }}
  .exp-box {{ background: #f1f5f9; padding: 12px 14px; border-left: 4px solid var(--primary); border-radius: 6px; margin-top: 12px; display: none; }}
  .action-btn {{ margin-top: 14px; padding: 11px 20px; background: var(--primary); color: #fff; border: none; border-radius: 8px; font-weight: 700; cursor: pointer; font-size: 0.95rem; }}
  .hidden {{ display: none; }}
  .stat-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); gap: 12px; margin-bottom: 20px; }}
  .stat-card {{ background: #eff6ff; padding: 16px; border-radius: 10px; text-align: center; border: 1px solid #bfdbfe; }}
  .stat-num {{ font-size: 1.6rem; font-weight: 800; color: var(--primary); }}
  .skill-row {{ margin-bottom: 12px; }}
  .skill-head {{ display: flex; justify-content: space-between; font-size: 0.9rem; font-weight: 600; margin-bottom: 4px; }}
  .bar-bg {{ background: #e2e8f0; height: 10px; border-radius: 99px; overflow: hidden; }}
  .bar-fill {{ height: 100%; border-radius: 99px; }}
  .strong {{ background: #16a34a; }}
  .mid {{ background: #f59e0b; }}
  .weak {{ background: #dc2626; }}
  table {{ width: 100%; border-collapse: collapse; margin-top: 10px; font-size: 0.9rem; }}
  th, td {{ text-align: left; padding: 8px 10px; border-bottom: 1px solid #e2e8f0; }}
</style>
</head>
<body>
<div class="container">
  <header>
    <div>
      <h1 id="page-title"></h1>
      <p id="page-sub"></p>
    </div>
    <a id="reg-link" class="reg-btn" target="_blank" rel="noopener">Register for Daily 5 AM Course</a>
  </header>
  <div class="tabs" id="tabs"></div>
  <div id="lesson-view" class="card"></div>
  <div id="practice-view" class="card hidden"></div>
  <div id="quiz-view" class="card hidden"></div>
  <div id="dash-view" class="card hidden"></div>
  <div id="career-view" class="card hidden"></div>
</div>
<script>
const DATA = {safe_json};
document.getElementById("page-title").textContent = DATA.day_title + " (" + DATA.date + ")";
document.getElementById("page-sub").textContent = DATA.level + " • 3 Topics • Mini-Project • " + DATA.quiz.length + "-Min Timed Quiz";
document.getElementById("reg-link").href = DATA.register_url;

const tabsEl = document.getElementById("tabs");
const lessonView = document.getElementById("lesson-view");
const practiceView = document.getElementById("practice-view");
const quizView = document.getElementById("quiz-view");
const dashView = document.getElementById("dash-view");
const careerView = document.getElementById("career-view");

DATA.lessons.forEach((l, i) => {{
  const b = document.createElement("button");
  b.className = "tab-btn" + (i === 0 ? " active" : "");
  b.textContent = "Topic " + (i + 1);
  b.onclick = () => showLesson(i, b);
  tabsEl.appendChild(b);
}});

const pracTab = document.createElement("button");
pracTab.className = "tab-btn";
pracTab.textContent = "Precautions & Project";
pracTab.onclick = () => showPractice(pracTab);
tabsEl.appendChild(pracTab);

const quizTab = document.createElement("button");
quizTab.className = "tab-btn";
quizTab.textContent = "Timed Quiz (" + DATA.quiz.length + " Qs)";
quizTab.onclick = () => showQuizIntro(quizTab);
tabsEl.appendChild(quizTab);

const dashTab = document.createElement("button");
dashTab.className = "tab-btn";
dashTab.textContent = "My Dashboard";
dashTab.onclick = () => showDashboard(dashTab);
tabsEl.appendChild(dashTab);

const careerTab = document.createElement("button");
careerTab.className = "tab-btn";
careerTab.textContent = "Career & Certs";
careerTab.onclick = () => showCareer(careerTab);
tabsEl.appendChild(careerTab);

function setActive(btn) {{
  document.querySelectorAll(".tab-btn").forEach(x => x.classList.remove("active"));
  btn.classList.add("active");
}}

function hideAll() {{
  clearInterval(timerId);
  [lessonView, practiceView, quizView, dashView, careerView].forEach(v => v.classList.add("hidden"));
}}

function escapeHtml(s) {{
  return s.replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;");
}}

function showCareer(btn) {{
  hideAll();
  if (btn) setActive(btn);
  careerView.classList.remove("hidden");
  const certs = DATA.career.mnc_certs.map(c => `
    <div class="cert-card">
      <div><strong>${{c.name}}</strong><br><span style="font-size:0.86rem;color:#475569;">${{c.org}} &bull; ${{c.best_for}}</span></div>
      <a class="cert-link" href="${{c.url}}" target="_blank" rel="noopener">Explore &rarr;</a>
    </div>`).join("");
  const sims = DATA.career.forage_sims.map(s => `
    <div class="cert-card">
      <div><strong>${{s.name}}</strong><br><span style="font-size:0.86rem;color:#475569;">${{s.org}} &bull; ${{s.duration}}</span></div>
      <a class="cert-link" style="background:#0f766e;" href="${{s.url}}" target="_blank" rel="noopener">Start Simulation &rarr;</a>
    </div>`).join("");
  careerView.innerHTML = `
    <h2>Recommended MNC Certifications & Virtual Internships</h2>
    <p style="color:#475569;">Quality beats quantity. Skip random certificates—focus only on globally recognized MNC credentials and short 3–4 hour virtual job simulations that strengthen your resume.</p>
    <h3>Top MNC Certifications (Optional & Resume-Worthy)</h3>
    ${{certs}}
    <h3>Forage Virtual Job Simulations (3–4 Hours, Free)</h3>
    ${{sims}}
  `;
}}

function getStats() {{
  try {{ return JSON.parse(localStorage.getItem("ds_portal_stats_v1")) || {{ history: [], skills: {{}} }}; }}
  catch {{ return {{ history: [], skills: {{}} }}; }}
}}

function saveAttempt(scoreVal, totalVal, sessionSkills) {{
  const stats = getStats();
  stats.history.unshift({{ date: DATA.date, day: DATA.day_title, score: scoreVal, total: totalVal, pct: Math.round((scoreVal / totalVal) * 100) }});
  Object.keys(sessionSkills).forEach(sk => {{
    if (!stats.skills[sk]) stats.skills[sk] = {{ correct: 0, total: 0 }};
    stats.skills[sk].correct += sessionSkills[sk].correct;
    stats.skills[sk].total += sessionSkills[sk].total;
  }});
  localStorage.setItem("ds_portal_stats_v1", JSON.stringify(stats));
}}

function showDashboard(btn) {{
  hideAll();
  if (btn) setActive(btn);
  dashView.classList.remove("hidden");
  const stats = getStats();
  const totalSessions = stats.history.length;
  const totalQs = stats.history.reduce((a, h) => a + h.total, 0);
  const totalCorrect = stats.history.reduce((a, h) => a + h.score, 0);
  const avgPct = totalQs ? Math.round((totalCorrect / totalQs) * 100) : 0;
  const skillEntries = Object.entries(stats.skills).map(([name, s]) => ({{ name, correct: s.correct, total: s.total, pct: Math.round((s.correct / s.total) * 100) }})).sort((a, b) => a.pct - b.pct);
  const weakSkills = skillEntries.filter(s => s.pct < 60);
  const strongSkills = skillEntries.filter(s => s.pct >= 75);
  const skillBars = skillEntries.length ? skillEntries.map(s => {{
    const cls = s.pct >= 75 ? "strong" : (s.pct >= 60 ? "mid" : "weak");
    return `<div class="skill-row"><div class="skill-head"><span>${{s.name}}</span><span>${{s.pct}}% (${{s.correct}}/${{s.total}})</span></div><div class="bar-bg"><div class="bar-fill ${{cls}}" style="width:${{s.pct}}%"></div></div></div>`;
  }}).join("") : "<p>Complete your first timed quiz to see your skill breakdown here!</p>";
  const histRows = stats.history.slice(0, 10).map(h => `<tr><td>${{h.date}}</td><td>${{h.day}}</td><td><strong>${{h.score}}/${{h.total}}</strong> (${{h.pct}}%)</td></tr>`).join("");
  dashView.innerHTML = `
    <h2>My Learning & Grip Dashboard</h2>
    <div class="stat-grid">
      <div class="stat-card"><div class="stat-num">${{totalSessions}}</div><div>Quizzes Completed</div></div>
      <div class="stat-card"><div class="stat-num">${{avgPct}}%</div><div>Overall Grip</div></div>
      <div class="stat-card"><div class="stat-num">${{totalQs}}</div><div>Questions Solved</div></div>
    </div>
    <h3>Strengths & Weaknesses</h3>
    <p><strong>Strong Areas (75%+):</strong> ${{strongSkills.length ? strongSkills.map(s => s.name).join(", ") : "Keep practicing!"}}</p>
    <p><strong>Needs Revision (&lt;60%):</strong> ${{weakSkills.length ? weakSkills.map(s => s.name).join(", ") : "No weak areas yet!"}}</p>
    <div style="margin-top:14px;">${{skillBars}}</div>
    <h3>Recent Quiz History</h3>
    ${{histRows ? `<table><tr><th>Date</th><th>Session</th><th>Score</th></tr>${{histRows}}</table>` : "<p>No attempts recorded yet.</p>"}}
    <div style="margin-top:18px; display:flex; gap:10px; flex-wrap:wrap;">
      <button class="action-btn" onclick="exportStats()">Export Progress (JSON)</button>
      <button class="action-btn" style="background:#64748b;" onclick="if(confirm('Reset all dashboard stats?')){{localStorage.removeItem('ds_portal_stats_v1'); showDashboard();}}">Reset Stats</button>
    </div>`;
}}

function exportStats() {{
  const blob = new Blob([localStorage.getItem("ds_portal_stats_v1") || "{{}}"], {{ type: "application/json" }});
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = "ds_learning_progress.json";
  a.click();
}}

function showLesson(idx, btn) {{
  hideAll();
  if (btn) setActive(btn);
  lessonView.classList.remove("hidden");
  const l = DATA.lessons[idx];
  const yt = l.youtube_recommendation || {{}};
  const nextIdx = idx + 1;
  const nextLabel = idx < DATA.lessons.length - 1 ? `Next: Topic ${{idx+2}} &rarr;` : `Next: Precautions & Mini-Project &rarr;`;
  lessonView.innerHTML = `
    <span class="badge">Topic ${{idx+1}} of ${{DATA.lessons.length}}</span>
    <h2>${{l.topic}}</h2>
    <h3>Concept & Intuition (From Scratch)</h3>
    <div>${{l.intuition}}</div>
    ${{l.illustration_svg ? `<h3>Visual Illustration</h3><div class="svg-box">${{l.illustration_svg}}</div>` : ""}}
    <h3>When to Use What (Real-World Use Cases)</h3>
    <div>${{l.when_to_use}}</div>
    <h3>Code / Example in Practice</h3>
    <pre><code>${{escapeHtml(l.code_example)}}</code></pre>
    ${{yt.url ? `<div class="yt-box"><div><strong>Recommended Video:</strong> ${{yt.title || l.topic}}<br><span style="font-size:0.85rem;color:#64748b;">Channel: ${{yt.channel || "Top Data Educators"}}</span></div><a class="yt-btn" href="${{yt.url}}" target="_blank" rel="noopener">Watch on YouTube &rarr;</a></div>` : ""}}
    <h3>Key Takeaways</h3>
    <ul>${{l.key_takeaways.map(t => `<li>${{t}}</li>`).join("")}}</ul>
    <button class="action-btn" onclick="document.querySelectorAll('.tab-btn')[${{nextIdx}}].click()">${{nextLabel}}</button>`;
}}

function showPractice(btn) {{
  hideAll();
  if (btn) setActive(btn);
  practiceView.classList.remove("hidden");
  const mp = DATA.mini_project || {{}};
  practiceView.innerHTML = `
    <h2>Zero-Experience Guide & Mini-Project</h2>
    <div class="warn-box"><h3 style="margin-top:0;color:#b45309;">Precautions for Beginners (Zero Practical Experience)</h3><ul>${{(DATA.beginner_precautions || []).map(p => `<li>${{p}}</li>`).join("")}}</ul></div>
    <div class="proj-box"><h3 style="margin-top:0;color:#15803d;">Today's Hands-On Mini-Project: ${{mp.title || ""}}</h3><p><strong>Goal:</strong> ${{mp.goal || ""}}</p><ol>${{(mp.steps || []).map(s => `<li>${{s}}</li>`).join("")}}</ol></div>
    <button class="action-btn" onclick="document.querySelectorAll('.tab-btn')[${{DATA.lessons.length + 1}}].click()">Start Timed Quiz &rarr;</button>`;
}}

let qIdx = 0, score = 0, timeLeft = 60, timerId = null, answered = false, sessionSkills = {{}};

function showQuizIntro(btn) {{
  hideAll();
  if (btn) setActive(btn);
  quizView.classList.remove("hidden");
  quizView.innerHTML = `
    <h2>Cumulative Timed Quiz (${{DATA.quiz.length}} Questions / ${{DATA.quiz.length}} Minutes)</h2>
    <p>Covers today's 3 topics plus spaced-repetition revision from past days. Your results automatically update your Dashboard.</p>
    <p><strong>Timer:</strong> 60 seconds per question.</p>
    <button class="action-btn" onclick="startQuiz()">Start Quiz Now</button>`;
}}

function startQuiz() {{ qIdx = 0; score = 0; sessionSkills = {{}}; renderQuestion(); }}

function renderQuestion() {{
  clearInterval(timerId);
  if (qIdx >= DATA.quiz.length) {{
    saveAttempt(score, DATA.quiz.length, sessionSkills);
    quizView.innerHTML = `
      <h2>Quiz Complete!</h2>
      <p style="font-size:1.3rem;font-weight:700;">Your Score: ${{score}} / ${{DATA.quiz.length}} (${{Math.round(score/DATA.quiz.length*100)}}%)</p>
      <p>Your progress and skill strengths have been saved to your Dashboard.</p>
      <button class="action-btn" onclick="document.querySelectorAll('.tab-btn')[${{DATA.lessons.length + 2}}].click()">View My Dashboard &rarr;</button>
      <button class="action-btn" style="background:#64748b;margin-left:8px;" onclick="startQuiz()">Retake Quiz</button>`;
    return;
  }}
  answered = false; timeLeft = 60;
  const q = DATA.quiz[qIdx];
  quizView.innerHTML = `
    <div id="tbar" class="timer-bar"><span>Question ${{qIdx+1}} / ${{DATA.quiz.length}}</span><span id="tval">Time Left: 60s</span></div>
    <span class="badge">${{q.tag}} &bull; ${{q.skill || "General"}}</span>
    <h3>${{q.question}}</h3>
    ${{q.code ? `<pre><code>${{escapeHtml(q.code)}}</code></pre>` : ""}}
    <div id="opts">${{q.options.map((o, i) => `<button class="opt-btn" onclick="selectOpt(${{i}})">${{o}}</button>`).join("")}}</div>
    <div id="exp" class="exp-box"></div>
    <button id="next-q" class="action-btn hidden" onclick="qIdx++; renderQuestion();">${{qIdx === DATA.quiz.length - 1 ? "Finish & View Score" : "Next Question &rarr;"}}</button>`;
  timerId = setInterval(() => {{
    timeLeft--;
    const tv = document.getElementById("tval"), tb = document.getElementById("tbar");
    if (tv) tv.textContent = "Time Left: " + timeLeft + "s";
    if (timeLeft <= 10 && tb) tb.classList.add("timer-danger");
    if (timeLeft <= 0) {{ clearInterval(timerId); selectOpt(-1); }}
  }}, 1000);
}}

function selectOpt(chosen) {{
  if (answered) return;
  answered = true; clearInterval(timerId);
  const q = DATA.quiz[qIdx], sk = q.skill || "General";
  if (!sessionSkills[sk]) sessionSkills[sk] = {{ correct: 0, total: 0 }};
  sessionSkills[sk].total++;
  document.querySelectorAll(".opt-btn").forEach((b, i) => {{
    b.disabled = true;
    if (i === q.answer_index) b.classList.add("correct");
    else if (i === chosen) b.classList.add("wrong");
  }});
  if (chosen === q.answer_index) {{ score++; sessionSkills[sk].correct++; }}
  const exp = document.getElementById("exp");
  exp.style.display = "block";
  exp.innerHTML = (chosen === -1 ? "<strong>Time's up!</strong> " : "") + q.explanation;
  document.getElementById("next-q").classList.remove("hidden");
}}

showLesson(0);
</script>
</body>
</html>
"""

# Save both as main index.html AND as a permanent day-wise page (e.g., day-1.html)
os.makedirs("docs", exist_ok=True)
with open("docs/index.html", "w", encoding="utf-8") as f:
    f.write(portal_html)
with open(f"docs/day-{day_num}.html", "w", encoding="utf-8") as f:
    f.write(portal_html)

# 5. Send Morning Email (Supports multiple registered subscribers via SUBSCRIBERS_JSON secret)
topics_li = "".join(f"<li>{t}</li>" for t in today_topics)
news_html = "".join(f"<li><b><a href='{n['link']}'>{n['title']}</a></b><br>{n['takeaway']}</li>" for n in content["news_summary"])

raw_subs = os.environ.get("SUBSCRIBERS_JSON", "").strip()
subscribers = json.loads(raw_subs) if raw_subs else [{"email": GMAIL_USER, "start_date": str(START_DATE)}]

with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
    server.login(GMAIL_USER, GMAIL_PASS)
    for sub in subscribers:
        sub_email = sub["email"].strip()
        sub_start = datetime.date.fromisoformat(sub["start_date"])
        if today < sub_start:
            continue  # Registered today -> starts tomorrow!
        sub_day = (today - sub_start).days + 1
        target_file = f"day-{sub_day}.html" if os.path.exists(f"docs/day-{sub_day}.html") else "index.html"
        portal_link = f"{QUIZ_BASE_URL}/{target_file}"

        email_html = f"""
        <div style="font-family:sans-serif; max-width:620px; margin:0 auto; color:#0f172a; line-height:1.6;">
          <h2 style="color:#2563eb;">Your Day {sub_day} Learning Portal ({today})</h2>
          <p>Good morning! Today's Data Analytics & Data Science portal is live with <b>3 topics</b>, <b>visual diagrams</b>, <b>beginner precautions & mini-project</b>, <b>MNC certifications</b>, and a <b>timed quiz</b>.</p>
          <div style="margin:22px 0; text-align:center;">
            <a href="{portal_link}" style="display:inline-block; padding:14px 26px; background:#2563eb; color:#fff; text-decoration:none; border-radius:8px; font-weight:bold; font-size:16px;">
              Open Day {sub_day} Portal & Quiz
            </a>
          </div>
          <hr style="border:none; border-top:1px solid #e2e8f0; margin:20px 0;">
          <h3>Past 24 Hours Data Science & AI News</h3>
          <ul>{news_html}</ul>
        </div>
        """
        msg = MIMEMultipart("alternative")
        msg["Subject"] = f"DS Daily Portal - Day {sub_day} ({today})"
        msg["From"] = GMAIL_USER
        msg["To"] = sub_email
        msg.attach(MIMEText(email_html, "html"))
        server.send_message(msg)
        print(f"Sent Day {sub_day} to {sub_email}")

print("All portals built & emails sent!")
