import sqlite3
from functools import wraps
from urllib.parse import quote_plus
from datetime import datetime

from flask import Flask, render_template, request, redirect, session
from werkzeug.security import generate_password_hash, check_password_hash

import firebase_admin
from firebase_admin import credentials, firestore

from database import create_db


app = Flask(__name__)

# ---------------- SECURITY CONFIG ----------------

app.secret_key = "votara_secure_secret_key_2026"

app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
app.config["SESSION_COOKIE_SECURE"] = False  # True করলে HTTPS production এ ভালো
app.config["PERMANENT_SESSION_LIFETIME"] = 3600


# ---------------- AUTO DATABASE CREATE ----------------

create_db()


# ---------------- DATABASE CONNECTION ----------------

def get_db():
    return sqlite3.connect("votara.db")


# ---------------- FIREBASE CONNECTION ----------------

try:
    cred = credentials.Certificate("firebase_key.json")

    if not firebase_admin._apps:
        firebase_admin.initialize_app(cred)

    firebase_db = firestore.client()

except Exception as error:
    firebase_db = None
    print("Firebase is not configured. Feedback storage is disabled.")


# ---------------- LOGIN REQUIRED DECORATOR ----------------

def login_required(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        if "user" not in session:
            return redirect("/login")
        return func(*args, **kwargs)
    return wrapper


# ---------------- HOME ----------------

@app.route("/")
def home():
    return render_template("index.html")


# ---------------- REGISTER ----------------

@app.route("/register", methods=["GET", "POST"])
def register():
    message = ""

    if request.method == "POST":
        username = request.form["username"].strip()
        password = request.form["password"].strip()

        if len(username) < 3:
            message = "Username must be at least 3 characters."

        elif len(password) < 4:
            message = "Password must be at least 4 characters."

        else:
            try:
                conn = get_db()
                cursor = conn.cursor()

                hashed_password = generate_password_hash(password)

                cursor.execute(
                    "INSERT INTO users (username, password) VALUES (?, ?)",
                    (username, hashed_password)
                )

                conn.commit()
                conn.close()

                message = "Registration successful. Please login now."

            except sqlite3.IntegrityError:
                message = "Username already exists."

    return render_template("register.html", message=message)


# ---------------- LOGIN ----------------

@app.route("/login", methods=["GET", "POST"])
def login():
    message = ""

    if request.method == "POST":
        username = request.form["username"].strip()
        password = request.form["password"].strip()

        conn = get_db()
        cursor = conn.cursor()

        cursor.execute("SELECT * FROM users WHERE username=?", (username,))
        user = cursor.fetchone()

        conn.close()

        if user and check_password_hash(user[2], password):
            session["user"] = username
            session.permanent = True
            return redirect("/dashboard")

        message = "Invalid username or password."

    return render_template("login.html", message=message)


# ---------------- LOGOUT ----------------

@app.route("/logout")
def logout():
    session.pop("user", None)
    return redirect("/login")


# ---------------- DASHBOARD ----------------

@app.route("/dashboard")
@login_required
def dashboard():
    return render_template("dashboard.html")


# ---------------- ELIGIBILITY CHECKER ----------------

@app.route("/eligibility", methods=["GET", "POST"])
@login_required
def eligibility():
    result = ""
    status = ""

    if request.method == "POST":
        try:
            age = int(request.form["age"])
            citizen = request.form["citizen"]

            if age >= 18 and citizen == "yes":
                result = "You are eligible to vote."
                status = "success"
            else:
                result = "You are not eligible to vote."
                status = "danger"

        except ValueError:
            result = "Please enter a valid age."
            status = "danger"

    return render_template("eligibility.html", result=result, status=status)


# ---------------- READINESS SCORE ----------------

@app.route("/score", methods=["GET", "POST"])
@login_required
def score():
    score_value = None
    advice = ""

    if request.method == "POST":
        try:
            age = int(request.form["age"])
            citizen = request.form["citizen"]
            registered = request.form["registered"]
            location = request.form["location"]

            total = 0

            if age >= 18:
                total += 40

            if citizen == "yes":
                total += 30

            if registered == "yes":
                total += 20

            if location == "yes":
                total += 10

            score_value = total

            if total >= 80:
                advice = "Excellent. You are almost fully ready."
            elif total >= 50:
                advice = "Good progress. Complete your missing steps."
            else:
                advice = "You need more preparation before voting."

        except ValueError:
            advice = "Please enter a valid age."

    return render_template("score.html", score=score_value, advice=advice)


# ---------------- ELECTION TIMELINE ----------------

@app.route("/timeline")
@login_required
def timeline():
    steps = [
        {
            "title": "1. Voter Registration",
            "description": "Citizens register with valid identity information before the deadline."
        },
        {
            "title": "2. Verification",
            "description": "Election authority verifies voter details and confirms eligibility."
        },
        {
            "title": "3. Campaign Period",
            "description": "Candidates share policies, plans, and promises with voters."
        },
        {
            "title": "4. Voting Day",
            "description": "Eligible voters visit the polling center and cast their vote."
        },
        {
            "title": "5. Vote Counting",
            "description": "Votes are counted carefully under official supervision."
        },
        {
            "title": "6. Result Announcement",
            "description": "Final results are published after counting and verification."
        }
    ]

    return render_template("timeline.html", steps=steps)


# ---------------- STEP-BY-STEP GUIDE ----------------

@app.route("/guide", methods=["GET", "POST"])
@login_required
def guide():
    steps = [
        "Confirm your voting eligibility.",
        "Complete voter registration before the deadline.",
        "Verify your identity and voter information.",
        "Check your polling location.",
        "Visit the polling station on voting day.",
        "Cast your vote carefully.",
        "Follow official sources for result updates."
    ]

    if "guide_step" not in session:
        session["guide_step"] = 0

    if request.method == "POST":
        action = request.form.get("action")

        if action == "next":
            session["guide_step"] = (session["guide_step"] + 1) % len(steps)

        elif action == "reset":
            session["guide_step"] = 0

    return render_template(
        "guide.html",
        step=steps[session["guide_step"]],
        step_no=session["guide_step"] + 1,
        total=len(steps)
    )


# ---------------- MINI ASSISTANT ----------------

@app.route("/assistant", methods=["GET", "POST"])
@login_required
def assistant():
    response = ""

    if request.method == "POST":
        question = request.form["message"].lower().strip()

        if "register" in question or "registration" in question:
            response = "To register, submit valid identity information before the registration deadline."

        elif "eligible" in question or "eligibility" in question:
            response = "A voter generally needs to be 18 or older and a citizen."

        elif "vote" in question or "voting" in question:
            response = "On voting day, go to your assigned polling station, verify your identity, and cast your vote."

        elif "timeline" in question or "process" in question:
            response = "Election process: Registration → Verification → Campaign → Voting → Counting → Result."

        elif "location" in question or "polling" in question:
            response = "You should check your assigned polling location before election day."

        elif "result" in question:
            response = "Election results are announced after official counting and verification."

        elif "help" in question:
            response = "You can ask about registration, eligibility, voting steps, timeline, polling location, or results."

        else:
            response = "I can help with registration, eligibility, voting steps, timeline, polling location, and results."

    return render_template("assistant.html", response=response)


# ---------------- GOOGLE MAPS LOCATION HELPER ----------------

@app.route("/location", methods=["GET", "POST"])
@login_required
def location():
    map_link = ""
    area = ""

    if request.method == "POST":
        area = request.form["area"].strip()

        if area:
            search_query = quote_plus(area + " polling station")
            map_link = f"https://www.google.com/maps/search/{search_query}"

    return render_template("location.html", map_link=map_link, area=area)


# ---------------- FIREBASE FEEDBACK SYSTEM ----------------

@app.route("/feedback", methods=["GET", "POST"])
@login_required
def feedback():
    message = ""

    if request.method == "POST":
        name = request.form["name"].strip()
        email = request.form["email"].strip()
        rating = request.form["rating"]
        feedback_text = request.form["feedback"].strip()

        if not name or not email or not feedback_text:
            message = "Please fill all required fields."

        elif firebase_db is None:
            message = "Firebase is not connected. Please check firebase_key.json."

        else:
            firebase_db.collection("feedbacks").add({
                "username": session.get("user"),
                "name": name,
                "email": email,
                "rating": rating,
                "feedback": feedback_text,
                "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            })

            message = "Feedback submitted successfully to Firebase."

    return render_template("feedback.html", message=message)


# ---------------- RUN APP ----------------

if __name__ == "__main__":
    app.run(debug=True)