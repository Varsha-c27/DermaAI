from pathlib import Path
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
import shutil
import uuid
import sqlite3
import hashlib
import secrets
import os
from dotenv import load_dotenv
load_dotenv(os.path.join(os.path.dirname(__file__), ".env"))
import smtplib

from email.message import EmailMessage
from datetime import datetime, timedelta

from pydantic import BaseModel

from fastapi import (
    FastAPI,
    File,
    UploadFile,
    HTTPException,
    Header,
    Depends
)
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

# ============================================================
# AI PIPELINE IMPORTS
# ============================================================

from ml.analyze_image import (
    risk_model,
    lesion_model,
    RISK_CLASSES,
    LESION_CLASSES,
    load_image,
    generate_gradcam,
    save_gradcam_results,
    HIGHER_RISK_CLASSES,
)

from ml.image_quality import check_image_quality
from ml.suitability import check_lesion_suitability

from backend.push_notifications import (
    initialize_push_storage,
    get_public_vapid_key,
    save_push_subscription,
    remove_push_subscription,
    send_push_to_user,
)

class AssistantChatRequest(BaseModel):
    message: str
    history: list[dict] = []

# ============================================================
# PROJECT PATHS
# ============================================================

PROJECT_ROOT = Path(__file__).resolve().parent.parent

UPLOADS_DIR = PROJECT_ROOT / "Images" / "uploads"
RESULTS_DIR = PROJECT_ROOT / "Results"
FRONTEND_DIR = PROJECT_ROOT / "frontend"

# Create required directories
UPLOADS_DIR.mkdir(
    parents=True,
    exist_ok=True
)

RESULTS_DIR.mkdir(
    parents=True,
    exist_ok=True
)


# ============================================================
# FASTAPI APPLICATION
# ============================================================

app = FastAPI(
    
    title="Skin Lesion Preliminary AI Analysis API",
    description=(
        "API for preliminary skin lesion screening support "
        "using image quality analysis, PAD-UFES-20 preliminary "
        "risk indication, HAM10000 7-class lesion indication, "
        "and Grad-CAM explainability."
    ),
    version="1.0.0"
)


# ============================================================
# CORS
# ============================================================

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ============================================================
# AUTHENTICATION DATABASE
# ============================================================

DATABASE_PATH = PROJECT_ROOT / "dermaai_users.db"


def get_database_connection():

    connection = sqlite3.connect(
        str(DATABASE_PATH)
    )

    connection.row_factory = sqlite3.Row

    return connection


