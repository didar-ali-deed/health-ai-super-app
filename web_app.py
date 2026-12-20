"""FastAPI + Jinja2 web experience for Health AI.

Run locally with: python -m uvicorn web_app:app --reload
"""

import logging
import os
import re
import secrets
import smtplib
from datetime import datetime
from email.message import EmailMessage
from pathlib import Path

import pyotp
from fastapi import FastAPI, File, Form, Request, UploadFile
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from starlette.middleware.sessions import SessionMiddleware
from starlette.templating import Jinja2Templates

from database import (
    authenticate_user,
    cleanup_expired_tokens,
    create_reset_token,
    get_2fa_info,
    get_reset_token,
    get_patient_history,
    get_user_predictions,
    get_user_by_email,
    init_db,
    register_user,
    reset_password,
    save_patient_data,
    save_prediction,
)
from web_ml import predict_diabetes, predict_parkinsons, predict_pneumonia

BASE_DIR = Path(__file__).resolve().parent
templates = Jinja2Templates(directory=str(BASE_DIR / "web_templates"))

app = FastAPI(title="Health AI", version="1.0.0")
_session_secret = os.getenv("SESSION_SECRET")
if not _session_secret:
    _session_secret = secrets.token_urlsafe(32)
    logging.warning("SESSION_SECRET is unset; sessions will be invalidated when this process restarts.")
app.add_middleware(
    SessionMiddleware,
    secret_key=_session_secret,
    max_age=60 * 60 * 8,
)
app.mount("/assets", StaticFiles(directory=str(BASE_DIR / "static")), name="assets")
app.mount("/web-static", StaticFiles(directory=str(BASE_DIR / "web_static")), name="web-static")

EMAIL_RE = re.compile(r"^[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}$")
PASSWORD_RE = re.compile(r"^(?=.*[A-Z])(?=.*\d)(?=.*[@$!%*?&])[A-Za-z\d@$!%*?&]{8,}$")


@app.on_event("startup")
def startup() -> None:
    init_db()
    cleanup_expired_tokens()


def render(request: Request, page: str, **values):
    context = {
        "request": request,
        "user": request.session.get("user"),
        "flash": request.session.pop("flash", None),
        **values,
    }
    return templates.TemplateResponse(request=request, name=page, context=context)


def redirect(path: str) -> RedirectResponse:
    return RedirectResponse(path, status_code=303)


def signed_in(request: Request) -> bool:
    return bool(request.session.get("user"))


def require_login(request: Request):
    if not signed_in(request):
        request.session["flash"] = "Please log in to access that page."
        return redirect("/login")
    return None


def set_user_session(request: Request, user) -> None:
    tfa_enabled, _ = get_2fa_info(user[0])
    request.session["user"] = {"id": user[0], "username": user[1], "theme": user[4] or "light", "tfa_enabled": bool(tfa_enabled)}


def send_reset_email(email: str, token: str) -> None:
    """Send a reset link using standard SMTP settings from environment variables."""
    host = os.getenv("SMTP_HOST")
    username = os.getenv("SMTP_USER")
    password = os.getenv("SMTP_PASSWORD")
    if not host or not username or not password:
        raise RuntimeError("Password reset email is not configured. Set SMTP_HOST, SMTP_USER, and SMTP_PASSWORD.")

    base_url = os.getenv("APP_BASE_URL", "http://127.0.0.1:8000").rstrip("/")
    message = EmailMessage()
    message["Subject"] = "Reset your Health AI password"
    message["From"] = os.getenv("SMTP_FROM", username)
    message["To"] = email
    message.set_content(
        "We received a request to reset your Health AI password.\n\n"
        f"Open this link within one hour: {base_url}/reset-password?token={token}\n\n"
        "If you did not request this, you can ignore this email."
    )
    port = int(os.getenv("SMTP_PORT", "587"))
    with smtplib.SMTP(host, port, timeout=20) as smtp:
        smtp.starttls()
        smtp.login(username, password)
        smtp.send_message(message)


