# Automated AI-Powered Data Science Learning & Assessment Pipeline

A zero-cost, serverless daily learning platform that automatically generates structured Data Analytics & Data Science lessons, inline SVG visual diagrams, curated YouTube video recommendations, cumulative timed quizzes, and a 24-hour AI/DS news digest—delivered every morning at 5:05 AM IST via GitHub Actions, GitHub Pages, and Gmail SMTP.

**Live Daily Portal:** [https://vannalaswetha-092004.github.io/ds-daily-digest/](https://vannalaswetha-092004.github.io/ds-daily-digest/)

---

## Key Features

* **Structured Scratch-to-Advanced Curriculum:** Driven by a modular `syllabus.json` covering Data Roles, SQL, Python, Pandas/NumPy, Statistics, A/B Testing, and Machine Learning (3 topics/day).
* **AI-Generated Visuals & Code:** Uses the Gemini 2.5 Flash API with structured JSON output to generate conceptual explanations, inline SVG diagrams, real-world use cases, and executable Python/SQL snippets.
* **Cumulative Timed Assessment:** Dynamically builds a 12-question interactive quiz combining current topics, spaced-repetition revision from prior days, and code-debugging challenges—enforced by a 60-second per-question countdown timer.
* **Real-Time Industry News:** Scrapes and summarizes the past 24 hours of Data Science and AI news via Google News RSS.
* **Zero-Cost Serverless Automation:** Runs daily on GitHub Actions cron scheduling, auto-deploys the interactive HTML5/JS portal to GitHub Pages, and emails a formatted morning briefing via Gmail SMTP.

---

## System Architecture

```text
GitHub Actions (Daily Cron: 5:05 AM IST)
   ├── Reads daily & prior topics from syllabus.json
   ├── Fetches past 24h AI/DS headlines via Google News RSS
   ├── Calls Gemini 2.5 Flash API (Structured JSON: Lessons + SVG + 12-Q Quiz + News)
   ├── Generates standalone interactive SPA -> docs/index.html
   ├── Pushes update -> Auto-deployed live on GitHub Pages
   └── Sends formatted HTML briefing + Portal Link via Gmail SMTP
