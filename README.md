<div align="center">

# 🚀 DS Daily Portal
### Automated Zero-Cost Data Analytics & Data Science Learning Platform

[![Live Portal](https://img.shields.io/badge/🌐_Live_Portal-ds--daily--portal.netlify.app-2563eb?style=for-the-badge)](https://ds-daily-portal.netlify.app)
[![Automated](https://img.shields.io/badge/GitHub_Actions-Daily_5:05_AM_IST-2088FF?style=for-the-badge&logo=github-actions&logoColor=white)]()
[![Powered by Gemini](https://img.shields.io/badge/AI-Gemini_API-8E75B2?style=for-the-badge&logo=google-gemini&logoColor=white)]()
[![Hosted on Netlify](https://img.shields.io/badge/Deployed_on-Netlify-00C7B7?style=for-the-badge&logo=netlify&logoColor=white)]()

**Learn Data Analytics & Data Science from absolute scratch to production—100% automated, structured, and delivered daily at 5:05 AM IST.**

[Explore Live Portal](https://ds-daily-portal.netlify.app) • [Register for Daily 5 AM Course](https://ds-daily-portal.netlify.app)

</div>

---

## 💡 Why I Built This
Most beginners trying to break into Data Analytics or Data Science quit within two weeks—not because the concepts are impossible, but because they get overwhelmed by unstructured, random tutorials. 

**DS Daily Portal** solves this with a completely serverless, AI-driven pipeline that builds and delivers a structured daily curriculum, visual explanations, hands-on mini-projects, and timed quizzes directly to learners' inboxes every morning at zero infrastructure cost.

---

## ✨ Key Features

| Feature | What It Does |
| :--- | :--- |
| 📚 **3 Daily Scratch-to-Pro Topics** | Explains concepts using simple everyday analogies first, then transitions to industry use cases, commented Python/SQL/Excel code, inline **SVG visual diagrams**, and curated YouTube videos. |
| 🛠️ **Beginner Precautions & Mini-Projects** | Highlights common real-world pitfalls for zero-experience learners alongside a 20–30 minute hands-on daily mini-project. |
| ⏱️ **Cumulative Timed Quiz** | 15–20 scaling questions (60 seconds/question) combining today's topics with spaced-repetition revision from past days. |
| 📊 **Personal Progress Dashboard** | Built with browser `localStorage` to track overall accuracy, quiz history, strong areas (75%+), and weak skills (<60%) with one-click JSON export. |
| 🎓 **Career & Certs Hub** | Cuts out certificate spam by recommending only high-value **MNC Certifications** (Google, Microsoft, IBM, AWS) and free 3–4 hour **Forage Virtual Job Simulations**. |
| 📰 **Daily AI & DS News Digest** | Automatically fetches and summarizes the past 24 hours of Data Science & AI news via RSS feeds. |
| 📅 **Custom Start Date Delivery** | New learners can register via Google Forms, pick their own start date, and receive personalized Day 1, Day 2... links automatically. |

---

## ⚙️ How the Automated Pipeline Works

1. **Scheduled Trigger (`5:05 AM IST`):** A GitHub Actions `cron` job wakes up automatically every morning.
2. **Content & News Generation (`main.py`):** Fetches the latest 24-hour DS/AI news via Google News RSS and calls the **Gemini API** (with multi-model fallback) to generate structured JSON lessons, SVG diagrams, and quizzes based on `syllabus.json`.
3. **Static Portal Generation:** Compiles a responsive single-page web app (`docs/index.html`) and archives each day permanently (`docs/day-1.html`, `docs/day-2.html`, etc.).
4. **Auto-Deployment (CI/CD):** Commits the generated files to the `main` branch, triggering **Netlify** to deploy the updated live portal in under 30 seconds.
5. **Personalized Email Dispatch:** Reads registered learners from encrypted GitHub Secrets (`SUBSCRIBERS_JSON`) and sends each subscriber their exact Day-wise portal link via **Gmail SMTP**.

---

## 🛠️ Tech Stack

* **Backend & Automation:** Python 3.11, GitHub Actions (CI/CD Cron), REST APIs, RSS/XML Parsing
* **Generative AI:** Google Gemini API (`gemini-2.5-flash` with automated fallback)
* **Frontend:** HTML5, CSS3, Vanilla JavaScript, Inline SVG, Browser `localStorage`
* **Hosting & Delivery:** Netlify (Auto-Deploy), Gmail SMTP, Google Forms

---

## 📜 License

Copyright © 2026 **Swetha Sri Divya Vannala**. All Rights Reserved.  
See the [LICENSE](LICENSE) file for details.

---

<div align="center">
  <b>Built with passion for structured Data Science learning.</b><br>
  🌐 Check out today's live session: <a href="https://ds-daily-portal.netlify.app">ds-daily-portal.netlify.app</a>
</div>
