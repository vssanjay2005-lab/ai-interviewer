import base64
from datetime import date
from pathlib import Path

import streamlit as st

from utils.auth import build_demo_user, init_auth_db
from utils.auth_ui import render_login_page, render_signup_page
from utils.pdf_parser import extract_text_from_pdf
from utils.groq_client import GroqClient
from utils.report import build_scorecard_pdf
from utils.secrets import get_secret, get_secret_source, sync_secrets_to_env
from utils.video_avatar import BeyondPresenceClient


ROOT = Path(__file__).resolve().parent

st.set_page_config(
    page_title="AI Interviewer | Practice with confidence",
    page_icon=":material/record_voice_over:",
    layout="wide",
)

sync_secrets_to_env(ROOT / ".env")
init_auth_db()

if "auth_user" not in st.session_state:
    st.session_state.auth_user = None
if "auth_view" not in st.session_state:
    st.session_state.auth_view = "landing"
if "stage" not in st.session_state:
    st.session_state.stage = "setup"
if "messages" not in st.session_state:
    st.session_state.messages = []
if "question_count" not in st.session_state:
    st.session_state.question_count = 0
if "evaluation" not in st.session_state:
    st.session_state.evaluation = None


def reset_interview():
    st.session_state.stage = "setup"
    st.session_state.messages = []
    st.session_state.question_count = 0
    st.session_state.evaluation = None
    for key in ("groq", "avatar_room", "avatar_agent_id", "resume_text"):
        st.session_state.pop(key, None)


def navigate_auth(view: str):
    st.session_state.auth_view = view
    st.rerun()


def complete_login(user: dict):
    st.session_state.auth_user = user
    st.session_state.auth_view = "app"
    st.session_state.stage = "setup"
    if not user.get("is_demo") and not st.session_state.get("candidate_name_input"):
        st.session_state["candidate_name_input"] = user["full_name"]
    st.rerun()


def complete_signup(user: dict, message: str):
    st.session_state.auth_notice = message
    st.session_state.prefill_login_email = user["email"]
    st.session_state.auth_view = "login"
    st.rerun()


def enter_demo_mode():
    st.session_state.auth_user = build_demo_user()
    st.session_state.auth_view = "app"
    st.session_state.stage = "setup"
    st.session_state.pop("auth_notice", None)
    st.rerun()


def logout_user(target_view: str = "landing"):
    reset_interview()
    st.session_state.auth_user = None
    st.session_state.auth_view = target_view
    st.session_state.pop("candidate_name_input", None)
    st.rerun()


if st.session_state.auth_user is None:
    if st.session_state.auth_view == "login":
        render_login_page(complete_login, enter_demo_mode, navigate_auth)
        st.stop()
    if st.session_state.auth_view == "signup":
        render_signup_page(complete_signup, enter_demo_mode, navigate_auth)
        st.stop()
    st.session_state.stage = "setup"