@app.get("/", response_class=HTMLResponse)
def home(request: Request):
    return render(request, "index.html")


@app.get("/about", response_class=HTMLResponse)
def about(request: Request):
    return render(request, "about.html")


@app.get("/contact", response_class=HTMLResponse)
def contact(request: Request):
    return render(request, "contact.html")


@app.get("/privacy", response_class=HTMLResponse)
def privacy(request: Request):
    return render(request, "privacy.html")


@app.get("/login", response_class=HTMLResponse)
def login_page(request: Request):
    if signed_in(request):
        return redirect("/dashboard")
    return render(request, "auth.html", mode="login", form={}, error=None)


@app.get("/forgot-password", response_class=HTMLResponse)
def forgot_password_page(request: Request):
    if signed_in(request):
        return redirect("/dashboard")
    return render(request, "reset.html", mode="request", form={}, error=None)


@app.post("/forgot-password", response_class=HTMLResponse)
async def forgot_password(request: Request, email: str = Form(...)):
    form = {"email": email}
    if not EMAIL_RE.match(email.strip()):
        return render(request, "reset.html", mode="request", form=form, error="Please enter a valid email address.")
    try:
        user = get_user_by_email(email)
        if user:
            token = create_reset_token(user[0])
            send_reset_email(user[3], token)
        return render(request, "reset.html", mode="sent", form={}, error=None)
    except RuntimeError as exc:
        logging.error("Password reset email configuration error: %s", exc)
        return render(request, "reset.html", mode="request", form=form, error="Password reset email is not configured on this server yet.")
    except Exception:
        logging.exception("Password reset request failed")
        return render(request, "reset.html", mode="request", form=form, error="We could not send the reset email. Please try again.")


@app.get("/reset-password", response_class=HTMLResponse)
def reset_password_page(request: Request, token: str = ""):
    if not token or not get_reset_token(token):
        return render(request, "reset.html", mode="invalid", form={}, error=None)
    return render(request, "reset.html", mode="reset", token=token, form={}, error=None)


@app.post("/reset-password", response_class=HTMLResponse)
async def reset_password_submit(request: Request, token: str = Form(...), password: str = Form(...), confirm_password: str = Form(...)):
    form = {"token": token}
    if not get_reset_token(token):
        return render(request, "reset.html", mode="invalid", form={}, error=None)
    if not PASSWORD_RE.match(password):
        return render(request, "reset.html", mode="reset", token=token, form=form, error="Password needs 8+ characters, an uppercase letter, a number, and a symbol.")
    if password != confirm_password:
        return render(request, "reset.html", mode="reset", token=token, form=form, error="Passwords do not match.")
    try:
        if reset_password(token, password):
            return render(request, "reset.html", mode="complete", form={}, error=None)
        return render(request, "reset.html", mode="invalid", form={}, error=None)
    except Exception:
        logging.exception("Password reset completion failed")
        return render(request, "reset.html", mode="reset", token=token, form=form, error="We could not update your password. Please try again.")


@app.post("/login", response_class=HTMLResponse)
async def login(request: Request, username: str = Form(...), password: str = Form(...), tfa_code: str = Form("")):
    form = {"username": username}
    if not username.strip() or not password:
        return render(request, "auth.html", mode="login", form=form, error="Username and password are required.")
    try:
        user = authenticate_user(username, password)
        if not user:
            return render(request, "auth.html", mode="login", form=form, error="Invalid username or password.")
        tfa_enabled, secret = get_2fa_info(user[0])
        if tfa_enabled and (not secret or not tfa_code or not pyotp.TOTP(secret).verify(tfa_code.strip())):
            return render(request, "auth.html", mode="login", form=form, error="Enter a valid 6-digit authenticator code.")
        set_user_session(request, user)
        request.session["flash"] = f"Welcome back, {user[1]}!"
        return redirect("/dashboard")
    except Exception:
        logging.exception("Web login failed")
        return render(request, "auth.html", mode="login", form=form, error="We could not complete your login. Please try again.")


