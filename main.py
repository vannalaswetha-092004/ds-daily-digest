import os, json, time, smtplib, datetime, requests, urllib.parse
import xml.etree.ElementTree as ET
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

GEMINI_KEY = os.environ["GEMINI_API_KEY"].strip()
GMAIL_USER = os.environ["GMAIL_USER"].strip()
GMAIL_PASS = os.environ["GMAIL_APP_PASSWORD"].replace(" ", "").strip()
QUIZ_BASE_URL = os.environ["QUIZ_BASE_URL"].strip().rstrip("/")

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

# 3. Generate detailed beginner-friendly lessons + precautions + mini-project + scaling quiz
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

safe_json = json.dumps({
    "day_title": day_title,
    "level": level,
    "date": str(today),
    "total_q": total_q,
    **content
}).replace("</", "<\\/")

# 4. Build Interactive Single-Page Learning, Timed Quiz & Dashboard Portal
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
  .warn-box {{ background: #fffbeb; border: 1px solid #fde68a; padding: 16px; border-radius: 10px; margin-bottom: 16px; }}
  .proj-box {{ background: #f0fdf4; border: 1px solid #bbf7d0; padding: 16px; border-radius: 10px; }}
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