auth_user = st.session_state.auth_user
stage = st.session_state.stage
if stage == "setup":
    st.markdown(
        """
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');
        :root {
          --bg: #0b0f19; --surface: #111827; --surface-raised: #151d2d;
          --border: rgba(148, 163, 184, .16); --muted: #9aa8bd;
          --text: #f5f7fb; --indigo: #818cf8; --cyan: #67e8f9;
        }
        html { scroll-behavior: smooth; scroll-padding-top: 5rem;
          font-family: Inter, system-ui, sans-serif; }
        [data-testid="stAppViewContainer"], [data-testid="stMain"] {
          background: var(--bg); color: var(--text); font-family: Inter, system-ui, sans-serif;
        }
        [data-testid="stHeader"] { background: rgba(11, 15, 25, .92); }
        .block-container { max-width: 1180px; padding: 1rem 1.5rem 4rem; }
        body { scroll-behavior: smooth; scroll-padding-top: 5rem; }
        #MainMenu, [data-testid="stFooter"] { visibility: hidden; }
        .landing-page { color: var(--text); font-family: Inter, sans-serif; }
        .landing-nav { display:flex; align-items:center; justify-content:space-between;
          gap:24px; padding:8px 0 28px; border-bottom:1px solid var(--border); }
        .landing-brand { display:flex; align-items:center; gap:11px; color:var(--text);
          font-size:18px; font-weight:750; text-decoration:none!important; white-space:nowrap; }
        .brand-icon { display:grid; place-items:center; width:36px;height:36px;
          border-radius:11px; color:#fff; font-weight:800;
          background:linear-gradient(135deg,#6366f1,#22d3ee); }
        .nav-links { display:flex;align-items:center;gap:30px; }
        .nav-links a { color:#b5bfd0;text-decoration:none;font-size:13px;font-weight:550; }
        .nav-links a:hover { color:#fff; }
        .nav-cta,.hero-cta { display:inline-flex;align-items:center;justify-content:center;
          padding:12px 18px;border-radius:10px;text-decoration:none!important;font-size:13px;
          font-weight:700;color:#fff!important;
          background:linear-gradient(110deg,#6366f1,#4f78f6);
          box-shadow:0 8px 26px rgba(99,102,241,.22); }
        .hero { display:grid;grid-template-columns:1.03fr .97fr;gap:48px;
          align-items:center;padding:72px 0 66px; }
        .eyebrow { display:inline-flex;align-items:center;gap:8px;padding:7px 11px;
          border:1px solid rgba(129,140,248,.26);border-radius:999px;
          color:#c7d2fe;background:rgba(99,102,241,.09);font-size:11px;font-weight:650; }
        .pulse { width:7px;height:7px;border-radius:50%;background:#67e8f9;
          box-shadow:0 0 12px #67e8f9; }
        .hero-copy h1 { margin:20px 0 16px;color:#f8fafc;font-size:clamp(38px,5.3vw,61px);
          line-height:1.08;letter-spacing:-.055em;font-weight:800; }
        .hero-copy h1 span { color:#9ca8ff; }
        .hero-copy { max-width:570px;color:#aab6c8;font-size:16px;line-height:1.8; }
        .hero-actions { display:flex;align-items:center;gap:17px;margin-top:27px; }
        .hero-secondary { color:#cbd5e1;text-decoration:none;font-size:13px;font-weight:600; }
        .hero-trust { display:flex;align-items:center;gap:10px;margin-top:23px;
          color:#8290a5;font-size:11px; }
        .trust-pill { color:#cbd5e1;border:1px solid var(--border);border-radius:999px;padding:5px 9px; }
        .preview { position:relative;padding:16px;border:1px solid rgba(148,163,184,.19);
          border-radius:20px;background:linear-gradient(145deg,rgba(23,32,49,.97),rgba(14,20,33,.98));
          box-shadow:0 30px 90px rgba(0,0,0,.4),inset 0 1px rgba(255,255,255,.04); }
        .preview-top { display:flex;justify-content:space-between;align-items:center;
          color:#cbd5e1;font-size:11px;padding:2px 3px 14px; }
        .live-tag { color:#a5f3fc;font-size:10px;font-weight:700;letter-spacing:.08em; }
        .preview-video { position:relative;height:188px;overflow:hidden;border:1px solid rgba(148,163,184,.12);
          border-radius:13px;background:#111827;
          display:flex;align-items:center;justify-content:center; }
        .avatar-portrait { position:absolute;inset:0;width:100%;height:100%;
          object-fit:cover;object-position:center 36%; }
        .preview-video:after { content:"";position:absolute;inset:0;pointer-events:none;
          background:linear-gradient(180deg,rgba(10,14,24,.02) 38%,rgba(10,14,24,.58) 100%); }
        .waveform { position:absolute;z-index:2;right:14px;bottom:14px;display:flex;
          align-items:center;gap:3px;height:18px; }
        .waveform i { display:block;width:2px;border-radius:4px;
          background:#67e8f9;box-shadow:0 0 6px rgba(103,232,249,.4); }
        .video-caption { position:absolute;z-index:2;bottom:11px;left:12px;color:#e2e8f0;
          font-size:10px;background:rgba(8,13,22,.58);padding:6px 9px;border-radius:7px; }
        .preview-metrics { display:grid;grid-template-columns:1fr 1fr;gap:12px;margin-top:12px; }
        .metric-mini { padding:13px;border:1px solid var(--border);border-radius:12px;background:rgba(255,255,255,.025); }
        .metric-label { color:#8d9ab0;font-size:10px; }
        .metric-value { margin-top:5px;color:#f8fafc;font-size:20px;font-weight:750; }
        .metric-value span { color:#75e5ce;font-size:10px;font-weight:600;margin-left:4px; }
        .score-bars { display:grid;gap:9px;margin-top:13px; }
        .score-line { display:grid;grid-template-columns:100px 1fr 28px;align-items:center;gap:8px;
          color:#aab6c8;font-size:9px; }
        .bar-track { height:5px;background:#263246;border-radius:9px;overflow:hidden; }
        .bar-fill { height:100%;border-radius:9px;background:linear-gradient(90deg,#818cf8,#67e8f9); }
        .section { padding:48px 0;scroll-margin-top:38px; }
        .section-heading { text-align:center;margin:0 auto 28px;max-width:650px; }
        .section-kicker { color:#9da8ff;font-size:10px;text-transform:uppercase;
          letter-spacing:.16em;font-weight:750; }
        .section-heading h2 { color:#f8fafc;margin:10px 0;font-size:30px;letter-spacing:-.04em; }
        .section-heading p { color:#9aa8bd;font-size:13px;line-height:1.7; }
        .st-key-landing-setup-card { padding:26px 28px 24px;border:1px solid rgba(129,140,248,.24);
          border-radius:18px;background:linear-gradient(140deg,rgba(20,29,46,.98),rgba(15,22,36,.99));
          box-shadow:0 24px 70px rgba(0,0,0,.22); }
        .setup-intro { margin-bottom:18px; }
        .setup-intro h3 { margin:0;color:#f8fafc;font-size:21px;letter-spacing:-.03em; }
        .setup-intro p { margin:7px 0 0;color:#97a6bc;font-size:12px; }
        [data-testid="stTextInput"] label,[data-testid="stFileUploader"] label,
        [data-testid="stRadio"] label,[data-testid="stSelectbox"] label { color:#d5deeb!important; }
        [data-testid="stExpander"] { background:#0d1421;border:1px solid #2b374b;border-radius:12px; }
        [data-testid="stExpander"] summary,[data-testid="stExpander"] p { color:#d5deeb!important; }
        [data-testid="stTextInput"] input,[data-testid="stSelectbox"] div[data-baseweb="select"] > div {
          color:#f8fafc!important;background:#0d1421!important;border:1px solid #2b374b;border-radius:9px; }
        .account-pill { display:inline-flex;align-items:center;gap:8px;padding:7px 12px;
          border-radius:999px;border:1px solid rgba(129,140,248,.32);
          background:rgba(37,99,235,.14);color:#e2e8f0;font-size:12px;font-weight:600; }
        .account-pill .demo-dot { width:7px;height:7px;border-radius:50%;background:#67e8f9; }
        .auth-gate-card { text-align:center;padding:34px 28px;border:1px solid rgba(129,140,248,.28);
          border-radius:18px;background:linear-gradient(140deg,rgba(20,29,46,.98),rgba(15,22,36,.99));
          box-shadow:0 24px 70px rgba(0,0,0,.22);margin-bottom:14px; }
        .auth-gate-card h3 { margin:0;color:#f8fafc;font-size:24px;letter-spacing:-.03em; }
        .auth-gate-card p { margin:10px auto 0;max-width:560px;color:#9aa8bd;font-size:13px;line-height:1.7; }
        .demo-banner { padding:12px 16px;border-radius:12px;margin:0 0 18px;
          border:1px solid rgba(96,165,250,.35);background:rgba(37,99,235,.15);
          color:#dbeafe;font-size:13px;line-height:1.6; }
        [data-testid="stTextInput"] input:focus { border-color:#818cf8;box-shadow:0 0 0 1px #818cf8; }
        [data-testid="stFileUploader"] section { background:#0d1421;border:1px dashed #46546c;border-radius:12px; }
        [data-testid="stFileUploader"] section small,[data-testid="stFileUploader"] section span { color:#aab6c8!important; }
        [data-testid="stRadio"] > div { gap:10px; }
        [data-testid="stRadio"] > div > label { padding:10px 13px;border:1px solid #2b374b;
          border-radius:10px;background:#0d1421; }
        [data-testid="stButton"] > button { border:1px solid #344158;border-radius:9px;
          color:#e7edf7;background:#141e2e;font-weight:600; }
        [data-testid="stButton"] > button:hover { border-color:#818cf8;color:#fff; }
        [data-testid="stButton"] > button[kind="primary"] { border:0;color:#fff;
          background:linear-gradient(100deg,#6366f1,#4f78f6); }
        .role-caption { color:#9aa8bd;font-size:10px; }
        .flow-card,.feature-card { height:100%;padding:20px;border:1px solid var(--border);
          border-radius:14px;background:linear-gradient(145deg,rgba(20,29,46,.72),rgba(15,22,36,.9)); }
        .step-index { color:#8d98ff;font-size:10px;font-weight:750;letter-spacing:.14em; }
        .flow-card h3,.feature-card h3 { color:#edf2fa;margin:12px 0 7px;font-size:14px; }
        .flow-card p,.feature-card p { color:#9aa8bd;margin:0;font-size:11px;line-height:1.7; }
        .feature-icon { display:grid;place-items:center;width:34px;height:34px;border-radius:10px;
          color:#a5b4fc;background:rgba(99,102,241,.14);font-size:14px;font-weight:800; }
        .landing-footer { display:flex;justify-content:space-between;gap:20px;align-items:center;
          border-top:1px solid var(--border);padding:22px 0 4px;color:#77869b;font-size:10px; }
        .tech-tags { display:flex;gap:7px;flex-wrap:wrap; }
        .tech-tags span { border:1px solid var(--border);border-radius:999px;padding:5px 9px;color:#aab6c8; }
        @media (max-width: 760px) {
          .block-container { padding: .8rem 1rem 3rem; }
          .landing-nav { flex-wrap:wrap;padding-bottom:18px; }
          .nav-links { order:3;width:100%;justify-content:space-between;gap:10px; }
          .nav-links a { font-size:11px; }
          .nav-cta { padding:9px 11px;font-size:11px; }
          .hero { grid-template-columns:1fr;gap:28px;padding:42px 0; }
          .hero h1 { font-size:40px; }
          .hero-copy { font-size:14px; }
          .section { padding:34px 0; }
          .section-heading h2 { font-size:25px; }
          .st-key-landing-setup-card { padding:19px 15px; }
          .landing-footer { align-items:flex-start;flex-direction:column; }
        }
        </style>
        """,
        unsafe_allow_html=True,
    )