@app.get("/signup", response_class=HTMLResponse)
def signup_page(request: Request):
    if signed_in(request):
        return redirect("/dashboard")
    return render(request, "auth.html", mode="signup", form={}, error=None)


@app.post("/signup", response_class=HTMLResponse)
async def signup(request: Request, username: str = Form(...), email: str = Form(...), password: str = Form(...), confirm_password: str = Form(...)):
    form = {"username": username, "email": email}
    error = None
    if len(username.strip()) < 4:
        error = "Username must be at least 4 characters."
    elif not EMAIL_RE.match(email.strip()):
        error = "Please enter a valid email address."
    elif not PASSWORD_RE.match(password):
        error = "Password needs 8+ characters, an uppercase letter, a number, and a symbol."
    elif password != confirm_password:
        error = "Passwords do not match."
    if error:
        return render(request, "auth.html", mode="signup", form=form, error=error)
    try:
        if not register_user(username, password, email):
            return render(request, "auth.html", mode="signup", form=form, error="That username or email is already registered.")
        request.session["flash"] = "Account created. You can now log in."
        return redirect("/login")
    except Exception:
        logging.exception("Web signup failed")
        return render(request, "auth.html", mode="signup", form=form, error="We could not create your account. Please try again.")


@app.post("/logout")
def logout(request: Request):
    request.session.clear()
    request.session["flash"] = "You have been logged out."
    return redirect("/")


@app.get("/dashboard", response_class=HTMLResponse)
def dashboard(request: Request):
    blocked = require_login(request)
    if blocked:
        return blocked
    user_id = request.session["user"]["id"]
    predictions = get_user_predictions(user_id)
    records = get_patient_history(user_id)
    prediction_rows = predictions.tail(8).iloc[::-1].to_dict(orient="records") if not predictions.empty else []
    record_rows = records.head(8).to_dict(orient="records") if not records.empty else []
    stats = {
        "predictions": len(predictions),
        "records": len(records),
        "last_result": prediction_rows[-1]["outcome"] if prediction_rows else "No screenings yet",
    }
    return render(request, "dashboard.html", predictions=prediction_rows, records=record_rows, stats=stats)


def service_context(request: Request, service: str, description: str, result=None, error=None, form=None):
    return render(request, "screening.html", service=service, description=description, result=result, error=error, form=form or {})


@app.get("/screening/diabetes", response_class=HTMLResponse)
def diabetes_page(request: Request):
    blocked = require_login(request)
    if blocked:
        return blocked
    return service_context(request, "Diabetes risk", "Answer a few questions about your health and get an educational risk estimate.", form={})


