from typing import Callable

import streamlit as st

from utils.auth import authenticate_user, create_account


AUTH_PAGE_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');
:root {
  --auth-bg: #f3f7ff;
  --auth-card: #ffffff;
  --auth-blue: #2563eb;
  --auth-blue-dark: #1d4ed8;
  --auth-indigo: #4f46e5;
  --auth-ink: #0f172a;
  --auth-muted: #64748b;
  --auth-border: #dbeafe;
}
[data-testid="stAppViewContainer"], [data-testid="stMain"] {
  background: linear-gradient(180deg, #eef4ff 0%, #f8fafc 55%, #ffffff 100%) !important;
  color: var(--auth-ink) !important;
  font-family: Inter, system-ui, sans-serif !important;
}
[data-testid="stHeader"] {
  background: rgba(238, 244, 255, 0.85) !important;
}
#MainMenu, [data-testid="stFooter"] {
  visibility: hidden;
}
.block-container {
  max-width: 1060px !important;
  padding: 1.25rem 1.5rem 3.5rem !important;
}
.auth-brand {
  display: flex;
  align-items: center;
  gap: 11px;
  color: var(--auth-ink);
  font-size: 19px;
  font-weight: 800;
  letter-spacing: -0.02em;
}
.auth-brand-icon {
  display: grid;
  place-items: center;
  width: 38px;
  height: 38px;
  border-radius: 11px;
  color: #ffffff;
  font-weight: 800;
  font-size: 17px;
  background: linear-gradient(135deg, #2563eb, #4f46e5);
  box-shadow: 0 8px 20px rgba(37, 99, 235, 0.25);
}
.auth-brand span b {
  color: #2563eb;
}
.auth-showcase {
  height: 100%;
  min-height: 540px;
  padding: 38px 34px;
  border-radius: 22px;
  color: #ffffff;
  background: linear-gradient(145deg, #1e3a8a 0%, #2563eb 54%, #4f46e5 100%);
  box-shadow: 0 24px 60px rgba(37, 99, 235, 0.22);
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  position: relative;
  overflow: hidden;
}
.auth-showcase::before {
  content: "";
  position: absolute;
  width: 280px;
  height: 280px;
  top: -90px;
  right: -80px;
  border-radius: 50%;
  background: radial-gradient(circle, rgba(255,255,255,0.18) 0%, rgba(255,255,255,0) 70%);
  pointer-events: none;
}
.auth-pill {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  padding: 6px 12px;
  border-radius: 999px;
  background: rgba(255, 255, 255, 0.16);
  border: 1px solid rgba(255, 255, 255, 0.24);
  font-size: 11px;
  font-weight: 700;
  letter-spacing: 0.08em;
  text-transform: uppercase;
  color: #eff6ff;
  width: fit-content;
}
.auth-showcase h1 {
  margin: 22px 0 14px;
  font-size: 34px;
  line-height: 1.14;
  letter-spacing: -0.04em;
  font-weight: 800;
  color: #ffffff;
}
.auth-showcase p.auth-lead {
  margin: 0 0 26px;
  font-size: 14px;
  line-height: 1.7;
  color: rgba(239, 246, 255, 0.9);
}
.auth-feature-list {
  display: grid;
  gap: 13px;
  margin-bottom: 24px;
}
.auth-feature-item {
  display: flex;
  align-items: flex-start;
  gap: 12px;
  padding: 13px 14px;
  border-radius: 14px;
  background: rgba(255, 255, 255, 0.11);
  border: 1px solid rgba(255, 255, 255, 0.16);
}
.auth-feature-badge {
  flex-shrink: 0;
  width: 28px;
  height: 28px;
  border-radius: 8px;
  background: rgba(255, 255, 255, 0.2);
  display: grid;
  place-items: center;
  font-size: 13px;
  font-weight: 800;
  color: #ffffff;
}
.auth-feature-item h4 {
  margin: 0;
  font-size: 13px;
  font-weight: 700;
  color: #ffffff;
}
.auth-feature-item p {
  margin: 3px 0 0;
  font-size: 12px;
  line-height: 1.5;
  color: rgba(239, 246, 255, 0.86);
}
.auth-showcase-foot {
  padding-top: 16px;
  border-top: 1px solid rgba(255, 255, 255, 0.18);
  font-size: 12px;
  color: rgba(239, 246, 255, 0.85);
}
.st-key-auth-form-card {
  background: #ffffff !important;
  border: 1px solid #dbeafe !important;
  border-radius: 22px !important;
  padding: 32px 30px 26px !important;
  box-shadow: 0 20px 50px rgba(15, 23, 42, 0.07) !important;
}
.auth-form-header {
  margin-bottom: 18px;
}
.auth-form-header h2 {
  margin: 0;
  font-size: 26px;
  font-weight: 800;
  letter-spacing: -0.03em;
  color: #0f172a;
}
.auth-form-header p {
  margin: 6px 0 0;
  font-size: 13px;
  color: #64748b;
  line-height: 1.6;
}
[data-testid="stTextInput"] label {
  color: #1e293b !important;
  font-weight: 600 !important;
  font-size: 13px !important;
}
[data-testid="stTextInput"] input {
  color: #0f172a !important;
  background: #ffffff !important;
  border: 1px solid #cbd5e1 !important;
  border-radius: 10px !important;
  padding: 0.6rem 0.75rem !important;
}
[data-testid="stTextInput"] input::placeholder {
  color: #94a3b8 !important;
}
[data-testid="stTextInput"] input:focus {
  border-color: #2563eb !important;
  box-shadow: 0 0 0 2px rgba(37, 99, 235, 0.18) !important;
}
[data-testid="stForm"] {
  border: 0 !important;
  padding: 0 !important;
}
[data-testid="stFormSubmitButton"] > button {
  width: 100% !important;
  border: 0 !important;
  border-radius: 10px !important;
  padding: 0.65rem 1rem !important;
  font-weight: 700 !important;
  color: #ffffff !important;
  background: linear-gradient(110deg, #2563eb, #4f46e5) !important;
  box-shadow: 0 10px 24px rgba(37, 99, 235, 0.22) !important;
}
[data-testid="stFormSubmitButton"] > button:hover {
  background: linear-gradient(110deg, #1d4ed8, #4338ca) !important;
  color: #ffffff !important;
}
[data-testid="stButton"] > button {
  border-radius: 10px !important;
  border: 1px solid #cbd5e1 !important;
  background: #ffffff !important;
  color: #1e293b !important;
  font-weight: 600 !important;
}
[data-testid="stButton"] > button:hover {
  border-color: #2563eb !important;
  color: #2563eb !important;
  background: #eff6ff !important;
}
[data-testid="stButton"] > button[kind="primary"] {
  border: 0 !important;
  color: #ffffff !important;
  background: linear-gradient(110deg, #2563eb, #4f46e5) !important;
}
.auth-divider {
  display: flex;
  align-items: center;
  gap: 12px;
  margin: 18px 0 14px;
  color: #94a3b8;
  font-size: 11px;
  font-weight: 600;
  letter-spacing: 0.08em;
  text-transform: uppercase;
}
.auth-divider::before, .auth-divider::after {
  content: "";
  flex: 1;
  height: 1px;
  background: #e2e8f0;
}
.demo-callout {
  padding: 14px 16px;
  border-radius: 14px;
  background: #eff6ff;
  border: 1px solid #bfdbfe;
  margin-bottom: 12px;
}
.demo-callout-title {
  font-size: 13px;
  font-weight: 700;
  color: #1e3a8a;
  margin: 0;
}
.demo-callout-desc {
  font-size: 12px;
  color: #3b5998;
  margin: 4px 0 0;
  line-height: 1.5;
}
.auth-switch-note {
  margin-top: 14px;
  text-align: center;
  font-size: 13px;
  color: #64748b;
}
@media (max-width: 760px) {
  .auth-showcase {
    min-height: auto;
    padding: 26px 22px;
  }
  .auth-showcase h1 {
    font-size: 27px;
  }
  .st-key-auth-form-card {
    padding: 24px 18px 20px !important;
  }
}
</style>
"""


def _render_top_nav(
    current_view: str,
    on_navigate: Callable[[str], None],
) -> None:
    nav_left, nav_mid, nav_right = st.columns([3, 1.3, 1.3], vertical_alignment="center")
    with nav_left:
        st.markdown(
            '<div class="auth-brand"><span class="auth-brand-icon">H</span>'
            '<span>HireMind <b>AI</b></span></div>',
            unsafe_allow_html=True,
        )
    with nav_mid:
        if st.button("← Back to Home", key=f"auth_home_{current_view}", use_container_width=True):
            on_navigate("landing")
    with nav_right:
        if current_view == "login":
            if st.button("Create Account", key="auth_nav_signup", type="primary", use_container_width=True):
                on_navigate("signup")
        else:
            if st.button("Log In", key="auth_nav_login", type="primary", use_container_width=True):
                on_navigate("login")
    st.markdown("<div style='height:18px'></div>", unsafe_allow_html=True)


def _render_showcase_panel(mode: str) -> None:
    if mode == "login":
        pill = "WELCOME BACK"
        heading = "Practice smarter.<br>Walk in ready."
        lead = (
            "Sign in to run resume-tailored mock interviews in text or live video "
            "avatar mode and download your performance scorecard."
        )
    else:
        pill = "CREATE YOUR FREE ACCOUNT"
        heading = "Ace your next tech interview with confidence."
        lead = (
            "Set up your account in seconds to practice role-specific technical and "
            "behavioral interviews powered by Groq and Beyond Presence."
        )

    st.markdown(
        f"""
        <div class="auth-showcase">
          <div>
            <span class="auth-pill">{pill}</span>
            <h1>{heading}</h1>
            <p class="auth-lead">{lead}</p>
            <div class="auth-feature-list">
              <div class="auth-feature-item">
                <div class="auth-feature-badge">01</div>
                <div>
                  <h4>Resume-Aware Questioning</h4>
                  <p>Upload your PDF resume to get tailored technical &amp; behavioral follow-ups.</p>
                </div>
              </div>
              <div class="auth-feature-item">
                <div class="auth-feature-badge">02</div>
                <div>
                  <h4>Text Chat &amp; Live Video Avatar</h4>
                  <p>Choose fast text practice or face-to-face voice interviews with an AI avatar.</p>
                </div>
              </div>
              <div class="auth-feature-item">
                <div class="auth-feature-badge">03</div>
                <div>
                  <h4>Structured Scorecard &amp; PDF Export</h4>
                  <p>Receive technical, communication, and resume-alignment scores instantly.</p>
                </div>
              </div>
            </div>
          </div>
          <div class="auth-showcase-foot">
            Secured with salted PBKDF2 password hashing · Instant 1-click Demo available for HR &amp; reviewers
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_login_page(
    on_login_success: Callable[[dict], None],
    on_try_demo: Callable[[], None],
    on_navigate: Callable[[str], None],
) -> None:
    st.markdown(AUTH_PAGE_CSS, unsafe_allow_html=True)
    _render_top_nav("login", on_navigate)

    left_col, right_col = st.columns([1.02, 0.98], gap="large")
    with left_col:
        _render_showcase_panel("login")

    with right_col:
        with st.container(border=True, key="auth-form-card"):
            st.markdown(
                """
                <div class="auth-form-header">
                  <h2>Log in to HireMind AI</h2>
                  <p>Enter your registered email and password to access your mock interview studio.</p>
                </div>
                """,
                unsafe_allow_html=True,
            )

            notice = st.session_state.pop("auth_notice", None)
            if notice:
                st.success(notice)

            prefill_email = st.session_state.get("prefill_login_email", "")

            with st.form("login_form", clear_on_submit=False):
                email = st.text_input(
                    "Email address",
                    value=prefill_email,
                    placeholder="you@example.com",
                    key="login_email_input",
                )
                password = st.text_input(
                    "Password",
                    type="password",
                    placeholder="Enter your password",
                    key="login_password_input",
                )
                submitted = st.form_submit_button("Log In", use_container_width=True)

            if submitted:
                ok, message, user = authenticate_user(email, password)
                if ok and user:
                    st.session_state.pop("prefill_login_email", None)
                    on_login_success(user)
                else:
                    st.error(message)

            st.markdown('<div class="auth-divider">or preview instantly</div>', unsafe_allow_html=True)
            st.markdown(
                """
                <div class="demo-callout">
                  <p class="demo-callout-title">HR / Recruiter Quick Preview</p>
                  <p class="demo-callout-desc">
                    Test the entire interview platform in one click — no account or sign-up required.
                  </p>
                </div>
                """,
                unsafe_allow_html=True,
            )
            if st.button(
                "Try Demo (1-Click Access)",
                key="login_try_demo_btn",
                use_container_width=True,
            ):
                on_try_demo()

            st.markdown(
                '<p class="auth-switch-note">Don\'t have an account yet?</p>',
                unsafe_allow_html=True,
            )
            if st.button(
                "Create a free account",
                key="login_to_signup_btn",
                use_container_width=True,
            ):
                on_navigate("signup")


def render_signup_page(
    on_signup_success: Callable[[dict, str], None],
    on_try_demo: Callable[[], None],
    on_navigate: Callable[[str], None],
) -> None:
    st.markdown(AUTH_PAGE_CSS, unsafe_allow_html=True)
    _render_top_nav("signup", on_navigate)

    left_col, right_col = st.columns([1.02, 0.98], gap="large")
    with left_col:
        _render_showcase_panel("signup")

    with right_col:
        with st.container(border=True, key="auth-form-card"):
            st.markdown(
                """
                <div class="auth-form-header">
                  <h2>Create your account</h2>
                  <p>Sign up to save your account and access tailored AI mock interviews.</p>
                </div>
                """,
                unsafe_allow_html=True,
            )

            with st.form("signup_form", clear_on_submit=False):
                full_name = st.text_input(
                    "Full name",
                    placeholder="e.g. Alex Morgan",
                    key="signup_name_input",
                )
                email = st.text_input(
                    "Email address",
                    placeholder="you@example.com",
                    key="signup_email_input",
                )
                password = st.text_input(
                    "Password",
                    type="password",
                    placeholder="At least 8 characters (letters + numbers)",
                    key="signup_password_input",
                )
                confirm_password = st.text_input(
                    "Confirm password",
                    type="password",
                    placeholder="Re-enter your password",
                    key="signup_confirm_password_input",
                )
                submitted = st.form_submit_button("Create Account", use_container_width=True)

            if submitted:
                ok, message, user = create_account(
                    full_name,
                    email,
                    password,
                    confirm_password,
                )
                if ok and user:
                    on_signup_success(user, message)
                else:
                    st.error(message)

            st.markdown('<div class="auth-divider">or</div>', unsafe_allow_html=True)
            if st.button(
                "Try Demo without creating an account",
                key="signup_try_demo_btn",
                use_container_width=True,
            ):
                on_try_demo()

            st.markdown(
                '<p class="auth-switch-note">Already have an account?</p>',
                unsafe_allow_html=True,
            )
            if st.button(
                "Log In to existing account",
                key="signup_to_login_btn",
                use_container_width=True,
            ):
                on_navigate("login")
