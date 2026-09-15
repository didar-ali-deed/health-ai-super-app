import streamlit as st

st.set_page_config(
    page_title="Parkinson's Detection - Health AI Super App",
    layout="wide",
    initial_sidebar_state="collapsed",
)

from auth import init_session_state
from pages.speech_analysis.speech_app import run_speech_app
from layout import apply_custom_css, render_footer, render_header
from utils import check_session_timeout

init_session_state()
check_session_timeout()
apply_custom_css(st.session_state.get("theme", "light"))
render_header()
st.session_state.header_rendered = True

if not st.session_state.logged_in:
    st.warning("Please log in to use the Parkinson's Detection service.")
    st.session_state.redirect_to = "pages/parkinsons.py"
    if st.button("Log in to Access", type="primary"):
        st.switch_page("pages/login.py")
else:
    st.session_state.footer_rendered = True
    run_speech_app()
    # Keep session alive during analysis
    import datetime as _dt
    st.session_state.last_activity = _dt.datetime.now()

render_footer()