else:
    st.markdown(
        """
        <style>
        [data-testid="stAppViewContainer"] { background: #f6f8fc; }
        [data-testid="stHeader"] { background: transparent; }
        .block-container { max-width: 1180px; padding-top: 2rem; }
        .brand { display:flex; align-items:center; gap:12px; margin-bottom:18px; }
        .brand-mark { width:42px;height:42px;border-radius:12px;background:#5b5bd6;
          display:flex;align-items:center;justify-content:center;color:white;font-weight:800;font-size:20px;}
        .brand-name { font-size:23px;font-weight:750;color:#18243a; }
        .subtitle { color:#6b7280;font-size:14px;margin-top:-4px; }
        .score-ring { width:150px;height:150px;border-radius:50%;background:conic-gradient(#5b5bd6 var(--score), #e8ebf2 0);
          display:flex;align-items:center;justify-content:center;margin:auto; }
        .score-inner { width:118px;height:118px;border-radius:50%;background:white;
          display:flex;flex-direction:column;align-items:center;justify-content:center; }
        div[data-testid="stChatMessage"] { background:white;border:1px solid #edf0f5;border-radius:14px; }
        .stProgress > div > div > div > div { background:#5b5bd6; }
        </style>
        """,
        unsafe_allow_html=True,
    )

def system_prompt(name: str, role: str, resume: str) -> dict:
    return {
        "role": "system",
        "content": (
            f"You are an experienced technical interviewer hiring for the role of {role}. "
            f"You are interviewing {name}. Below is their resume:\n\n{resume}\n\n"
            "Conduct a professional, encouraging, yet rigorous interview. Ask ONE question "
            "at a time. Start by welcoming the candidate and asking an opening question "
            "based on their resume. Keep each response concise and natural, under 3 sentences."
        ),
    }


