import streamlit as st
import numpy as np
import joblib
import tensorflow as tf
import librosa
import pandas as pd
from datetime import datetime
import json
import os
import logging
from layout import apply_custom_css, render_header, render_footer
from database import save_prediction, get_user_predictions

# Configure logging
logging.basicConfig(
    filename='app.log',
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)

# Parkinson's voice inference is intentionally disabled.
# The available model expects biomedical voice measurements from the
# training dataset; generic audio proxies are not equivalent.

# Initialize session state
def initialize_session_state():
    defaults = {
        "logged_in": False,
        "username": "",
        "user_id": None,
        "redirect_to": "app.py",
        "theme": "light",
        "page_transition": False,
        "header_rendered": False,
        "footer_rendered": False,
        "reset": False,
        "show_details": False
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value

# Streamlit app
def run_speech_app():
    initialize_session_state()

    # Apply CSS
    try:
        apply_custom_css(st.session_state.theme)
    except Exception as e:
        st.error(f"Error applying CSS: {e}")
        logging.error(f"CSS application failed: {e}")

    # Check authentication
    if not st.session_state.logged_in:
        st.warning("Please log in to use the Parkinson’s Detection service.")
        st.session_state.redirect_to = "pages/parkinsons.py"
        if st.button("Log in", key="login_button", use_container_width=True):
            st.session_state.page_transition = True
            st.switch_page("pages/login.py")
        logging.info("Unauthenticated access attempt to Parkinson’s Detection")
        return

    # Render header only if not rendered by parkinsons.py
    if not st.session_state.header_rendered:
        try:
            render_header()
            st.session_state.header_rendered = True
        except Exception as e:
            st.error(f"Error rendering header: {e}")
            logging.error(f"Header rendering failed: {e}")

    # Main container
    with st.container():
        st.markdown(
            """
            <div class="page-transition" role="main" aria-label="Parkinson’s Detection Page">
                <h1 style='text-align: center; font-size: 2.5rem; margin-bottom: 1rem;'>Parkinson’s Voice Experiment (Disabled)</h1>
                <p style='text-align: center; font-size: 1.2rem; max-width: 700px; margin: 0 auto 2rem;'>This experimental feature is unavailable pending validated, training-compatible voice feature extraction.</p>
            </div>
            """,
            unsafe_allow_html=True
        )

        # Model metrics
        if os.path.exists("static/parkinsons_metrics.json"):
            try:
                with open("static/parkinsons_metrics.json") as f:
                    metrics = json.load(f)
                st.markdown(
                    f"""
                    <div class="card" style='text-align: center; margin-bottom: 2rem;'>
                        <p class="badge">Model Performance</p>
                        <p style='font-weight: 600; font-size: 1.1rem;'>Test Accuracy: {metrics['test_accuracy']:.2%}</p>
                    </div>
                    """,
                    unsafe_allow_html=True
                )
            except Exception as e:
                st.warning("Unable to load model metrics.")
                logging.error(f"Error loading parkinsons_metrics.json: {e}")

        st.warning(
            "Parkinson's voice analysis is currently disabled. The model was trained "
            "on biomedical voice measurements that this application cannot reliably "
            "derive from an uploaded recording."
        )
        st.info(
            "No prediction is generated or saved. The existing model accuracy applies "
            "only to the tabular dataset experiment, not to uploaded audio."
        )

        # Prediction history
        if st.session_state.logged_in and st.session_state.user_id:
            with st.expander("Legacy experimental records (not valid screening results)", expanded=False):
                try:
                    history = get_user_predictions(st.session_state.user_id, prediction_type="Parkinson’s")
                    if not history.empty:
                        st.dataframe(
                            history[["timestamp", "outcome", "probability"]].sort_values(by="timestamp", ascending=False),
                            use_container_width=True,
                            hide_index=True,
                            column_config={
                                "timestamp": "Date & Time",
                                "outcome": "Result",
                                "probability": st.column_config.NumberColumn("Confidence (%)", format="%.2f")
                            }
                        )
                    else:
                        st.info("No prediction history available.")
                except Exception as e:
                    st.warning("Unable to load prediction history.")
                    logging.error(f"Error loading prediction history: {e}")

    # Render footer only if not rendered by parkinsons.py
    if not st.session_state.footer_rendered:
        try:
            render_footer()
            st.session_state.footer_rendered = True
        except Exception as e:
            st.error(f"Error rendering footer: {e}")
            logging.error(f"Footer rendering failed: {e}")

if __name__ == "__main__":
    run_speech_app()