import streamlit as st
import os
import base64

def apply_custom_css(theme="light"):
    """Applies custom CSS from `style.css` and handles light/dark mode."""
    st.markdown("""
            <link href="https://fonts.googleapis.com/css2?family=Poppins:wght@400;500;600;700&display=swap" rel="stylesheet">
            """, unsafe_allow_html=True)
    css_path = "style.css"
    try:
        if os.path.exists(css_path):
            with open(css_path) as f:
                css = f.read()
            st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)
            # Inject data-theme onto <body> so [data-theme="dark"] CSS selectors activate
            theme_attr = theme if theme in ("light", "dark") else "light"
            st.markdown(
                f"<script>document.body.setAttribute('data-theme', '{theme_attr}');</script>",
                unsafe_allow_html=True,
            )
        else:
            st.warning("Custom CSS file not found.")
    except Exception as e:
        st.error(f"CSS load error: {e}")

def render_header():
    """Render the brand header and functional Streamlit navigation."""
    logo_path = "static/Logo.png"
    fallback_logo = "https://cdn-icons-png.flaticon.com/512/1489/1489730.png"

    if os.path.exists(logo_path):
        with open(logo_path, "rb") as img:
            logo_base64 = base64.b64encode(img.read()).decode("utf-8")
            logo_src = f"data:image/png;base64,{logo_base64}"
    else:
        logo_src = fallback_logo

    st.markdown(f"""
    <header class="app-header" role="banner">
        <div class="logo-container">
            <img src="{logo_src}" alt="Logo" class="logo">
            <div>
                <span class="brand-name">Health AI</span>
                <span class="brand-subtitle">Didar AI/ML Solutions</span>
            </div>
        </div>
    </header>
    """, unsafe_allow_html=True)

    # Native page links remain keyboard accessible and work reliably across
    # Streamlit versions. The old HTML spans looked like navigation but did
    # not actually take the user anywhere.
    links = [
        ("app.py", "Home", "🏠"),
        ("pages/diabetes.py", "Diabetes", "🩺"),
        ("pages/parkinsons.py", "Parkinson's", "🎙️"),
        ("pages/pneumonia.py", "Pneumonia", "🫁"),
        ("pages/about.py", "About", "ℹ️"),
        ("pages/contact.py", "Contact", "✉️"),
    ]
    if not st.session_state.get("logged_in"):
        links.append(("pages/login.py", "Log in / Sign up", "🔐"))

    nav_cols = st.columns(len(links), gap="small")
    for col, (page, label, icon) in zip(nav_cols, links):
        with col:
            st.page_link(page, label=label, icon=icon, use_container_width=True)


def render_home_hero() -> None:
    """Render the landing-page introduction and primary action."""
    st.markdown(
        """
        <section class="home-hero">
            <div class="hero-eyebrow"><span class="pulse-dot"></span> AI-assisted health insights</div>
            <h1>Understand your health<br><span>with more clarity.</span></h1>
            <p>Simple, private screening tools that help you spot meaningful signals earlier — in minutes.</p>
            <div class="hero-note"><span>✓</span> Built for education and early awareness &nbsp;·&nbsp; Not a medical diagnosis</div>
        </section>
        """,
        unsafe_allow_html=True,
    )

    action_col, trust_col = st.columns([1, 2.2], gap="large")
    with action_col:
        if st.session_state.get("logged_in"):
            st.page_link("pages/diabetes.py", label="Start an assessment →", icon="✨")
        elif st.button("Create a free account →", key="hero_signup", type="primary", use_container_width=True):
            st.switch_page("pages/login.py")
    with trust_col:
        st.markdown(
            "<div class='hero-trust'><strong>Three focused screening tools</strong><span>Diabetes · Parkinson's · Pneumonia</span><span class='trust-divider'>|</span><span>Private by design</span></div>",
            unsafe_allow_html=True,
        )

def render_footer():
    """Render the footer with contact and social links."""
    footer_links = [
        {"name": "Contact Us", "href": "/contact"},
        {"name": "Privacy Policy", "href": "/privacy"},
        {"name": "Terms of Service", "href": "/terms"}
    ]

    social_links = [
        {"icon": "🐦", "href": "https://twitter.com/healthaisuperapp", "name": "Twitter"},
        {"icon": "💼", "href": "https://linkedin.com/company/healthaisuperapp", "name": "LinkedIn"},
        {"icon": "💻", "href": "https://github.com/didar-ali", "name": "GitHub"}
    ]

    contact_info = [
        {"icon": "📧", "text": "support@healthaisuperapp.com", "href": "mailto:support@healthaisuperapp.com"},
        {"icon": "📍", "text": "Peshawar, Pakistan"}
    ]

    links_html = "".join([f"<a href='{l['href']}' class='footer-link'>{l['name']}</a>" for l in footer_links])
    socials_html = "".join([f"<a href='{s['href']}' class='social-link'>{s['icon']}</a>" for s in social_links])
    contact_html = "".join([
        "<p>" + c['icon'] + " " + (f"<a href='{c['href']}' class='footer-link'>{c['text']}</a>" if 'href' in c else c['text']) + "</p>"
        for c in contact_info
    ])

    st.markdown(f"""
    <footer class="footer" role="contentinfo">
        <div class="footer-content">
            <div class="footer-links">{links_html}</div>
            <div class="social-links">{socials_html}</div>
            <p class="copyright">© 2025 Didar AI/ML Solutions</p>
            {contact_html}
        </div>
    </footer>
    """, unsafe_allow_html=True)


def render_services() -> None:
    """Render the three service cards with working Streamlit navigation."""
    SERVICES = [
        {
            "name": "Diabetes Detection",
            "icon": "🩺",
            "model": "XGBoost",
            "accuracy": "88%",
            "desc": "Assess diabetes risk with a high-precision XGBoost model trained on 21 clinical features.",
            "link": "pages/diabetes.py",
        },
        {
            "name": "Parkinson's Disease",
            "icon": "🎙️",
            "model": "Keras DNN",
            "accuracy": "91%",
            "desc": "Detect early Parkinson's signs through voice pattern analysis with a deep neural network.",
            "link": "pages/parkinsons.py",
        },
        {
            "name": "Pneumonia Detection",
            "icon": "🩻",
            "model": "TensorFlow CNN",
            "accuracy": "92%",
            "desc": "Identify pneumonia from chest X-ray images using a convolutional neural network.",
            "link": "pages/pneumonia.py",
        },
    ]

    st.markdown(
        """
        <div class="section-heading">
            <div class="auth-kicker">Explore the toolkit</div>
            <h2 class="section-title">Choose a screening tool</h2>
            <p>Start with the area you want to understand better. Each result is designed to support a conversation with a qualified clinician.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    cols = st.columns(3)
    for col, svc in zip(cols, SERVICES):
        with col:
            st.markdown(
                f"""
                <div class="service-card">
                    <div class="service-icon">{svc['icon']}</div>
                    <h3>{svc['name']}</h3>
                    <p class="service-meta">{svc['model']} · {svc['accuracy']} accuracy</p>
                    <p>{svc['desc']}</p>
                </div>
                """,
                unsafe_allow_html=True,
            )
            if st.session_state.get("logged_in"):
                if st.button(f"Analyse →", key=f"svc_{svc['link']}", use_container_width=True):
                    st.switch_page(svc["link"])
            else:
                if st.button("Log in to Access", key=f"svc_login_{svc['link']}", use_container_width=True):
                    st.session_state.redirect_to = svc["link"]
                    st.switch_page("pages/login.py")