def process_answer(answer: str):
    if st.session_state.question_count >= 5:
        st.session_state.stage = "evaluation"
        st.rerun()
        return

    groq = st.session_state.groq
    try:
        with st.spinner("The interviewer is thinking..."):
            next_question = groq.chat(
                st.session_state.messages,
                max_tokens=220,
            )
        st.session_state.messages.append(
            {"role": "assistant", "content": next_question}
        )
        st.session_state.question_count += 1
        if "INTERVIEW_COMPLETE" in next_question:
            st.session_state.stage = "evaluation"
        st.rerun()
    except Exception as exc:
        st.error(f"Could not generate the next question: {exc}")


def set_target_role(role: str):
    st.session_state["target_role_input"] = role


if stage != "setup":
    hdr_left, hdr_right = st.columns([3.4, 1.6], vertical_alignment="center")
    with hdr_left:
        st.markdown(
            '<div class="brand"><div class="brand-mark">AI</div>'
            '<div><div class="brand-name">AI Interviewer</div>'
            '<div class="subtitle">Practice with confidence. Perform with clarity.</div></div></div>',
            unsafe_allow_html=True,
        )
    with hdr_right:
        if auth_user is not None:
            badge_text = "Demo Mode" if auth_user.get("is_demo") else auth_user["full_name"]
            st.caption(f"Signed in as · {badge_text}")
            if st.button("Sign Out", key="interview_sign_out_btn", use_container_width=True):
                logout_user("landing")

