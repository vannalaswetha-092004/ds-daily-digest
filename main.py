import os, json, time, smtplib, datetime, requests, urllib.parse
import xml.etree.ElementTree as ET
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

GEMINI_KEY = os.environ["GEMINI_API_KEY"].strip()
GMAIL_USER = os.environ["GMAIL_USER"].strip()
GMAIL_PASS = os.environ["GMAIL_APP_PASSWORD"].replace(" ", "").strip()
QUIZ_BASE_URL = os.environ["QUIZ_BASE_URL"].strip().rstrip("/")

# 1. Pick today's 3 topics & previous days' topics for cumulative revision
START_DATE = datetime.date(2026, 12, 30)
today = datetime.date.today()
day_index = max(0, (today - START_DATE).days)

with open("syllabus.json", encoding="utf-8") as f:
    syllabus = json.load(f)

if day_index < len(syllabus):
    today_plan = syllabus[day_index]
    day_title = f"Day {today_plan['day']}: {today_plan['title']}"
    today_topics = today_plan["topics"]
else:
    day_title = f"Day {day_index + 1}: Advanced Production ML & MLOps"
    today_topics = [
        f"Advanced ML System Design & Architecture #{day_index + 1}",
        f"Model Evaluation, Drift Detection & Monitoring #{day_index + 1}",
        f"Applied Deep Learning & GenAI Workflows #{day_index + 1}"
    ]

prev_topics = []
for prev in syllabus[max(0, day_index - 3):day_index]:
    prev_topics.extend(prev["topics"])

# 2. Fetch past 24 hours Data Science & AI news
rss_url = "https://news.google.com/rss/search?q=(Data+Science+OR+Machine+Learning+OR+AI)+when:1d&hl=en-IN&gl=IN&ceid=IN:en"
rss_resp = requests.get(rss_url, timeout=15)
root = ET.fromstring(rss_resp.content)
news_items = []
for item in root.findall("./channel/item")[:5]:
    news_items.append(f"- {item.find('title').text} ({item.find('link').text})")
news_text = "\n".join(news_items)