def initialize_database():

    connection = get_database_connection()

    # --------------------------------------------------------
    # USERS TABLE
    # --------------------------------------------------------

    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS users (

            id INTEGER PRIMARY KEY AUTOINCREMENT,

            username TEXT UNIQUE NOT NULL,

            password_hash TEXT NOT NULL,

            role TEXT NOT NULL,

            created_at TEXT NOT NULL

        )
        """
    )

     # Add recovery email column to existing users table
    try:
        connection.execute(
            """
            ALTER TABLE users
            ADD COLUMN email TEXT
            """
        )
    except sqlite3.OperationalError:
        # Column already exists
        pass

    # --------------------------------------------------------
    # PASSWORD RESET OTP TABLE
    # --------------------------------------------------------

    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS password_reset_tokens (

            id INTEGER PRIMARY KEY AUTOINCREMENT,

            user_id INTEGER NOT NULL,

            otp_hash TEXT NOT NULL,

            expires_at TEXT NOT NULL,

            verified INTEGER NOT NULL DEFAULT 0,

            used INTEGER NOT NULL DEFAULT 0,

            created_at TEXT NOT NULL,

            FOREIGN KEY (user_id)
                REFERENCES users(id)
        )
        """
    )

 # --------------------------------------------------------
    # SESSIONS TABLE
    # --------------------------------------------------------

    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS sessions (

            id INTEGER PRIMARY KEY AUTOINCREMENT,

            user_id INTEGER NOT NULL,

            token_hash TEXT UNIQUE NOT NULL,

            expires_at TEXT NOT NULL,

            FOREIGN KEY (user_id)
                REFERENCES users(id)

        )
        """
    )

        # --------------------------------------------------------
    # REPORTS TABLE
    # --------------------------------------------------------

    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS reports (

            id INTEGER PRIMARY KEY AUTOINCREMENT,

            user_id INTEGER NOT NULL,

            image_path TEXT,

            risk_label TEXT,

            risk_confidence REAL,

            higher_risk_probability REAL,

            lower_risk_probability REAL,
            
            risk_category TEXT,

            lesion_label TEXT,

            lesion_confidence REAL,

            recommendation TEXT,

            gradcam_path TEXT,

            disclaimer TEXT,

            created_at TEXT NOT NULL,

            FOREIGN KEY (user_id)
                REFERENCES users(id)

        )
        """
    )
        # --------------------------------------------------------
    # CONSULTATIONS TABLE
    # --------------------------------------------------------

    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS consultations (

            id INTEGER PRIMARY KEY AUTOINCREMENT,

            doctor_id INTEGER NOT NULL,

            user_id INTEGER NOT NULL,

            message TEXT NOT NULL,

            sender_role TEXT NOT NULL,

            created_at TEXT NOT NULL,

            FOREIGN KEY (doctor_id)
                REFERENCES users(id),

            FOREIGN KEY (user_id)
                REFERENCES users(id)

        )
        """
    )

    # --------------------------------------------------------
    # ADD NEW COLUMNS TO EXISTING DATABASE
    # --------------------------------------------------------

    existing_columns = {
        row["name"]
        for row in connection.execute(
            "PRAGMA table_info(reports)"
        ).fetchall()
    }

    if "higher_risk_probability" not in existing_columns:

        connection.execute(
            """
            ALTER TABLE reports
            ADD COLUMN higher_risk_probability REAL
            """
        )

    if "lower_risk_probability" not in existing_columns:

        connection.execute(
            """
            ALTER TABLE reports
            ADD COLUMN lower_risk_probability REAL
            """
        )

    connection.commit()

    connection.close()


initialize_database()
initialize_push_storage()


# ============================================================
# PASSWORD SECURITY
# ============================================================

def hash_password(password):

    salt = secrets.token_hex(16)

    password_hash = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt.encode("utf-8"),
        100000
    ).hex()

    return f"{salt}${password_hash}"


def verify_password(
    password,
    stored_password
):

    try:

        salt, stored_hash = (
            stored_password.split("$")
        )

        password_hash = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode("utf-8"),
            salt.encode("utf-8"),
            100000
        ).hex()

        return secrets.compare_digest(
            password_hash,
            stored_hash
        )

    except Exception:

        return False


# ============================================================
# SESSION SECURITY
# ============================================================

SESSION_DURATION_HOURS = 24


def hash_token(token):

    return hashlib.sha256(
        token.encode("utf-8")
    ).hexdigest()


def get_current_user(
    authorization: str = Header(default=None)
):

    if not authorization:

        raise HTTPException(
            status_code=401,
            detail="Authentication required."
        )

    # --------------------------------------------------------
    # CHECK BEARER TOKEN
    # --------------------------------------------------------

    if not authorization.startswith("Bearer "):

        raise HTTPException(
            status_code=401,
            detail="Invalid authentication format."
        )

    token = authorization[
        len("Bearer "):
    ].strip()

    if not token:

        raise HTTPException(
            status_code=401,
            detail="Invalid authentication token."
        )

    token_hash = hash_token(
        token
    )

    # --------------------------------------------------------
    # FIND SESSION
    # --------------------------------------------------------

    connection = get_database_connection()

    session = connection.execute(
        """
        SELECT
            sessions.id AS session_id,
            sessions.expires_at,
            users.id,
            users.username,
            users.role
        FROM sessions
        JOIN users
            ON users.id = sessions.user_id
        WHERE sessions.token_hash = ?
        """,
        (token_hash,)
    ).fetchone()

    connection.close()

    if not session:

        raise HTTPException(
            status_code=401,
            detail="Invalid or expired session."
        )

    # --------------------------------------------------------
    # CHECK SESSION EXPIRATION
    # --------------------------------------------------------

    try:

        expires_at = datetime.fromisoformat(
            session["expires_at"]
        )

        if datetime.utcnow() >= expires_at:

            connection = get_database_connection()

            connection.execute(
                """
                DELETE FROM sessions
                WHERE id = ?
                """,
                (session["session_id"],)
            )

            connection.commit()

            connection.close()

            raise HTTPException(
                status_code=401,
                detail=(
                    "Session expired. "
                    "Please login again."
                )
            )

    except HTTPException:

        raise

    except Exception:

        raise HTTPException(
            status_code=401,
            detail="Invalid session."
        )

    return {

        "id":
            session["id"],

        "username":
            session["username"],

        "role":
            session["role"]
    }

# ============================================================
# DERMAAI AI ASSISTANT
# ============================================================

@app.post("/assistant/chat")
def assistant_chat(
    request: AssistantChatRequest,
    current_user=Depends(get_current_user)
):
    message = request.message.strip()

    if not message:
        raise HTTPException(
            status_code=400,
            detail="Message cannot be empty."
        )

    if len(message) > 2000:
        raise HTTPException(
            status_code=400,
            detail="Message is too long."
        )

    q = message.lower()

    if q.split()[0] in ["hello", "hi", "hey"]:
        answer = (
            "Hello! I'm your DermaAI Assistant. "
            "I can help you navigate screenings, reports, "
            "AI Analysis and doctor connections."
        )

    elif any(word in q for word in ["screen", "upload", "camera"]):
        answer = (
            "To start a screening, open New Screening. "
            "Capture an image or choose one from your gallery, "
            "then follow the on-screen instructions. "
            "Remember, this provides preliminary screening support, "
            "not a medical diagnosis."
        )

    elif "analysis" in q:
        answer = (
            "Open AI Analysis in the Doctor Portal to review "
            "available patient screening reports and preliminary AI results."
        )

    elif any(word in q for word in ["report", "result", "history"]):
        answer = (
            "Open My Reports in your User Portal to view your saved "
            "screening reports. AI confidence is not diagnostic certainty."
        )

    elif any(word in q for word in ["doctor", "consult"]):
        answer = (
            "Open Find a Doctor in your User Portal to send a connection "
            "request. You can include a message and check its status."
        )

    elif "notification" in q:
        answer = (
            "You can view DermaAI updates through the notifications "
            "available in your dashboard."
        )

    elif any(word in q for word in ["okay", "ok", "thanks", "thank you"]):
        answer = (
            "You're welcome! I'm here to help you use DermaAI. "
            "You can ask me to explain any feature further."
        )

    elif any(phrase in q for phrase in [
        "what to do now",
        "what should i do",
        "where do i start",
        "how do i start",
        "guide me",
        "help me"
    ]):
        answer = (
            "Welcome to DermaAI! Here's how to get started:\n\n"
            "1. New Screening - Start a preliminary skin screening.\n"
            "2. My Reports - View your saved screening results.\n"
            "3. Find a Doctor - Connect with a doctor for further review.\n"
            "4. Guidelines - Read the screening instructions.\n\n"
            "Which of these would you like me to guide you through?"
        )

    elif any(phrase in q for phrase in [
        "what is dermaai",
        "what is derma ai",
        "what does dermaai do",
        "explain dermaai"
    ]):
        answer = (
            "DermaAI is an AI-powered skin lesion screening support "
            "system. It analyses uploaded skin images using computer "
            "vision and machine learning to provide preliminary risk "
            "indications and screening reports. Users can also view "
            "reports, connect with doctors and receive notifications. "
            "It is a support tool, not a replacement for professional "
            "medical diagnosis."
        )
    
    else:
        answer = (
            "I'm here to help you use DermaAI. You can ask me about "
            "starting a screening, understanding reports, connecting "
            "with a doctor, or navigating the portal. What would you "
            "like help with?"
        )

    return {
        "success": True,
        "reply": answer,
        "username": current_user["username"]
    }


# ============================================================
# WEB PUSH NOTIFICATIONS
# ============================================================

@app.get("/push/public-key")
def get_push_public_key():

    try:

        return {
            "success": True,
            "public_key": get_public_vapid_key()
        }

    except Exception as error:

        raise HTTPException(
            status_code=500,
            detail=(
                f"Push notification key is unavailable: {error}"
            )
        )


@app.post("/push/subscribe")
def subscribe_to_push(
    subscription: dict,
    current_user=Depends(get_current_user)
):

    try:

        save_push_subscription(
            current_user["id"],
            subscription
        )

        return {
            "success": True,
            "message": "Push notifications enabled."
        }

    except ValueError as error:

        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except Exception as error:

        raise HTTPException(
            status_code=500,
            detail=(
                f"Unable to save push subscription: {error}"
            )
        )


@app.post("/push/unsubscribe")
def unsubscribe_from_push(
    request: dict,
    current_user=Depends(get_current_user)
):

    endpoint = request.get("endpoint")

    if not endpoint:

        raise HTTPException(
            status_code=400,
            detail=(
                "Push subscription endpoint is required."
            )
        )

    remove_push_subscription(
        current_user["id"],
        endpoint
    )

    return {
        "success": True,
        "message": "Push notifications disabled."
    }

# =================================================
# WEB PUSH NOTIFICATIONS
# =================================================

@app.post("/push/test")
def test_push_notification(
    current_user=Depends(get_current_user)
):

    sent_count = send_push_to_user(
        current_user["id"],
        "DermaAI Test Notification",
        "Your external DermaAI notifications are working.",
        "/"
    )

    return {
        "success": True,
        "message": "Test notification sent.",
        "devices_notified": sent_count
    }


# ============================================================
# PASSWORD RESET EMAIL
# ============================================================

def send_password_reset_email(
    recipient_email,
    username,
    otp
):

    sender_email = os.getenv(
        "DERMAAI_SMTP_EMAIL"
    )

    sender_password = os.getenv(
        "DERMAAI_SMTP_APP_PASSWORD"
    )

    if not sender_email or not sender_password:

        raise RuntimeError(
            "Password reset email settings are not configured."
        )

    message = EmailMessage()

    message["Subject"] = (
        "DermaAI Password Reset OTP"
    )

    message["From"] = sender_email

    message["To"] = recipient_email

    message.set_content(
        f"""
