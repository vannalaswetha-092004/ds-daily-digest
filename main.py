import os, json, smtplib, datetime, requests, xml.etree.ElementTree as ET
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

GEMINI_KEY = os.environ["GEMINI_API_KEY"].strip()
GMAIL_USER = os.environ["GMAIL_USER"].strip()
GMAIL_PASS = os.environ["GMAIL_APP_PASSWORD"].replace(" ", "").strip()
QUIZ_BASE_URL = os.environ["QUIZ_BASE_URL"].strip().rstrip("/")

# 1. Pick today's topic based on day count (starts from repo start date)
START_DATE = datetime.date(2026, 12, 31)
today = datetime.date.today()
day_index = max(0, (today - START_DATE).days)

with open("syllabus.json") as f:
    syllabus = json.load(f)

topic = syllabus[day_index] if day_index < len(syllabus) else f"Advanced Data Science & MLOps Production Topic #{day_index + 1}"

# 2. Fetch past 24 hours Data Science & AI news via Google News RSS (Free)
rss_url = "https://news.google.com/rss/search?q=(Data+Science+OR+Machine+Learning+OR+AI)+when:1d&hl=en-IN&gl=IN&ceid=IN:en"
rss_resp = requests.get(rss_url, timeout=15)
root = ET.fromstring(rss_resp.content)
news_items = []
for item in root.findall("./channel/item")[:5]:
    news_items.append(f"- {item.find('title').text} ({item.find('link').text})")
news_text = "\n".join(news_items)

# 3. Ask Gemini to generate the lesson + standalone interactive HTML quiz
prompt = f"""
You are an expert Data Science mentor. Today's topic: {topic}.
Past 24 hours raw news headlines:
{news_text}

Return ONLY valid JSON with two keys:
1. "email_html": Clean HTML email body containing:
   - Deep explanation of "{topic}" from basic intuition to extreme/production edge cases.
   - "When to Use What" section with exact real-world project use cases (where it works & where it fails).
   - "Past 24 Hours DS & AI News" section summarizing the top 4 updates from the headlines above with links.
2. "quiz_html": A complete, standalone, mobile-friendly HTML5 file (with embedded CSS & JS) for a 5-question interactive scenario-based quiz on "{topic}". Users should be able to tap options, see instant green/red feedback with explanations, and view their final score at the end.
"""

api_url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={GEMINI_KEY}"
payload = {
    "contents": [{"parts": [{"text": prompt}]}],
    "generationConfig": {"responseMimeType": "application/json"}
}
res = requests.post(api_url, json=payload, timeout=60).json()
if "candidates" not in res:
    print("GEMINI API ERROR:", res)
    raise Exception("Gemini API failed - check logs above")
data = json.loads(res["candidates"][0]["content"]["parts"][0]["text"])

# 4. Save interactive HTML quiz to docs/index.html for GitHub Pages
os.makedirs("docs", exist_ok=True)
with open("docs/index.html", "w", encoding="utf-8") as f:
    f.write(data["quiz_html"])

# 5. Send email with explanation + live interactive quiz link
msg = MIMEMultipart("alternative")
msg["Subject"] = f"DS Morning Digest ({today}) - {topic}"
msg["From"] = GMAIL_USER
msg["To"] = GMAIL_USER

quiz_button = f"""
<div style="margin-top:24px; padding:16px; background:#f0f4ff; border-radius:8px; text-align:center;">
  <h3>Ready to test your grip?</h3>
  <a href="{QUIZ_BASE_URL}/" style="display:inline-block; padding:12px 24px; background:#1a73e8; color:#fff; text-decoration:none; border-radius:6px; font-weight:bold;">
    Start Today's Interactive Quiz
  </a>
</div>
"""

full_email = data["email_html"] + quiz_button
msg.attach(MIMEText(full_email, "html"))

with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
    server.login(GMAIL_USER, GMAIL_PASS)
    server.send_message(msg)

print("Digest sent & quiz updated!")