@app.post("/screening/diabetes", response_class=HTMLResponse)
async def diabetes_screening(request: Request):
    blocked = require_login(request)
    if blocked:
        return blocked
    form = dict(await request.form())
    try:
        values = {
            "Age": int(form["age"]), "BMI": float(form["bmi"]),
            "HighBP": int(form["high_bp"]), "HighChol": int(form["high_chol"]), "CholCheck": int(form["chol_check"]),
            "Smoker": int(form["smoker"]), "Stroke": int(form["stroke"]), "HeartDiseaseorAttack": int(form["heart_disease"]),
            "PhysActivity": int(form["phys_activity"]), "Fruits": int(form["fruits"]), "Veggies": int(form["veggies"]),
            "HvyAlcoholConsump": int(form["alcohol"]), "AnyHealthcare": int(form["healthcare"]), "NoDocbcCost": int(form["no_doc_cost"]),
            "GenHlth": int(form["gen_health"]), "MentHlth": int(form["ment_health"]), "PhysHlth": int(form["phys_health"]),
            "DiffWalk": int(form["diff_walk"]), "Sex": int(form["sex"]), "Education": int(form["education"]), "Income": int(form["income"]),
        }
        outcome, confidence, prediction = predict_diabetes(values)
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        user_id = request.session["user"]["id"]
        save_prediction(user_id, "Diabetes", confidence if prediction else 100 - confidence, outcome, now)
        patient = {"age": values["Age"], "bmi": values["BMI"], "high_bp": values["HighBP"], "high_chol": values["HighChol"], "chol_check": values["CholCheck"], "smoker": values["Smoker"], "stroke": values["Stroke"], "heart_disease": values["HeartDiseaseorAttack"], "phys_activity": values["PhysActivity"], "fruits": values["Fruits"], "veggies": values["Veggies"], "hvy_alcohol": values["HvyAlcoholConsump"], "any_healthcare": values["AnyHealthcare"], "no_doc_cost": values["NoDocbcCost"], "gen_health": values["GenHlth"], "ment_health": values["MentHlth"], "phys_health": values["PhysHlth"], "diff_walk": values["DiffWalk"], "sex": values["Sex"], "education": values["Education"], "income": values["Income"], "prediction": prediction, "probability": confidence / 100}
        save_patient_data(user_id, **patient)
        result = {"outcome": outcome, "confidence": confidence, "tone": "risk" if prediction else "safe"}
        return service_context(request, "Diabetes risk", "Answer a few questions about your health and get an educational risk estimate.", result=result, form=form)
    except (KeyError, TypeError, ValueError):
        return service_context(request, "Diabetes risk", "Answer a few questions about your health and get an educational risk estimate.", error="Please complete every field with valid values.", form=form)
    except Exception:
        logging.exception("Diabetes screening failed")
        return service_context(request, "Diabetes risk", "Answer a few questions about your health and get an educational risk estimate.", error="The screening could not be completed right now.", form=form)


@app.get("/screening/pneumonia", response_class=HTMLResponse)
def pneumonia_page(request: Request):
    blocked = require_login(request)
    if blocked:
        return blocked
    return service_context(request, "Pneumonia screening", "Upload a chest X-ray for an educational AI-assisted screening result.")


@app.post("/screening/pneumonia", response_class=HTMLResponse)
async def pneumonia_screening(request: Request, file: UploadFile | None = File(None)):
    blocked = require_login(request)
    if blocked:
        return blocked
    if not file or not file.filename:
        return service_context(request, "Pneumonia screening", "Upload a chest X-ray for an educational AI-assisted screening result.", error="Please choose an image first.")
    try:
        outcome, confidence = predict_pneumonia(await file.read())
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        save_prediction(request.session["user"]["id"], "Pneumonia", confidence, outcome, now)
        return service_context(request, "Pneumonia screening", "Upload a chest X-ray for an educational AI-assisted screening result.", result={"outcome": outcome, "confidence": confidence, "tone": "risk" if "Detected" in outcome else "safe"})
    except Exception as exc:
        logging.exception("Pneumonia screening failed")
        return service_context(request, "Pneumonia screening", "Upload a chest X-ray for an educational AI-assisted screening result.", error=str(exc))


@app.get("/screening/parkinsons", response_class=HTMLResponse)
def parkinsons_page(request: Request):
    blocked = require_login(request)
    if blocked:
        return blocked
    return service_context(request, "Parkinson’s voice screening", "Upload a clear WAV voice sample of at least five seconds.")


@app.post("/screening/parkinsons", response_class=HTMLResponse)
async def parkinsons_screening(request: Request, file: UploadFile | None = File(None)):
    blocked = require_login(request)
    if blocked:
        return blocked
    if not file or not file.filename:
        return service_context(request, "Parkinson’s voice screening", "Upload a clear WAV voice sample of at least five seconds.", error="Please choose an audio file first.")
    try:
        outcome, confidence = predict_parkinsons(await file.read())
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        save_prediction(request.session["user"]["id"], "Parkinson’s", confidence, outcome, now)
        return service_context(request, "Parkinson’s voice screening", "Upload a clear WAV voice sample of at least five seconds.", result={"outcome": outcome, "confidence": confidence, "tone": "risk" if "Detected" in outcome else "safe"})
    except Exception as exc:
        logging.exception("Parkinson's screening failed")
        return service_context(request, "Parkinson’s voice screening", "Upload a clear WAV voice sample of at least five seconds.", error=str(exc))