Hello {username},

Your DermaAI password reset OTP is:

{otp}

This OTP is valid for 10 minutes.

If you did not request a password reset,
you can safely ignore this email.

Regards,
DermaAI
"""
    )

    with smtplib.SMTP_SSL(
        "smtp.gmail.com",
        465
    ) as server:

        server.login(
            sender_email,
            sender_password
        )

        server.send_message(
            message
        )

def send_notification_email(recipient_email, subject, body):
    sender_email = os.getenv("DERMAAI_SMTP_EMAIL")
    sender_password = os.getenv("DERMAAI_SMTP_APP_PASSWORD")

    if not recipient_email:
        return

    if not sender_email or not sender_password:
        print("DermaAI email settings are not configured.")
        return

    message = EmailMessage()
    message["Subject"] = subject
    message["From"] = sender_email
    message["To"] = recipient_email
    message.set_content(body)

    with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
        server.login(sender_email, sender_password)
        server.send_message(message)

# ===========================================================
# AUTHENTICATION REQUEST MODELS
# ============================================================

class RegisterRequest(BaseModel):

    username: str

    password: str
	
    email: str

    role: str


class LoginRequest(BaseModel):

    username: str
    password: str

class ForgotPasswordRequest(BaseModel):

    username: str

    email: str

    role: str

class ResetPasswordRequest(BaseModel):

    username: str

    email: str

    role: str

    otp: str

    new_password: str

# ============================================================
# REGISTER
# ============================================================

@app.post("/register")
def register_user(
    request: RegisterRequest
):

    username = request.username.strip()

    password = request.password

    email = request.email.strip().lower()

    role = request.role.lower().strip()

    # --------------------------------------------------------
    # VALIDATE ROLE
    # --------------------------------------------------------

    if role not in {
        "user",
        "doctor"
    }:

        raise HTTPException(
            status_code=400,
            detail="Role must be either user or doctor."
        )

    # --------------------------------------------------------
    # VALIDATE USERNAME
    # --------------------------------------------------------

    if len(username) < 3:

        raise HTTPException(
            status_code=400,
            detail=(
                "Username must contain at least "
                "3 characters."
            )
        )

    # --------------------------------------------------------
    # VALIDATE PASSWORD
    # --------------------------------------------------------

    if len(password) < 6:

        raise HTTPException(
            status_code=400,
            detail=(
                "Password must contain at least "
                "6 characters."
            )
        )


    # --------------------------------------------------------
    # VALIDATE EMAIL
    # --------------------------------------------------------

    if not email:

        raise HTTPException(
            status_code=400,
            detail="Email is required for account recovery."
        )

    if "@" not in email:

        raise HTTPException(
            status_code=400,
            detail="Please enter a valid email address."
        )


    # --------------------------------------------------------
    # CREATE PASSWORD HASH
    # --------------------------------------------------------

    password_hash = hash_password(
        password
    )

    # --------------------------------------------------------
    # SAVE USER
    # --------------------------------------------------------

    connection = get_database_connection()

    try:

        connection.execute(
            """
            INSERT INTO users
            (
                username,
                password_hash,
		email,
                role,
                created_at
            )
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                username,
                password_hash,
		email,
                role,
                datetime.utcnow().isoformat()
            )
        )

        connection.commit()

    except sqlite3.IntegrityError:

        connection.close()

        raise HTTPException(
            status_code=409,
            detail="Username already exists."
        )

    finally:

        try:
            connection.close()
        except Exception:
            pass

    return {

        "success": True,

        "message":
            "Account created successfully.",

        "username":
            username,

        "role":
            role
    }

# ============================================================
# REQUEST PASSWORD RESET OTP
# ============================================================

@app.post("/forgot-password/request")
def request_password_reset(
    request: ForgotPasswordRequest
):

    username = request.username.strip()

    email = request.email.strip().lower()

    role = request.role.lower().strip()

    if not username:
        raise HTTPException(
            status_code=400,
            detail="Username is required."
        )

    if not email:
        raise HTTPException(
            status_code=400,
            detail="Email is required."
        )

    if role not in {
        "user",
        "doctor"
    }:
        raise HTTPException(
            status_code=400,
            detail="Invalid role."
        )

    connection = get_database_connection()

    try:

        user = connection.execute(
            """
            SELECT
                id,
                username,
                email,
                role
            FROM users
            WHERE username = ?
              AND email = ?
              AND role = ?
            """,
            (
                username,
                email,
                role
            )
        ).fetchone()

        if not user:

            raise HTTPException(
                status_code=404,
                detail=(
                    "No matching account was found "
                    "for the provided details."
                )
            )

        otp = str(
            secrets.randbelow(900000) + 100000
        )

        otp_hash = hashlib.sha256(
            otp.encode("utf-8")
        ).hexdigest()

        expires_at = (
            datetime.utcnow()
            +
            timedelta(minutes=10)
        ).isoformat()

        connection.execute(
            """
            UPDATE password_reset_tokens
            SET used = 1
            WHERE user_id = ?
              AND used = 0
            """,
            (
                user["id"],
            )
        )

        connection.execute(
            """
            INSERT INTO password_reset_tokens
            (
                user_id,
                otp_hash,
                expires_at,
                verified,
                used,
                created_at
            )
            VALUES (?, ?, ?, 0, 0, ?)
            """,
            (
                user["id"],
                otp_hash,
                expires_at,
                datetime.utcnow().isoformat()
            )
        )

        connection.commit()

        send_password_reset_email(
            user["email"],
            user["username"],
            otp
        )

        return {
            "success": True,
            "message": (
                "A password reset OTP has been "
                "sent to your registered email."
            )
        }

    finally:

        connection.close()
