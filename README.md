# AI Interviewer

An AI-powered mock interview app built with Streamlit, Groq, and Beyond Presence.

## Features

- Responsive dark landing page with an integrated interview setup
- Static portrait in the landing-page preview (the live video avatar appears during a video interview)
- Resume parsing for PDF files up to 5 MB
- Candidate and target-role setup
- Text interview mode with 5 tailored questions
- Video interview mode with a full-width Beyond Presence avatar
- Transcript-based evaluation for video interviews
- AI-generated scorecard with strengths and improvements
- Downloadable PDF report

## Setup

1. Create and activate a Python virtual environment.
2. Install dependencies:

   ```powershell
   pip install -r requirements.txt
   ```

3. Copy `.env.example` to `.env` and add your API keys.
4. Start the app:

   ```powershell
   streamlit run app.py
   ```

Open the URL printed by Streamlit, usually `http://localhost:8501`.

## Deploy on Streamlit Community Cloud

1. Push this project to a GitHub repository.
2. In [Streamlit Community Cloud](https://share.streamlit.io/), create an app from that repository, select the `main` branch, and set the app file to `app.py`.
3. Add the required API keys in the app's **Manage app → Settings → Secrets** panel (TOML format, with values wrapped in double quotes):

   ```toml
   GROQ_API_KEY = "your-groq-api-key"
   BEYOND_PRESENCE_API_KEY = "your-beyond-presence-api-key"
   ```

   (`BEY_API_KEY` and nested TOML sections such as `[secrets]` are also supported.)
4. Save the secrets and **Reboot** the app from Streamlit Community Cloud. Streamlit installs dependencies from `requirements.txt`.

Never commit `.env` or paste API keys into source files; configure secrets in Streamlit Cloud instead.
The landing-page portrait is a static Unsplash image used as an illustration; it is not a live avatar feed.

## Environment variables

- `GROQ_API_KEY` - required for interview questions and scorecard evaluation.
- `BEYOND_PRESENCE_API_KEY` - required for video mode. The app uses it to list available avatars and create a managed interviewer agent for the selected avatar. Get the key from Beyond Presence Studio's API Keys settings.

In Video interview mode, choose an available avatar from the list; you do not need to look up an agent ID. Starting a video interview creates a managed interviewer agent in your Beyond Presence account.