# 3. Generate detailed 3-topic lessons (with SVG visuals & YouTube picks) + 12-Q cumulative quiz
prompt = f"""
You are an expert Data Science & Analytics mentor teaching a learner from absolute scratch to advanced level in a 45-to-60 minute daily session.
Today's Session: {day_title}
Today's 3 Topics:
1. {today_topics[0]}
2. {today_topics[1]}
3. {today_topics[2]}

Previous Days' Topics (for cumulative revision in quiz):
{json.dumps(prev_topics)}

Past 24 Hours Raw News Headlines:
{news_text}

Return ONLY valid JSON with this exact structure:
{{
  "news_summary": [
    {{"title": "Short headline", "takeaway": "2-line crisp takeaway", "link": "url"}}
  ],
  "lessons": [
    {{
      "topic": "Topic name",
      "intuition": "Clear explanation starting from absolute zero (like explaining to a beginner) and building up to professional depth (HTML allowed: <p>, <ul>, <li>, <b>)",
      "illustration_svg": "A clean, simple, well-labeled inline <svg viewBox='0 0 640 220' xmlns='http://www.w3.org/2000/svg'>...</svg> diagram visually illustrating this concept (boxes, arrows, charts, or flow). Use readable font sizes (12-14px) and soft colors (#eff6ff, #2563eb, #1e293b).",
      "when_to_use": "Exact real-world Data Analyst / Data Scientist project use cases: where it works best and common beginner mistakes (HTML allowed)",
      "code_example": "Clean, beginner-friendly commented Python or SQL code snippet demonstrating this concept (if conceptual, show a practical pseudocode/SQL/Python example)",
      "youtube_recommendation": {{
        "title": "Recommended YouTube video topic/title",
        "channel": "Best trusted channel (e.g., StatQuest, Alex The Analyst, 3Blue1Brown, Luke Barousse, Krish Naik)",
        "search_query": "Exact YouTube search query to find this best video"
      }},
      "key_takeaways": ["Takeaway 1", "Takeaway 2", "Takeaway 3"]
    }}
  ],
  "quiz": [
    {{
      "tag": "Today's Topic / Revision / Code Challenge",
      "question": "Clear scenario, conceptual, or code question",
      "code": "Optional short Python/SQL snippet if it's a code question, else empty string ''",
      "options": ["Option A", "Option B", "Option C", "Option D"],
      "answer_index": 0,
      "explanation": "Clear 2-3 line explanation of why this option is correct"
    }}
  ]
}}

Rules:
- "lessons" MUST have 3 detailed objects (one for each of today's 3 topics).
- Every lesson MUST include a valid, clean inline SVG diagram in "illustration_svg" and a "youtube_recommendation".
- "quiz" MUST have 12 questions total:
  - 8-9 questions from today's 3 topics.
  - If previous topics exist, 3-4 questions MUST revise those previous topics.
  - At least 4 questions MUST include a Python/SQL "code" snippet (e.g., predict output, spot the bug, or choose the right query/code).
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

# Add safe YouTube search URLs for each lesson
for lesson in content.get("lessons", []):
    yt = lesson.get("youtube_recommendation", {})
    q = urllib.parse.quote_plus(yt.get("search_query", lesson["topic"] + " data science"))
    yt["url"] = f"https://www.youtube.com/results?search_query={q}"

safe_json = json.dumps({"day_title": day_title, "date": str(today), **content}).replace("</", "<\\/")

# 4. Build interactive single-page portal (Lessons + Visuals + YouTube + 1-Min Timed Quiz)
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
  .container {{ max-width: 880px; margin: 0 auto; }}
  header {{ background: linear-gradient(135deg, #1d4ed8, #2563eb); color: #fff; padding: 22px; border-radius: 12px; margin-bottom: 18px; }}
  header h1 {{ margin: 0 0 6px; font-size: 1.45rem; }}
  header p {{ margin: 0; opacity: 0.92; font-size: 0.92rem; }}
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
</style>
</head>
<body>
<div class="container">
  <header>
    <h1 id="page-title"></h1>
    <p>45–60 Min Foundation-to-Advanced Session &bull; Visual Diagrams &bull; Curated Videos &bull; 12-Q Timed Quiz</p>
  </header>
  <div class="tabs" id="tabs"></div>
  <div id="lesson-view" class="card"></div>
  <div id="quiz-view" class="card hidden"></div>
</div>
<script>
const DATA = {safe_json};
document.getElementById("page-title").textContent = DATA.day_title + " (" + DATA.date + ")";

const tabsEl = document.getElementById("tabs");
const lessonView = document.getElementById("lesson-view");
const quizView = document.getElementById("quiz-view");

DATA.lessons.forEach((l, i) => {{
  const b = document.createElement("button");
  b.className = "tab-btn" + (i === 0 ? " active" : "");
  b.textContent = "Topic " + (i + 1);
  b.onclick = () => showLesson(i, b);
  tabsEl.appendChild(b);
}});

const quizTab = document.createElement("button");
quizTab.className = "tab-btn";
quizTab.textContent = "Timed Quiz (" + DATA.quiz.length + " Qs)";
quizTab.onclick = () => showQuizIntro(quizTab);
tabsEl.appendChild(quizTab);

function setActive(btn) {{
  document.querySelectorAll(".tab-btn").forEach(x => x.classList.remove("active"));
  btn.classList.add("active");
}}

function escapeHtml(s) {{
  return s.replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;");
}}

function showLesson(idx, btn) {{
  clearInterval(timerId);
  if (btn) setActive(btn);
  quizView.classList.add("hidden");
  lessonView.classList.remove("hidden");
  const l = DATA.lessons[idx];
  const yt = l.youtube_recommendation || {{}};
  const nextBtn = idx < DATA.lessons.length - 1
    ? `<button class="action-btn" onclick="document.querySelectorAll('.tab-btn')[${{idx+1}}].click()">Next: Topic ${{idx+2}} &rarr;</button>`
    : `<button class="action-btn" onclick="document.querySelectorAll('.tab-btn')[${{DATA.lessons.length}}].click()">Start Timed Quiz &rarr;</button>`;

  lessonView.innerHTML = `
    <span class="badge">Topic ${{idx+1}} of ${{DATA.lessons.length}}</span>
    <h2>${{l.topic}}</h2>
    <h3>Concept & Intuition (From Scratch)</h3>
    <div>${{l.intuition}}</div>
    ${{l.illustration_svg ? `<h3>Visual Illustration</h3><div class="svg-box">${{l.illustration_svg}}</div>` : ""}}
    <h3>When to Use What (Real-World Use Cases)</h3>
    <div>${{l.when_to_use}}</div>
    <h3>Code in Practice</h3>
    <pre><code>${{escapeHtml(l.code_example)}}</code></pre>
    ${{yt.url ? `
      <div class="yt-box">
        <div>
          <strong>Recommended Video:</strong> ${{yt.title || l.topic}}<br>
          <span style="font-size:0.85rem;color:#64748b;">Channel: ${{yt.channel || "Top Data Science Educators"}}</span>
        </div>
        <a class="yt-btn" href="${{yt.url}}" target="_blank" rel="noopener">Watch on YouTube &rarr;</a>
      </div>` : ""}}
    <h3>Key Takeaways</h3>
    <ul>${{l.key_takeaways.map(t => `<li>${{t}}</li>`).join("")}}</ul>
    ${{nextBtn}}
  `;
}}

let qIdx = 0, score = 0, timeLeft = 60, timerId = null, answered = false;

function showQuizIntro(btn) {{
  clearInterval(timerId);
  if (btn) setActive(btn);
  lessonView.classList.add("hidden");
  quizView.classList.remove("hidden");
  quizView.innerHTML = `
    <h2>Cumulative Timed Quiz</h2>
    <p><strong>${{DATA.quiz.length}} Questions</strong> covering today's 3 topics, previous days' revision, and code challenges.</p>
    <p><strong>Timer:</strong> 60 seconds per question. Once you click Start, the timer begins immediately.</p>
    <button class="action-btn" onclick="startQuiz()">Start Quiz Now</button>
  `;
}}

function startQuiz() {{
  qIdx = 0; score = 0;
  renderQuestion();
}}

function renderQuestion() {{
  clearInterval(timerId);
  if (qIdx >= DATA.quiz.length) {{
    quizView.innerHTML = `
      <h2>Quiz Complete!</h2>
      <p style="font-size:1.3rem;font-weight:700;">Your Score: ${{score}} / ${{DATA.quiz.length}} (${{Math.round(score/DATA.quiz.length*100)}}%)</p>
      <button class="action-btn" onclick="startQuiz()">Retake Quiz</button>
    `;
    return;
  }}
  answered = false;
  timeLeft = 60;
  const q = DATA.quiz[qIdx];
  quizView.innerHTML = `
    <div id="tbar" class="timer-bar">
      <span>Question ${{qIdx+1}} / ${{DATA.quiz.length}}</span>
      <span id="tval">Time Left: 60s</span>
    </div>
    <span class="badge">${{q.tag}}</span>
    <h3>${{q.question}}</h3>
    ${{q.code ? `<pre><code>${{escapeHtml(q.code)}}</code></pre>` : ""}}
    <div id="opts">
      ${{q.options.map((o, i) => `<button class="opt-btn" onclick="selectOpt(${{i}})">${{o}}</button>`).join("")}}
    </div>
    <div id="exp" class="exp-box"></div>
    <button id="next-q" class="action-btn hidden" onclick="qIdx++; renderQuestion();">
      ${{qIdx === DATA.quiz.length - 1 ? "Finish & View Score" : "Next Question &rarr;"}}
    </button>
  `;
  timerId = setInterval(() => {{
    timeLeft--;
    const tv = document.getElementById("tval");
    const tb = document.getElementById("tbar");
    if (tv) tv.textContent = "Time Left: " + timeLeft + "s";
    if (timeLeft <= 10 && tb) tb.classList.add("timer-danger");
    if (timeLeft <= 0) {{
      clearInterval(timerId);
      selectOpt(-1);
    }}
  }}, 1000);
}}

function selectOpt(chosen) {{
  if (answered) return;
  answered = true;
  clearInterval(timerId);
  const q = DATA.quiz[qIdx];
  const btns = document.querySelectorAll(".opt-btn");
  btns.forEach((b, i) => {{
    b.disabled = true;
    if (i === q.answer_index) b.classList.add("correct");
    else if (i === chosen) b.classList.add("wrong");
  }});
  if (chosen === q.answer_index) score++;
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

os.makedirs("docs", exist_ok=True)
with open("docs/index.html", "w", encoding="utf-8") as f:
    f.write(portal_html)

# 5. Send crisp email with today's 3 topics, Past 24h News & Portal link
topics_li = "".join(f"<li>{t}</li>" for t in today_topics)
news_html = "".join(
    f"<li><b><a href='{n['link']}'>{n['title']}</a></b><br>{n['takeaway']}</li>"
    for n in content["news_summary"]
)

email_html = f"""
<div style="font-family:sans-serif; max-width:620px; margin:0 auto; color:#0f172a; line-height:1.6;">
  <h2 style="color:#2563eb;">{day_title} ({today})</h2>
  <p>Good morning! Today's 45–60 min Data Science & Analytics portal is live with <b>3 detailed topics</b>, <b>visual diagrams</b>, <b>curated YouTube videos</b>, and a <b>12-question timed quiz (1 min/question)</b>.</p>
  <h3>Today's 3 Topics:</h3>
  <ul>{topics_li}</ul>
  <div style="margin:22px 0; text-align:center;">
    <a href="{QUIZ_BASE_URL}/" style="display:inline-block; padding:14px 26px; background:#2563eb; color:#fff; text-decoration:none; border-radius:8px; font-weight:bold; font-size:16px;">
      Open Today's Learning & Quiz Portal
    </a>
  </div>
  <hr style="border:none; border-top:1px solid #e2e8f0; margin:20px 0;">
  <h3>Past 24 Hours Data Science & AI News</h3>
  <ul>{news_html}</ul>
</div>
"""

msg = MIMEMultipart("alternative")
msg["Subject"] = f"DS Daily Portal ({today}) - {day_title}"
msg["From"] = GMAIL_USER
msg["To"] = GMAIL_USER
msg.attach(MIMEText(email_html, "html"))

with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
    server.login(GMAIL_USER, GMAIL_PASS)
    server.send_message(msg)

print("Portal built & email sent!")