# ============================================================
# RESET PASSWORD USING OTP
# ============================================================

@app.post("/forgot-password/reset")
def reset_password(
    request: ResetPasswordRequest
):

    username = request.username.strip()
    email = request.email.strip().lower()
    role = request.role.lower().strip()
    otp = request.otp.strip()
    new_password = request.new_password

    # --------------------------------------------------------
    # VALIDATE INPUT
    # --------------------------------------------------------

    if not username:
        raise HTTPException(
            status_code=400,
            detail="Username is required."
        )

    if not email:
        raise HTTPException(
            status_code=400,
            detail="Email is required."
        )

    if role not in {"user", "doctor"}:
        raise HTTPException(
            status_code=400,
            detail="Invalid role."
        )

    if not otp or not otp.isdigit() or len(otp) != 6:
        raise HTTPException(
            status_code=400,
            detail="OTP must contain exactly 6 digits."
        )

    if len(new_password) < 6:
        raise HTTPException(
            status_code=400,
            detail="Password must contain at least 6 characters."
        )

    connection = get_database_connection()

    try:

        # ----------------------------------------------------
        # FIND USER
        # ----------------------------------------------------

        user = connection.execute(
            """
            SELECT
                id,
                username,
                email,
                role,
                password_hash
            FROM users
            WHERE username = ?
              AND email = ?
              AND role = ?
            """,
            (
                username,
                email,
                role
            )
        ).fetchone()

        if not user:
            raise HTTPException(
                status_code=404,
                detail="No matching account was found."
            )

        # ----------------------------------------------------
        # FIND LATEST UNUSED OTP
        # ----------------------------------------------------

        token = connection.execute(
            """
            SELECT
                id,
                otp_hash,
                expires_at
            FROM password_reset_tokens
            WHERE user_id = ?
              AND used = 0
            ORDER BY id DESC
            LIMIT 1
            """,
            (
                user["id"],
            )
        ).fetchone()

        if not token:
            raise HTTPException(
                status_code=400,
                detail="No valid OTP was found. Please request a new OTP."
            )

        # ----------------------------------------------------
        # CHECK OTP EXPIRY
        # ----------------------------------------------------

        try:
            expires_at = datetime.fromisoformat(
                token["expires_at"]
            )
        except Exception:
            raise HTTPException(
                status_code=400,
                detail="Invalid OTP expiry information."
            )

        if datetime.utcnow() > expires_at:

            connection.execute(
                """
                UPDATE password_reset_tokens
                SET used = 1
                WHERE id = ?
                """,
                (
                    token["id"],
                )
            )

            connection.commit()

            raise HTTPException(
                status_code=400,
                detail="OTP has expired. Please request a new OTP."
            )

        # ----------------------------------------------------
        # VERIFY OTP
        # ----------------------------------------------------

        entered_otp_hash = hashlib.sha256(
            otp.encode("utf-8")
        ).hexdigest()

        if not secrets.compare_digest(
            entered_otp_hash,
            token["otp_hash"]
        ):
            raise HTTPException(
                status_code=400,
                detail="Invalid OTP."
            )
        # PREVENT REUSING THE CURRENT PASSWORD
                # PREVENT REUSING THE CURRENT PASSWORD
        if verify_password(
            new_password,
            user["password_hash"]
        ):
            raise HTTPException(
                status_code=400,
                detail="New password cannot be the same as your current password."
            )
        # ----------------------------------------------------
        # UPDATE PASSWORD
        # ----------------------------------------------------

        new_password_hash = hash_password(new_password)
        
        connection.execute(
            """
            UPDATE users
            SET password_hash = ?
            WHERE id = ?
            """,
            (
                new_password_hash,
                user["id"]
            )
        )

        # ----------------------------------------------------
        # MARK OTP AS USED
        # ----------------------------------------------------

        connection.execute(
            """
            UPDATE password_reset_tokens
            SET
                verified = 1,
                used = 1
            WHERE id = ?
            """,
            (
                token["id"],
            )
        )

        # ----------------------------------------------------
        # INVALIDATE EXISTING SESSIONS
        # ----------------------------------------------------

        connection.execute(
            """
            DELETE FROM sessions
            WHERE user_id = ?
            """,
            (
                user["id"],
            )
        )

        connection.commit()

        return {
            "success": True,
            "message": (
                "Password changed successfully. "
                "You can now login with your new password."
            )
        }
    finally:
        connection.close()


# ============================================================
# LOGIN
# ============================================================

@app.post("/login")
def login_user(
    request: LoginRequest
):

    username = request.username.strip()

    password = request.password

    connection = get_database_connection()

    user = connection.execute(
        """
        SELECT
            id,
            username,
            password_hash,
            role
        FROM users
        WHERE username = ?
        """,
        (username,)
    ).fetchone()

    connection.close()

    if not user:

        raise HTTPException(
            status_code=401,
            detail="Invalid username or password."
        )

    if not verify_password(
        password,
        user["password_hash"]
    ):

        raise HTTPException(
            status_code=401,
            detail="Invalid username or password."
        )

    # --------------------------------------------------------
    # CREATE SESSION TOKEN
    # --------------------------------------------------------

    session_token = secrets.token_urlsafe(
        32
    )

    token_hash = hash_token(
        session_token
    )

    expires_at = (
        datetime.utcnow()
        +
        timedelta(
            hours=SESSION_DURATION_HOURS
        )
    ).isoformat()

    # --------------------------------------------------------
    # STORE SESSION
    # --------------------------------------------------------

    connection = get_database_connection()

    connection.execute(
        """
        INSERT INTO sessions
        (
            user_id,
            token_hash,
            expires_at
        )
        VALUES (?, ?, ?)
        """,
        (
            user["id"],
            token_hash,
            expires_at
        )
    )

    connection.commit()

    connection.close()

    return {

        "success": True,

        "message":
            "Login successful.",

        "token":
            session_token,

        "expires_at":
            expires_at,

        "user": {

            "id":
                user["id"],

            "username":
                user["username"],

            "role":
                user["role"]
        }
    }