if stage == "setup":
    st.markdown('<div class="landing-page"></div>', unsafe_allow_html=True)

    if auth_user is None:
        nav_brand, nav_links_col, nav_login, nav_signup, nav_demo = st.columns(
            [1.6, 2.3, 0.85, 0.95, 1.05],
            vertical_alignment="center",
        )
        with nav_brand:
            st.markdown(
                '<div class="landing-brand">'
                '<span class="brand-icon">H</span><span>HireMind <span style="color:#a5b4fc">AI</span></span>'
                '</div>',
                unsafe_allow_html=True,
            )
        with nav_links_col:
            st.markdown(
                """
                <div class="nav-links" style="justify-content:center;">
                  <a href="#how-it-works">How It Works</a>
                  <a href="#interview-setup">Interview Studio</a>
                  <a href="#features">Features</a>
                </div>
                """,
                unsafe_allow_html=True,
            )
        with nav_login:
            if st.button("Log In", key="landing_nav_login", use_container_width=True):
                navigate_auth("login")
        with nav_signup:
            if st.button("Sign Up", key="landing_nav_signup", type="primary", use_container_width=True):
                navigate_auth("signup")
        with nav_demo:
            if st.button("Try Demo", key="landing_nav_demo", use_container_width=True):
                enter_demo_mode()
        st.markdown('<div style="border-bottom:1px solid var(--border);margin:10px 0 26px;"></div>', unsafe_allow_html=True)

        hero_left, hero_right = st.columns([1.08, 0.92], gap="large")
        with hero_left:
            st.markdown(
                """
                <section class="hero-copy">
                  <span class="eyebrow"><span class="pulse"></span> YOUR NEXT INTERVIEW STARTS HERE</span>
                  <h1>Ace your next tech interview with <span>AI that gets you.</span></h1>
                  <p>Practice with questions shaped by your resume, get fast and thoughtful feedback,
                  and build confidence before the real conversation.</p>
                </section>
                """,
                unsafe_allow_html=True,
            )
            cta_col1, cta_col2, cta_col3 = st.columns([1.25, 1.15, 0.9], gap="small")
            with cta_col1:
                if st.button("Get Started Free →", key="hero_signup_btn", type="primary", use_container_width=True):
                    navigate_auth("signup")
            with cta_col2:
                if st.button("Try Demo (1-Click)", key="hero_try_demo_btn", use_container_width=True):
                    enter_demo_mode()
            with cta_col3:
                if st.button("Log In", key="hero_login_btn", use_container_width=True):
                    navigate_auth("login")
            st.markdown(
                """
                <div class="hero-trust">
                  <span>POWERED BY</span><span class="trust-pill">Groq</span>
                  <span class="trust-pill">Beyond Presence</span>
                </div>
                """,
                unsafe_allow_html=True,
            )

        with hero_right:
            avatar_image = base64.b64encode(
                (ROOT / "assets" / "interviewer-avatar.jpg").read_bytes()
            ).decode("ascii")
            st.markdown(
                f"""
                <div class="preview">
                  <div class="preview-top"><span>INTERVIEW SESSION PREVIEW</span><span class="live-tag">● DEMO PREVIEW</span></div>
                  <div class="preview-video">
                    <img class="avatar-portrait" src="data:image/jpeg;base64,{avatar_image}"
                      alt="Illustrative AI interviewer portrait">
                    <div class="video-caption">AI interviewer · Illustrative preview</div>
                    <div class="waveform" aria-hidden="true">
                      <i style="height:5px"></i><i style="height:10px"></i><i style="height:7px"></i>
                      <i style="height:15px"></i><i style="height:8px"></i><i style="height:12px"></i>
                      <i style="height:5px"></i><i style="height:9px"></i><i style="height:14px"></i>
                      <i style="height:7px"></i><i style="height:11px"></i><i style="height:5px"></i>
                    </div>
                  </div>
                  <div class="preview-metrics">
                    <div class="metric-mini"><div class="metric-label">OVERALL SCORE</div>
                      <div class="metric-value">86<span>↑ 12%</span></div></div>
                    <div class="metric-mini"><div class="metric-label">INTERVIEW READINESS</div>
                      <div class="metric-value">Strong<span>●</span></div></div>
                  </div>
                  <div class="score-bars">
                    <div class="score-line"><span>Technical</span><div class="bar-track"><div class="bar-fill" style="width:86%"></div></div><b>86</b></div>
                    <div class="score-line"><span>Communication</span><div class="bar-track"><div class="bar-fill" style="width:78%"></div></div><b>78</b></div>
                    <div class="score-line"><span>Resume match</span><div class="bar-track"><div class="bar-fill" style="width:92%"></div></div><b>92</b></div>
                  </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

        st.markdown('<div id="interview-setup"></div>', unsafe_allow_html=True)
        st.markdown(
            """
            <div class="section-heading">
              <span class="section-kicker">START PRACTICING</span>
              <h2>Make your next answer count</h2>
              <p>Sign in to your account or click <strong>Try Demo</strong> to explore the full mock
              interview studio immediately without registering.</p>
            </div>
            <div class="auth-gate-card">
              <h3>Ready to launch your AI mock interview?</h3>
              <p>Create a free account to sign in securely with your email and password, or use
              1-click Demo Mode for instant HR &amp; recruiter evaluation.</p>
            </div>
            """,
            unsafe_allow_html=True,
        )
        gate_c1, gate_c2, gate_c3 = st.columns(3, gap="medium")
        with gate_c1:
            if st.button("Log In", key="gate_login_btn", type="primary", use_container_width=True):
                navigate_auth("login")
        with gate_c2:
            if st.button("Create Account", key="gate_signup_btn", use_container_width=True):
                navigate_auth("signup")
        with gate_c3:
            if st.button("Try Demo (No Account Needed)", key="gate_demo_btn", use_container_width=True):
                enter_demo_mode()
    else:
        if auth_user.get("is_demo"):
            nav_brand, nav_badge, nav_create, nav_logout = st.columns(
                [1.8, 2.5, 1.15, 0.95],
                vertical_alignment="center",
            )
            with nav_brand:
                st.markdown(
                    '<div class="landing-brand">'
                    '<span class="brand-icon">H</span><span>HireMind <span style="color:#a5b4fc">AI</span></span>'
                    '</div>',
                    unsafe_allow_html=True,
                )
            with nav_badge:
                st.markdown(
                    '<div style="display:flex;justify-content:flex-end;">'
                    '<span class="account-pill"><span class="demo-dot"></span>Demo Mode · Full Access</span>'
                    '</div>',
                    unsafe_allow_html=True,
                )
            with nav_create:
                if st.button("Create Account", key="demo_bar_signup", type="primary", use_container_width=True):
                    logout_user("signup")
            with nav_logout:
                if st.button("Exit Demo", key="demo_bar_logout", use_container_width=True):
                    logout_user("landing")
        else:
            nav_brand, nav_badge, nav_logout = st.columns(
                [2.0, 3.3, 1.0],
                vertical_alignment="center",
            )
            with nav_brand:
                st.markdown(
                    '<div class="landing-brand">'
                    '<span class="brand-icon">H</span><span>HireMind <span style="color:#a5b4fc">AI</span></span>'
                    '</div>',
                    unsafe_allow_html=True,
                )
            with nav_badge:
                st.markdown(
                    f'<div style="display:flex;justify-content:flex-end;">'
                    f'<span class="account-pill">{auth_user["full_name"]} · {auth_user["email"]}</span>'
                    f'</div>',
                    unsafe_allow_html=True,
                )
            with nav_logout:
                if st.button("Sign Out", key="auth_bar_logout", use_container_width=True):
                    logout_user("landing")

        st.markdown('<div style="border-bottom:1px solid var(--border);margin:10px 0 22px;"></div>', unsafe_allow_html=True)

        if auth_user.get("is_demo"):
            st.markdown(
                """
                <div class="demo-banner">
                  <strong>Demo Mode active</strong> — You have full 1-click access to test resume
                  parsing, Text &amp; Video AI interviews, scorecard evaluation, and PDF report export.
                </div>
                """,
                unsafe_allow_html=True,
            )

        st.markdown('<div id="interview-setup"></div>', unsafe_allow_html=True)
        st.markdown(
            """
            <div class="section-heading">
              <span class="section-kicker">START PRACTICING</span>
              <h2>Make your next answer count</h2>
              <p>Set up a tailored mock interview in under a minute. Your resume is analyzed in memory
              and used only to personalize your session.</p>
            </div>
            """,
            unsafe_allow_html=True,
        )

        with st.container(border=True, key="landing-setup-card"):
            st.markdown(
                """
                <div class="setup-intro"><h3>Build your interview session</h3>
                <p>Add your details, upload a PDF resume, and choose how you want to practice.</p></div>
                """,
                unsafe_allow_html=True,
            )
            setup_left, setup_right = st.columns([1, 1], gap="large")
            with setup_left:
                st.markdown("**01 · Candidate details**")
                name = st.text_input(
                    "Candidate name",
                    placeholder="e.g. Alex Morgan",
                    key="candidate_name_input",
                )
                role = st.text_input(
                    "Target job role",
                    placeholder="e.g. Python Backend Developer",
                    key="target_role_input",
                )
                st.markdown('<p class="role-caption">QUICK SELECT A ROLE</p>', unsafe_allow_html=True)
                role_columns = st.columns(4)
                for role_column, suggested_role in zip(
                    role_columns,
                    ["Python Developer", "AI/ML Engineer", "Frontend Developer", "Data Analyst"],
                ):
                    with role_column:
                        st.button(
                            suggested_role,
                            key=f"role-chip-{suggested_role}",
                            on_click=set_target_role,
                            args=(suggested_role,),
                            use_container_width=True,
                        )

            with setup_right:
                st.markdown("**02 · Your resume**")
                resume_file = st.file_uploader(
                    "Drag and drop your resume PDF here",
                    type=["pdf"],
                    help="PDF only. Maximum file size: 5 MB.",
                    key="resume_pdf",
                )
                st.caption("PDF only · Up to 5 MB · Processed in memory")
                if resume_file:
                    st.success(f"{resume_file.name} is ready")

            st.markdown('<div id="interview-modes"></div>', unsafe_allow_html=True)
            st.markdown("**03 · Choose your interview mode**")
            mode_cards = st.columns(2, gap="medium")
            with mode_cards[0]:
                st.markdown(
                    '<div class="flow-card"><span class="step-index">TEXT CHAT</span>'
                    '<h3>Practice at your pace</h3><p>Answer tailored questions in a focused chat.</p></div>',
                    unsafe_allow_html=True,
                )
            with mode_cards[1]:
                st.markdown(
                    '<div class="flow-card"><span class="step-index">VIDEO AVATAR</span>'
                    '<h3>Practice face to face</h3><p>Speak naturally with an interactive AI interviewer.</p></div>',
                    unsafe_allow_html=True,
                )

            mode = st.radio(
                "Interview mode",
                ["Text interview", "Video interview"],
                horizontal=True,
                label_visibility="collapsed",
                key="interview_mode",
            )

            groq_source = get_secret_source("GROQ_API_KEY")
            bey_source = get_secret_source("BEYOND_PRESENCE_API_KEY")
            groq_configured = groq_source != "missing"
            bey_configured = bey_source != "missing"
            needs_key_attention = (not groq_configured) or (
                mode == "Video interview" and (not bey_configured or "bey_avatar_error" in st.session_state)
            )

            with st.expander(
                "API connection & keys",
                expanded=needs_key_attention,
            ):
                status_cols = st.columns(2)
                with status_cols[0]:
                    if groq_configured:
                        st.success(f"Groq API key detected ({groq_source})")
                    else:
                        st.error("Groq API key not found (GROQ_API_KEY)")
                with status_cols[1]:
                    if bey_configured:
                        st.success(f"Beyond Presence API key detected ({bey_source})")
                    else:
                        st.warning("Beyond Presence API key not found (BEYOND_PRESENCE_API_KEY)")

                st.caption(
                    "On Streamlit Community Cloud, add keys in Manage app -> Settings -> Secrets "
                    "using TOML format (GROQ_API_KEY = \"...\" and BEYOND_PRESENCE_API_KEY = \"...\"), "
                    "or paste session keys below to test immediately."
                )
                key_cols = st.columns(2)
                with key_cols[0]:
                    override_groq = st.text_input(
                        "Session Groq API key (optional override)",
                        type="password",
                        placeholder="gsk_...",
                        key="session_groq_key_input",
                    )
                with key_cols[1]:
                    override_bey = st.text_input(
                        "Session Beyond Presence API key (optional override)",
                        type="password",
                        placeholder="sk-...",
                        key="session_bey_key_input",
                    )

                if st.button("Apply & test API connections", key="test_api_connections"):
                    overrides = dict(st.session_state.get("api_key_overrides", {}))
                    if override_groq and override_groq.strip():
                        overrides["GROQ_API_KEY"] = override_groq.strip()
                    if override_bey and override_bey.strip():
                        overrides["BEYOND_PRESENCE_API_KEY"] = override_bey.strip()
                    st.session_state["api_key_overrides"] = overrides
                    st.session_state.pop("bey_avatars", None)
                    st.session_state.pop("bey_avatar_error", None)
                    sync_secrets_to_env(ROOT / ".env")

                    test_results = []
                    try:
                        GroqClient().test_connection()
                        test_results.append(("success", "Groq connected successfully."))
                    except Exception as exc:
                        test_results.append(("error", f"Groq connection failed: {exc}"))

                    if get_secret("BEYOND_PRESENCE_API_KEY"):
                        try:
                            loaded = BeyondPresenceClient().list_avatars()
                            st.session_state.bey_avatars = loaded
                            test_results.append(
                                ("success", f"Beyond Presence connected ({len(loaded)} avatars available).")
                            )
                        except Exception as exc:
                            st.session_state.bey_avatar_error = str(exc)
                            test_results.append(("error", f"Beyond Presence connection failed: {exc}"))
                    else:
                        test_results.append(("warning", "Beyond Presence key not set (required only for Video interview)."))
                    st.session_state["api_test_results"] = test_results
                    st.rerun()

                for level, msg in st.session_state.get("api_test_results", []):
                    getattr(st, level)(msg)

            selected_avatar_id = None
            if mode == "Video interview":
                if "bey_avatars" not in st.session_state and "bey_avatar_error" not in st.session_state:
                    try:
                        with st.spinner("Loading available avatars..."):
                            st.session_state.bey_avatars = BeyondPresenceClient().list_avatars()
                    except Exception as exc:
                        st.session_state.bey_avatar_error = str(exc)

                if "bey_avatar_error" in st.session_state:
                    st.error(f"Could not load Beyond Presence avatars: {st.session_state.bey_avatar_error}")
                    if st.button("Retry loading avatars", key="retry_avatars_error"):
                        st.session_state.pop("bey_avatar_error", None)
                        st.session_state.pop("bey_avatars", None)
                        sync_secrets_to_env(ROOT / ".env")
                        st.rerun()
                else:
                    avatars = st.session_state.bey_avatars
                    if not avatars:
                        st.warning(
                            "No available avatars were found in this Beyond Presence account. "
                            "Check your API key and account's available avatars."
                        )
                        if st.button("Retry loading avatars", key="retry_avatars_empty"):
                            st.session_state.pop("bey_avatars", None)
                            sync_secrets_to_env(ROOT / ".env")
                            st.rerun()
                    else:
                        avatar_labels = {
                            avatar["id"]: (
                                f"{avatar['name']} ({avatar.get('visibility', 'available')})"
                            )
                            for avatar in avatars
                        }
                        selected_avatar_id = st.selectbox(
                            "Choose your interviewer avatar",
                            options=list(avatar_labels),
                            format_func=lambda avatar_id: avatar_labels[avatar_id],
                        )

            if st.button(
                "Analyze Resume & Start Interview",
                type="primary",
                use_container_width=True,
            ):
                if not name or not name.strip():
                    st.error("Please enter your name.")
                elif not role or not role.strip():
                    st.error("Please enter a target job role.")
                elif resume_file is None:
                    st.error("Please upload your resume.")
                elif resume_file.size > 5 * 1024 * 1024:
                    st.error("Your PDF exceeds the 5 MB limit.")
                elif mode == "Video interview" and not selected_avatar_id:
                    st.error("Choose an available avatar before starting a video interview.")
                else:
                    try:
                        with st.spinner("Reading your resume..."):
                            resume_text = extract_text_from_pdf(resume_file)
                        groq = GroqClient()
                        st.session_state.groq = groq
                        st.session_state.resume_text = resume_text
                        st.session_state.candidate_name = name.strip()
                        st.session_state.target_role = role.strip()
                        st.session_state.mode = mode
                        st.session_state.messages = [
                            system_prompt(name.strip(), role.strip(), resume_text)
                        ]

                        first_question = None
                        if mode == "Text interview":
                            with st.spinner("Preparing your interviewer..."):
                                first_question = groq.chat(
                                    st.session_state.messages,
                                    max_tokens=180,
                                )
                        avatar_room = None
                        if mode == "Video interview":
                            with st.spinner("Preparing your selected avatar..."):
                                beyond = BeyondPresenceClient()
                                agent = beyond.create_interview_agent(
                                    selected_avatar_id,
                                    name.strip(),
                                    role.strip(),
                                    resume_text=resume_text,
                                )
                                avatar_room = beyond.get_agent_url(agent["id"])
                            st.session_state.avatar_agent_id = agent["id"]
                            st.session_state.selected_avatar_name = next(
                                avatar["name"]
                                for avatar in st.session_state.bey_avatars
                                if avatar["id"] == selected_avatar_id
                            )
                        if first_question:
                            st.session_state.messages.append(
                                {"role": "assistant", "content": first_question}
                            )
                        st.session_state.avatar_room = avatar_room
                        st.session_state.question_count = 1 if first_question else 0
                        st.session_state.stage = "interview"
                        st.rerun()
                    except ValueError as exc:
                        st.error(str(exc))
                    except Exception as exc:
                        st.error(f"We couldn't start the interview: {exc}")

    st.markdown('<div id="how-it-works"></div>', unsafe_allow_html=True)
    st.markdown(
        """
        <div class="section section-heading">
          <span class="section-kicker">SIMPLE BY DESIGN</span>
          <h2>How it works</h2>
          <p>From resume to actionable feedback in four simple steps.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )
    step_columns = st.columns(4, gap="medium")
    steps = [
        ("01", "Enter your details", "Tell us your name and the role you want."),
        ("02", "Upload your resume", "Share a PDF so questions can match your experience."),
        ("03", "Choose your mode", "Practice in text chat or with a video avatar."),
        ("04", "Get your scorecard", "Review scores, strengths, and next steps."),
    ]
    for column, (number, title, description) in zip(step_columns, steps):
        with column:
            st.markdown(
                f'<div class="flow-card"><span class="step-index">STEP {number}</span>'
                f'<h3>{title}</h3><p>{description}</p></div>',
                unsafe_allow_html=True,
            )

    st.markdown('<div id="features"></div>', unsafe_allow_html=True)
    st.markdown(
        """
        <div class="section section-heading">
          <span class="section-kicker">MADE FOR YOUR NEXT MOVE</span>
          <h2>Practice that moves you forward</h2>
        </div>
        """,
        unsafe_allow_html=True,
    )
    feature_columns = st.columns(3, gap="medium")
    features = [
        ("R", "Resume-aware questions", "Questions are tailored to your projects, skills, and target role."),
        ("2", "Two ways to practice", "Choose fast text chat or a realistic Beyond Presence video interview."),
        ("S", "An actionable scorecard", "See your strengths, improvement areas, and clear next steps."),
    ]
    for column, (icon, title, description) in zip(feature_columns, features):
        with column:
            st.markdown(
                f'<div class="feature-card"><div class="feature-icon">{icon}</div>'
                f'<h3>{title}</h3><p>{description}</p></div>',
                unsafe_allow_html=True,
            )

    st.markdown(
        f"""
        <footer class="landing-footer">
          <span>© {date.today().year} HireMind AI · Built to help you show up ready.</span>
          <span class="tech-tags"><span>Python</span><span>Groq</span><span>Beyond Presence</span></span>
        </footer>
        """,
        unsafe_allow_html=True,
    )

