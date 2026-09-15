import os
import logging
from html import escape
from datetime import datetime

import streamlit as st
import pyotp
from cryptography.fernet import Fernet

from database import authenticate_user, get_2fa_info

# Generated once when Python imports this module — stable for the lifetime
# of the process. Intentionally NOT stable across process restarts (e.g.
# after a file-save reload during dev). For a portfolio demo this is fine;
# in production, always set the ENCRYPTION_KEY env var.
_DEV_KEY: str = Fernet.generate_key().decode()


def get_encryption_key() -> str:
    """Return the Fernet encryption key.
    Uses ENCRYPTION_KEY env var when set (production / HF Spaces secret).
    Falls back to a per-process key for local dev — good enough for a demo.
    """
    return os.environ.get("ENCRYPTION_KEY", _DEV_KEY)


SESSION_DEFAULTS: dict = {
    "logged_in": False,
    "username": "",
    "user_id": None,
    "redirect_to": "app.py",
    "last_activity": None,  # Sentinel — set to datetime.now() per-session in init_session_state
    "theme": "light",
    "notifications": [],
    "2fa_secret": None,
    "2fa_enabled": False,
}


def init_session_state() -> None:
    for key, value in SESSION_DEFAULTS.items():
        if key not in st.session_state:
            st.session_state[key] = value
    # Always set a live timestamp — never use the None sentinel or a frozen import-time value
    if st.session_state.last_activity is None:
        st.session_state.last_activity = datetime.now()


def push_notification(kind: str, message: str) -> None:
    st.session_state.notifications.append({"type": kind, "message": message})


def display_notifications() -> None:
    for notif in st.session_state.notifications:
        if notif["type"] == "success":
            st.success(notif["message"])
        elif notif["type"] == "warning":
            st.warning(notif["message"])
        elif notif["type"] == "error":
            st.error(notif["message"])
    st.session_state.notifications = []


def render_login_form() -> None:
    st.markdown(
        """
        <div class="auth-card-heading">
            <div class="auth-kicker">Member access</div>
            <h2>Welcome back</h2>
            <p>Sign in to run a screening and keep your health insights in one place.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )
    with st.form("quick_login", clear_on_submit=True):
        username = st.text_input("Username", placeholder="Enter your username", key="quick_username")
        password = st.text_input("Password", type="password", placeholder="Enter your password", key="quick_password")
        tfa_code = st.text_input(
            "Authenticator code (if enabled)",
            placeholder="6-digit code",
            key="2fa_code_login",
            max_chars=6,
        )
        col1, col2 = st.columns(2)
        with col1:
            submitted = st.form_submit_button("Log In", use_container_width=True, type="primary")
        with col2:
            go_signup = st.form_submit_button("Sign Up", use_container_width=True)
        if submitted:
            _handle_login(username, password, tfa_code)
        if go_signup:
            st.switch_page("pages/login.py")


def verify_login_credentials(username: str, password: str, tfa_code: str | None):
    """Authenticate credentials and verify a user's persisted 2FA setting.

    Returns ``(user, None)`` on success or ``(None, message)`` on failure so
    both login surfaces use the same security rules.
    """
    user = authenticate_user(username, password)
    if not user:
        return None, "Invalid username or password."

    tfa_enabled, tfa_secret = get_2fa_info(user[0])
    if tfa_enabled:
        if not tfa_code:
            return None, "Enter the 6-digit authenticator code to continue."
        if not tfa_secret or not pyotp.TOTP(tfa_secret).verify(tfa_code.strip()):
            return None, "Invalid authenticator code."
    return user, None


def start_authenticated_session(user, username: str) -> None:
    """Populate session state after credentials have been verified."""
    tfa_enabled, tfa_secret = get_2fa_info(user[0])
    st.session_state["2fa_enabled"] = bool(tfa_enabled)
    st.session_state["2fa_secret"] = tfa_secret
    st.session_state.logged_in = True
    st.session_state.username = username.strip()
    st.session_state.user_id = user[0]
    st.session_state.last_activity = datetime.now()
    st.session_state.theme = user[4] if user[4] else "light"


def _handle_login(username: str, password: str, tfa_code: str | None) -> None:
    try:
        user, error = verify_login_credentials(username, password, tfa_code)
        if error:
            st.error(error)
            logging.warning("Failed login for %s: %s", username, error)
            return
        start_authenticated_session(user, username)
        push_notification("success", f"Welcome back, {username}!")
        logging.info("User %s logged in", username)
        redirect = st.session_state.redirect_to
        if redirect and redirect != "app.py":
            st.switch_page(redirect)
        else:
            st.rerun()
    except Exception as exc:
        st.error(f"Login error: {exc}")
        logging.error("Login error for %s: %s", username, exc)


def render_logout_button() -> None:
    display_name = escape(str(st.session_state.username))
    st.markdown(
        f"<div class='session-bar'><span class='session-status'>● Active session</span><span>Signed in as <strong>{display_name}</strong></span></div>",
        unsafe_allow_html=True,
    )
    if st.button("Log out", key="logout_button", use_container_width=True):
        handle_logout()


def handle_logout() -> None:
    st.session_state.logged_in = False
    st.session_state.username = ""
    st.session_state.user_id = None
    st.session_state.redirect_to = "app.py"
    push_notification("success", "Logged out successfully.")
    logging.info("User logged out")
    st.rerun()