# ============================================================
# GET AVAILABLE DOCTORS
# ============================================================

@app.get("/doctors")
def get_doctors(
    current_user = Depends(get_current_user)
):

    if current_user["role"] != "user":
        raise HTTPException(
            status_code=403,
            detail="Only users can view available doctors."
        )

    connection = get_database_connection()

    try:

        rows = connection.execute(
            """
            SELECT
                id,
                username
            FROM users
            WHERE role = 'doctor'
            ORDER BY id
            """
        ).fetchall()

    finally:

        connection.close()

    doctors = []

    for row in rows:

        doctors.append(
            {
                "id": row["id"],
                "username": row["username"],
                "name": row["username"]
            }
        )

    return {
        "success": True,
        "doctors": doctors
    }
# ============================================================
# CREATE DOCTOR CONNECTION REQUEST
# ============================================================


@app.post("/doctor-requests")
def create_doctor_request(
    request: dict,
    current_user=Depends(get_current_user)
):

    if current_user["role"] != "user":
        raise HTTPException(
            status_code=403,
            detail="Only users can create doctor requests."
        )

    doctor_id = request.get("doctor_id")
    patient_message = request.get("patient_message", "")

    if not doctor_id:
        raise HTTPException(
            status_code=400,
            detail="Doctor ID is required."
        )

    connection = get_database_connection()

    try:
        doctor = connection.execute(
            """
            SELECT id, username, email
            FROM users
            WHERE id = ? AND role = 'doctor'
            """,
            (doctor_id,)
        ).fetchone()

        if not doctor:
            raise HTTPException(
                status_code=404,
                detail="Selected doctor was not found."
            )

        now = datetime.utcnow().isoformat()

        cursor = connection.execute(
            """
            INSERT INTO doctor_requests
            (
                patient_id,
                doctor_id,
                status,
                patient_message,
                created_at,
                updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                current_user["id"],
                doctor_id,
                "pending",
                patient_message,
                now,
                now
            )
        )

        request_id = cursor.lastrowid
        connection.commit()

    finally:
        connection.close()

    send_push_to_user(
        int(doctor_id),
        "New Patient Request",
        f"{current_user['username']} sent you a consultation request.",
        "/"
    )

    try:
        send_notification_email(
            doctor["email"],
            "New Patient Request - DermaAI",
            f"""Hello {doctor['username']},

You have received a new consultation request from {current_user['username']}.

Patient message:
{patient_message or "No message provided."}

Please log in to DermaAI to review and respond.

Regards,
DermaAI"""
        )
    except Exception as error:
        print(f"Doctor email notification failed: {error}")

    return {
        "success": True,
        "message": "Doctor connection request sent successfully.",
        "request_id": request_id
    }

    
# ============================================================
# GET DOCTOR REQUESTS
# ============================================================

@app.get("/doctor-requests")
def get_doctor_requests(
    current_user=Depends(get_current_user)
):

    if current_user["role"] != "doctor":

        raise HTTPException(
            status_code=403,
            detail="Only doctors can view patient requests."
        )

    connection = get_database_connection()

    try:

        rows = connection.execute(
            """
            SELECT
                doctor_requests.id,
                doctor_requests.patient_id,
                users.username AS patient_username,
                doctor_requests.doctor_id,
                doctor_requests.report_id,
                doctor_requests.status,
                doctor_requests.patient_message,
                doctor_requests.doctor_note,
                doctor_requests.created_at,
                doctor_requests.updated_at
            FROM doctor_requests
            JOIN users
                ON users.id = doctor_requests.patient_id
            WHERE doctor_requests.doctor_id = ?
            ORDER BY doctor_requests.created_at DESC
            """,
            (
                current_user["id"],
            )
        ).fetchall()

    finally:

        connection.close()

    return {
        "success": True,
        "requests": [
            dict(row)
            for row in rows
        ]
    }
# ============================================================
# UPDATE DOCTOR CONNECTION REQUEST
# ============================================================

@app.patch("/doctor-requests/{request_id}")
def update_doctor_request(
    request_id: int,
    request: dict,
    current_user=Depends(get_current_user)
):

    if current_user["role"] != "doctor":
        raise HTTPException(
            status_code=403,
            detail="Only doctors can update patient requests."
        )

    status = request.get("status")
    doctor_note = request.get("doctor_note", "")

    allowed_statuses = [
        "accepted",
        "rejected",
        "completed"
    ]

    if status not in allowed_statuses:
        raise HTTPException(
            status_code=400,
            detail="Invalid request status."
        )

    connection = get_database_connection()

    try:

        existing_request = connection.execute(
    """
    SELECT
    doctor_requests.id,
    doctor_requests.patient_id,
    doctor_requests.doctor_id,
    users.username AS patient_username,
    users.email AS patient_email
FROM doctor_requests
JOIN users
    ON users.id = doctor_requests.patient_id
WHERE doctor_requests.id = ?
    """,
    (request_id,)
).fetchone()

        if not existing_request:
            raise HTTPException(
                status_code=404,
                detail="Doctor request not found."
            )

        if existing_request["doctor_id"] != current_user["id"]:
            raise HTTPException(
                status_code=403,
                detail="You are not authorized to update this request."
            )

        now = datetime.utcnow().isoformat()

        connection.execute(
            """
            UPDATE doctor_requests
            SET
                status = ?,
                doctor_note = ?,
                updated_at = ?
            WHERE id = ?
            """,
            (
                status,
                doctor_note,
                now,
                request_id
            )
        )

        connection.commit()

    finally:
        connection.close()

    # --------------------------------------------------------
    # PUSH NOTIFICATION TO PATIENT
    # --------------------------------------------------------

    status_messages = {
        "accepted":
            "Your doctor consultation request was accepted.",
        "rejected":
            "Your doctor consultation request was rejected.",
        "completed":
            "Your doctor consultation has been marked completed."
    }

    send_push_to_user(
        int(existing_request["patient_id"]),
        "Doctor Request Update",
        status_messages[status],
        "/"
    )
    try:
        send_notification_email(
            existing_request["patient_email"],
            "Doctor Request Update - DermaAI",
            f"""Hello {existing_request['patient_username']},

Your doctor {current_user['username']} updated your consultation request.

Status: {status.title()}

Doctor's message:
{doctor_note or "No additional note provided."}

Please log in to DermaAI to view your request.

Regards,
DermaAI"""
        )
    except Exception as error:
        print(f"Patient email notification failed: {error}")

    return {
        "success": True,
        "message": f"Request marked as {status}.",
        "request_id": request_id,
        "status": status,
        "doctor_note": doctor_note
    }
# ============================================================
# CURRENT USER
# ============================================================

@app.get("/me")
def get_logged_in_user(
    current_user = Depends(get_current_user)
):

    return {

        "success": True,

        "user":
            current_user
    }


# ============================================================
# LOGOUT
# ============================================================

@app.post("/logout")
def logout_user(
    authorization: str = Header(default=None)
):

    if not authorization:

        raise HTTPException(
            status_code=401,
            detail="Authentication required."
        )

    if not authorization.startswith("Bearer "):

        raise HTTPException(
            status_code=401,
            detail="Invalid authentication format."
        )

    token = authorization[
        len("Bearer "):
    ].strip()

    if not token:

        raise HTTPException(
            status_code=401,
            detail="Invalid authentication token."
        )

    token_hash = hash_token(
        token
    )

    connection = get_database_connection()

    connection.execute(
        """
        DELETE FROM sessions
        WHERE token_hash = ?
        """,
        (token_hash,)
    )

    connection.commit()

    connection.close()

    return {

        "success": True,

        "message":
            "Logged out successfully."
    }


# ============================================================
# SAVE REPORT
# ============================================================

@app.post("/reports")
def create_report(
    report: dict,
    current_user = Depends(get_current_user)
):

    connection = get_database_connection()

    try:

        connection.execute(
            """
            INSERT INTO reports
            (
                user_id,
                image_path,
                risk_label,
                risk_confidence,
                higher_risk_probability,
                lower_risk_probability,
                risk_category,
                lesion_label,
                lesion_confidence,
                recommendation,
                gradcam_path,
                disclaimer,
                created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                current_user["id"],
                report.get("image_path"),
                report.get("risk_label"),
                report.get("risk_confidence"),
                report.get("higher_risk_probability"),
                report.get("lower_risk_probability"),
                report.get("risk_category"),
                report.get("lesion_label"),
                report.get("lesion_confidence"),
                report.get("recommendation"),
                report.get("gradcam_path"),
                report.get("disclaimer"),
                datetime.utcnow().isoformat()
            )
        )

        report_id = connection.execute(
            "SELECT last_insert_rowid()"
        ).fetchone()[0]

        connection.commit()

    finally:

        connection.close()

    return {
        "success": True,
        "message": "Report saved successfully.",
        "report_id": report_id
    }