elif stage == "interview":
    name = st.session_state.candidate_name
    role = st.session_state.target_role
    mode = st.session_state.mode

    top = st.columns([1, 3, 1])
    with top[0]:
        st.caption(f"Candidate · {name}")
    with top[1]:
        if mode == "Text interview":
            st.progress(
                st.session_state.question_count / 5,
                text=f"Question {st.session_state.question_count} of 5",
            )
        else:
            st.caption("Live voice interview · about five questions")
    with top[2]:
        finish_label = "End interview" if mode == "Text interview" else "Finish call & score"
        if st.button(finish_label):
            if mode == "Video interview":
                try:
                    with st.spinner("Retrieving your avatar interview transcript..."):
                        transcript = BeyondPresenceClient().get_transcript(
                            st.session_state.avatar_agent_id
                        )
                    if not transcript:
                        st.error(
                            "No spoken answers were recorded. Complete the call in the avatar "
                            "window, then try again."
                        )
                    else:
                        st.session_state.messages = transcript
                        st.session_state.question_count = sum(
                            message["role"] == "user" for message in transcript
                        )
                        st.session_state.stage = "evaluation"
                        st.rerun()
                except Exception as exc:
                    st.error(f"Could not retrieve the avatar transcript: {exc}")
            else:
                st.session_state.stage = "evaluation"
                st.rerun()

    st.markdown(f"### Mock interview · {role}")
    if mode == "Video interview":
        room_url = st.session_state.get("avatar_room")
        if room_url:
            avatar_name = st.session_state.get("selected_avatar_name", "AI interviewer")
            st.markdown(f"#### Interviewer avatar · {avatar_name}")
            st.markdown(
                f'<iframe src="{room_url}" width="100%" height="720" '
                'allow="camera; microphone; autoplay; fullscreen; display-capture; encrypted-media" '
                'allowfullscreen '
                'style="width:100%;height:min(78vh, 760px);min-height:600px;'
                'border:0;border-radius:14px"></iframe>',
                unsafe_allow_html=True,
            )
            st.link_button("Open avatar interview in a new tab", room_url)
            st.info(
                "Have the voice conversation in the avatar window (or open it in a new tab if your "
                "browser blocks embedded mic/camera access). When you finish, "
                "click **Finish call & score** to evaluate its transcript."
            )
        else:
            st.warning(
                "This video interview has no connected avatar. Start a new interview, "
                "choose an available avatar, and check any setup error shown there."
            )
            if st.button("Start a new interview", key="restart_without_avatar"):
                reset_interview()
                st.rerun()

        with st.expander("Interview guide"):
            st.markdown("- Use the STAR method")
            st.markdown("- Reference your resume")
            st.markdown("- Explain trade-offs")
            st.markdown("- Ask clarifying questions")
    else:
        chat_col, side_col = st.columns([3, 1], gap="large")

        with chat_col:
            for message in st.session_state.messages:
                if not (message.get("content") or "").strip():
                    continue
                if message["role"] == "assistant":
                    with st.chat_message("assistant", avatar="🤖"):
                        st.markdown(message["content"])
                elif message["role"] == "user":
                    with st.chat_message("user", avatar="🧑"):
                        st.markdown(message["content"])

            answer = st.chat_input("Type your answer...")
            if answer:
                st.session_state.messages.append({"role": "user", "content": answer})
                process_answer(answer)

        with side_col:
            with st.container(border=True):
                st.markdown("#### Interview guide")
                st.markdown("- Use the STAR method")
                st.markdown("- Reference your resume")
                st.markdown("- Explain trade-offs")
                st.markdown("- Ask clarifying questions")