# ============================================================
# VIEW SAVED REPORTS
# ============================================================

@app.get("/reports")
def get_reports(
    current_user = Depends(get_current_user)
):

    connection = get_database_connection()

    try:

        # ----------------------------------------------------
        # USER
        # ----------------------------------------------------

        if current_user["role"] == "user":

            rows = connection.execute(
                """
                SELECT
                    reports.id,
                    reports.user_id,
                    users.username,
                    reports.image_path,
                    reports.risk_label,
                    reports.risk_confidence,
                    reports.higher_risk_probability,
                    reports.lower_risk_probability,
                    reports.risk_category,
                    reports.lesion_label,
                    reports.lesion_confidence,
                    reports.recommendation,
                    reports.gradcam_path,
                    reports.disclaimer,
                    reports.created_at
                FROM reports
                JOIN users
                    ON users.id = reports.user_id
                WHERE reports.user_id = ?
                ORDER BY reports.id DESC
                """,
                (current_user["id"],)
            ).fetchall()

        # ----------------------------------------------------
        # DOCTOR
        # ----------------------------------------------------

        elif current_user["role"] == "doctor":

                        rows = connection.execute(
                """
                SELECT
                    reports.id,
                    reports.user_id,
                    users.username,
                    reports.image_path,
                    reports.risk_label,
                    reports.risk_confidence,
                    reports.higher_risk_probability,
                    reports.lower_risk_probability,
                    reports.risk_category,
                    reports.lesion_label,
                    reports.lesion_confidence,
                    reports.recommendation,
                    reports.gradcam_path,
                    reports.disclaimer,
                    reports.created_at
                FROM reports
                JOIN users
                    ON users.id = reports.user_id
                WHERE users.role = 'user'
                ORDER BY reports.id DESC
                """,
                ()
            ).fetchall()

        else:

            raise HTTPException(
                status_code=403,
                detail="Invalid user role."
            )

        # ----------------------------------------------------
        # CONVERT SQLITE ROWS TO JSON
        # ----------------------------------------------------

        reports = []

        for row in rows:

            reports.append(
                {
                    "id":
                        row["id"],

                    "user_id":
                        row["user_id"],

                    "username":
                        row["username"],

                    "image_path":
                        row["image_path"],

                    "risk_label":
                        row["risk_label"],

                    "risk_confidence":
                        row["risk_confidence"],

                    "higher_risk_probability":
                        row["higher_risk_probability"],

                    "lower_risk_probability":
                        row["lower_risk_probability"],

                    "risk_category":
    row["risk_category"],

                    "lesion_label":
                        row["lesion_label"],

                    "lesion_confidence":
                        row["lesion_confidence"],

                    "recommendation":
                        row["recommendation"],

                    "gradcam_path":
                        row["gradcam_path"],

                    "disclaimer":
                        row["disclaimer"],

                    "created_at":
                        row["created_at"]
                }
            )

    finally:

        connection.close()

    return {
        "success": True,
        "reports": reports
    }


# ============================================================
# DELETE SAVED REPORT (USER ONLY)
# ============================================================

@app.delete("/reports/{report_id}")
def delete_report(
    report_id: int,
    current_user = Depends(get_current_user)
):

    if current_user["role"] != "user":
        raise HTTPException(
            status_code=403,
            detail="Only users can delete their own reports."
        )

    connection = get_database_connection()

    try:

        cursor = connection.execute(
            """
            DELETE FROM reports
            WHERE id = ?
            AND user_id = ?
            """,
            (report_id, current_user["id"])
        )

        if cursor.rowcount == 0:
            raise HTTPException(
                status_code=404,
                detail="Report not found."
            )

        connection.commit()

    finally:
        connection.close()

    return {
        "success": True,
        "message": "Report deleted successfully."
    }


# ============================================================
# STATIC RESULT FILES
# ============================================================

app.mount(
    "/results",
    StaticFiles(directory=str(RESULTS_DIR)),
    name="results"
)