elif stage == "evaluation":
    if st.session_state.evaluation is None:
        try:
            transcript = [
                message for message in st.session_state.messages
                if message["role"] in ("assistant", "user")
            ]
            with st.spinner("Building your scorecard..."):
                evaluation = st.session_state.groq.evaluate(
                    st.session_state.target_role,
                    transcript,
                    st.session_state.resume_text,
                )
            st.session_state.evaluation = evaluation
        except Exception as exc:
            st.error(f"We couldn't complete evaluation: {exc}")
            if st.button("Back to setup"):
                reset_interview()
                st.rerun()
            st.stop()

    evaluation = st.session_state.evaluation
    st.markdown("## Your performance")
    score_col, detail_col = st.columns([1, 2.2], gap="large")

    with score_col:
        score = max(0, min(100, int(evaluation["overall_score"])))
        st.markdown(
            f'<div class="score-ring" style="--score:{score}%">'
            f'<div class="score-inner"><span style="font-size:34px;font-weight:800;color:#18243a">'
            f'{score}</span><span style="color:#7b8190">out of 100</span></div></div>',
            unsafe_allow_html=True,
        )

    with detail_col:
        st.markdown("### Final verdict")
        st.info(evaluation["final_verdict"])

    m1, m2, m3 = st.columns(3)
    resume_score = evaluation.get("resume_alignment_score", evaluation.get("resume_alignment", "--"))
    with m1:
        st.metric("Technical accuracy", f"{evaluation['technical_score']} / 100")
    with m2:
        st.metric("Communication", f"{evaluation['communication_score']} / 100")
    with m3:
        st.metric("Resume alignment", f"{resume_score} / 100")

    left, right = st.columns(2, gap="large")
    with left:
        st.markdown("#### Key strengths")
        for item in evaluation["strengths"]:
            st.success(item)
    with right:
        st.markdown("#### Areas to improve")
        for item in evaluation["improvements"]:
            st.warning(item)

    pdf = build_scorecard_pdf(
        st.session_state.candidate_name,
        st.session_state.target_role,
        evaluation,
    )
    action1, action2 = st.columns(2)
    with action1:
        st.download_button(
            "Download PDF report",
            data=pdf,
            file_name="ai_interview_scorecard.pdf",
            mime="application/pdf",
            use_container_width=True,
        )
    with action2:
        if st.button("Practice again", use_container_width=True):
            reset_interview()
            st.rerun()