app.mount(
    "/uploads",
    StaticFiles(directory=UPLOADS_DIR),
    name="uploads"
)
app.mount(
    "/frontend",
    StaticFiles(directory=str(FRONTEND_DIR)),
    name="frontend"
)


# ============================================================
# BASIC ROOT ENDPOINT
# ============================================================

from pathlib import Path
from fastapi.responses import FileResponse

BASE_DIR = Path(__file__).resolve().parent.parent
FRONTEND_DIR = BASE_DIR / "frontend"


@app.get("/")
def root():
    return FileResponse(
        FRONTEND_DIR / "index.html"
    )


# ============================================================
# HEALTH CHECK
# ============================================================

@app.get("/health")
def health_check():

    return {
        "status": "healthy",
        "risk_model": "PAD-UFES-20 loaded",
        "lesion_model": "HAM10000 fine-tuned 7-class loaded",
        "gradcam": "available"
    }


# ============================================================
# IMAGE ANALYSIS ENDPOINT
# ============================================================

@app.post("/analyze")
async def analyze_image_api(
    file: UploadFile = File(...),
    current_user = Depends(get_current_user)
):

    # ========================================================
    # 1. VALIDATE FILE
    # ========================================================

    if not file.filename:

        raise HTTPException(
            status_code=400,
            detail="No filename provided."
        )

    allowed_extensions = {
        ".jpg",
        ".jpeg",
        ".png",
        ".webp"
    }

    file_extension = Path(
        file.filename
    ).suffix.lower()

    if file_extension not in allowed_extensions:

        raise HTTPException(
            status_code=400,
            detail=(
                "Unsupported image format. "
                "Use JPG, JPEG, PNG, or WEBP."
            )
        )

    # ========================================================
    # 2. CREATE UNIQUE FILE NAME
    # ========================================================

    unique_filename = (
        f"{uuid.uuid4().hex}"
        f"{file_extension}"
    )

    image_path = (
        UPLOADS_DIR /
        unique_filename
    )

    # ========================================================
    # 3. SAVE UPLOADED IMAGE
    # ========================================================

    try:

        with image_path.open("wb") as buffer:

            shutil.copyfileobj(
                file.file,
                buffer
            )

    except Exception as error:

        raise HTTPException(
            status_code=500,
            detail=f"Could not save image: {error}"
        )

    # ========================================================
    # 4. IMAGE QUALITY CHECK
    # ========================================================

    try:

        quality_pass = check_image_quality(
            image_path
        )

    except Exception as error:

        raise HTTPException(
            status_code=500,
            detail=f"Image quality check failed: {error}"
        )

    if not quality_pass:

        return {

            "success": True,

            "image": {

                "original_filename":
                    file.filename,

                "filename":
                    unique_filename,

                "path":
                    str(image_path),

                "url":
                    f"/uploads/{unique_filename}",

                "width":
                    None,

                "height":
                    None
            },

            "quality": {
                "status": "failed"
            },

            "message": (
                "Image quality is insufficient "
                "for preliminary AI analysis."
            ),

            "recommendations": [
                "Use good lighting.",
                "Keep the lesion clearly visible.",
                "Avoid excessive blur.",
                "Avoid extreme brightness or darkness.",
                "Keep the lesion inside the frame."
            ]
        }

    # ========================================================
    # 5. LOAD AND PREPROCESS IMAGE
    # ========================================================

    try:

        image, original_size = load_image(
            image_path
        )

    except Exception as error:

        raise HTTPException(
            status_code=500,
            detail=f"Could not process image: {error}"
        )

    # ========================================================
    # 5A. LESION SUITABILITY CHECK
    # ========================================================

    try:

        suitability_result = check_lesion_suitability(
            lesion_model,
            image
        )

    except Exception as error:

        raise HTTPException(
            status_code=500,
            detail=(
                f"Lesion suitability check failed: {error}"
            )
        )

    if not suitability_result["suitable"]:

        return {

            "success": True,

            "image": {

                "original_filename":
                    file.filename,

                "filename":
                    unique_filename,

                "path":
                    str(image_path),

                "url":
                    f"/uploads/{unique_filename}",

                "width":
                    original_size[0],

                "height":
                    original_size[1]
            },

            "quality": {
                "status": "passed"
            },

            "suitability":
                suitability_result,

            "analysis_status":
                "not_suitable",

            "message": (
                "Image not suitable for preliminary "
                "skin-lesion analysis."
            ),

            "recommendations": [
                "Use a clear image focused on the skin lesion.",
                "Ensure the lesion is visible inside the frame.",
                "Use good and even lighting.",
                "Avoid excessive blur or obstruction."
            ],

            "disclaimer": (
                "This system provides preliminary screening "
                "support only. It is NOT a medical diagnosis "
                "and should not replace evaluation by a "
                "qualified healthcare professional."
            )
        }

    # ========================================================
    # 6. PAD-UFES-20 PRELIMINARY RISK MODEL
    # ========================================================

    try:

        risk_prediction = risk_model.predict(
            image,
            verbose=0
        )

        risk_probabilities = (
            risk_prediction[0]
        )

        risk_index = int(
            risk_probabilities.argmax()
        )

        risk_label = RISK_CLASSES[
            risk_index
        ]

        risk_confidence = (
            float(
                risk_probabilities[
                    risk_index
                ]
            ) * 100
        )

    except Exception as error:

        raise HTTPException(
            status_code=500,
            detail=(
                f"Risk model analysis failed: {error}"
            )
        )

    # ========================================================
    # 7. HAM10000 7-CLASS LESION MODEL
    # ========================================================

    try:

        lesion_prediction = (
            lesion_model.predict(
                image,
                verbose=0
            )
        )

        lesion_probabilities = (
            lesion_prediction[0]
        )

        lesion_index = int(
            lesion_probabilities.argmax()
        )

        lesion_label = LESION_CLASSES[
            lesion_index
        ]

        lesion_confidence = (
            float(
                lesion_probabilities[
                    lesion_index
                ]
            ) * 100
        )

    except Exception as error:

        raise HTTPException(
            status_code=500,
            detail=(
                f"Lesion model analysis failed: {error}"
            )
        )

    # ========================================================
    # 8. PROJECT RISK GROUPING
    #
    # Higher-risk / concerning:
    # MEL, BCC, AKIEC
    #
    # Lower-risk / less concerning:
    # NV, BKL, DF, VASC
    #
    # Final risk is calculated from the combined
    # HAM10000 7-class probabilities.
    # ========================================================

    HIGHER_RISK_CLASSES = {
        "mel",
        "bcc",
        "akiec"
    }

    higher_risk_probability = sum(
        float(lesion_probabilities[index])
        for index, label in LESION_CLASSES.items()
        if label.lower() in HIGHER_RISK_CLASSES
    )

    lower_risk_probability = sum(
        float(lesion_probabilities[index])
        for index, label in LESION_CLASSES.items()
        if label.lower() not in HIGHER_RISK_CLASSES
    )

    risk_difference = abs(
        higher_risk_probability -
        lower_risk_probability
    )

    if risk_difference < 0.05:

        final_risk_label = (
            "Borderline / uncertain"
        )

    elif higher_risk_probability >= lower_risk_probability:

        final_risk_label = (
            "Higher-risk / concerning"
        )

    else:

        final_risk_label = (
            "Lower-risk / less concerning"
        )

    final_risk_confidence = (
        max(
            lower_risk_probability,
            higher_risk_probability
        ) * 100
    )

    # ========================================================
    # 9. TOP-3 LESION INDICATIONS
    # ========================================================

    sorted_classes = sorted(
        enumerate(lesion_probabilities),
        key=lambda item: item[1],
        reverse=True
    )

    top_three = []

    for index, probability in sorted_classes[:3]:

        top_three.append(
            {
                "class": LESION_CLASSES[index],

                "probability": round(
                    float(probability) * 100,
                    2
                )
            }
        )

    # ========================================================
    # 10. ALL LESION CLASS PROBABILITIES
    # ========================================================

    lesion_probabilities_result = {}

    for index, probability in sorted_classes:

        lesion_probabilities_result[
            LESION_CLASSES[index]
        ] = round(
            float(probability) * 100,
            2
        )

    # ========================================================
    # 11. PAD-UFES RISK PROBABILITIES
    #
    # These are retained separately for model information.
    # They are NOT used to override the project risk grouping.
    # ========================================================

    risk_probabilities_result = {}

    for index, probability in enumerate(
        risk_probabilities
    ):

        risk_probabilities_result[
            RISK_CLASSES[index]
        ] = round(
            float(probability) * 100,
            2
        )

    # ========================================================
    # 12. GRAD-CAM EXPLAINABILITY
    # ========================================================

    gradcam_result = {
        "status": "failed",
        "heatmap": None,
        "overlay": None
    }

    try:

        heatmap = generate_gradcam(
            lesion_model,
            image,
            lesion_index
        )

        heatmap_path, overlay_path = (
            save_gradcam_results(
                image_path,
                heatmap
            )
        )

        gradcam_result = {
            "status": "success",

            "heatmap": (
                f"/results/{heatmap_path.name}"
            ),

            "overlay": (
                f"/results/{overlay_path.name}"
            )
        }

    except Exception as error:

        gradcam_result = {
            "status": "failed",
            "heatmap": None,
            "overlay": None,
            "error": str(error)
        }

    # ========================================================
    # 13. RECOMMENDATION
    # ========================================================

    if final_risk_label == "Higher-risk / concerning":

        recommendation = (
            "The AI indicates a higher-risk/concerning pattern "
            "based on the AI-indicated lesion category. "
            "Consider discussing the result with a qualified "
            "healthcare professional."
        )

    else:

        recommendation = (
            "The AI indicates a lower-risk/less concerning "
            "pattern based on the AI-indicated lesion category. "
            "If the lesion changes, persists, or causes concern, "
            "seek evaluation from a qualified healthcare professional."
        )

    # ========================================================
    # 14. FINAL RESPONSE
    # ========================================================

    return {

        "success": True,

        # ----------------------------------------------------
        # IMAGE INFORMATION
        # ----------------------------------------------------

        "image": {

            "original_filename":
                file.filename,

            "filename":
                unique_filename,

            "path":
                str(image_path),

            "url":
                f"/uploads/{unique_filename}",

            "width":
                original_size[0],

            "height":
                original_size[1]
        },

        # ----------------------------------------------------
        # IMAGE QUALITY
        # ----------------------------------------------------

        "quality": {

            "status": "passed"
        },

        "suitability": suitability_result,

        "analysis_status": "completed",

        # ----------------------------------------------------
        # FINAL PRELIMINARY RISK ANALYSIS
        # ----------------------------------------------------

        "risk_analysis": {

            "result": final_risk_label,

            "confidence": round(
                final_risk_confidence,
                2
            ),

            "probabilities": {
                "Lower-risk / less concerning":
                    round(
                        lower_risk_probability * 100,
                        2
                    ),

                "Higher-risk / concerning":
                    round(
                        higher_risk_probability * 100,
                        2
                    )
            },

            "basis":
                "HAM10000 7-class probability grouping"
        },

        "pad_risk_analysis": {

            "probabilities":
                risk_probabilities_result,

            "description": (
                "Additional PAD-UFES-20 model output. "
                "This output is not used to determine "
                "the final project risk grouping."
            )
        },

        # ----------------------------------------------------
        # 7-CLASS LESION ANALYSIS
        # ----------------------------------------------------

        "lesion_analysis": {

            "indication": lesion_label,

            "confidence": round(
                lesion_confidence,
                2
            ),

            "top_3": top_three,

            "probabilities":
                lesion_probabilities_result
        },

        # ----------------------------------------------------
        # GRAD-CAM EXPLAINABILITY
        # ----------------------------------------------------

        "explainability": {

            "method": "Grad-CAM",

            "description": (
                "Grad-CAM highlights image regions "
                "that influenced the AI model's "
                "predicted lesion category."
            ),

            "result": gradcam_result
        },

        # ----------------------------------------------------
        # RECOMMENDATION
        # ----------------------------------------------------

        "recommendation": recommendation,

        # ----------------------------------------------------
        # SAFETY DISCLAIMER
        # ----------------------------------------------------

        "disclaimer": (
            "This AI-generated result is intended for "
            "preliminary screening support only. "
            "It is NOT a medical diagnosis and should "
            "not replace evaluation by a qualified "
            "healthcare professional."
        )
    }

# ============================================================
# SERVICE WORKER
# ============================================================

@app.get("/service-worker.js")
def service_worker():

    return FileResponse(
        FRONTEND_DIR / "service-worker.js",
        media_type="application/javascript"
    )


# ============================================================
# FRONTEND
# ============================================================

app.mount(
    "/app",
    StaticFiles(
        directory=str(FRONTEND_DIR),
        html=True
    ),
    name="frontend"
)
