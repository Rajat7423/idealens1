from flask import Flask, render_template, request, jsonify, session
from datetime import datetime
import os, re, json, uuid

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "idealens-dev-secret-change-me")

def analyze_idea(raw):
    idea = re.sub(r'\s+', ' ', (raw or '').strip())
    words = re.findall(r"[A-Za-z0-9']+", idea)
    lower = idea.lower()
    if len(words) < 8:
        return {"error": "Please describe your idea in at least 8 words so the analysis is meaningful."}

    signals = {
        "problem_clarity": ["problem", "solve", "issue", "challenge", "pain", "help", "reduce"],
        "market_potential": ["customer", "user", "market", "business", "student", "company", "people", "industry"],
        "technology": ["ai", "machine learning", "app", "platform", "software", "iot", "automation", "data", "cloud"],
        "execution": ["build", "develop", "prototype", "mvp", "launch", "system", "website", "mobile"],
        "impact": ["save", "improve", "access", "sustainable", "efficient", "time", "cost", "impact"]
    }
    counts = {k: sum(1 for term in terms if term in lower) for k, terms in signals.items()}
    length_bonus = min(12, len(words) // 8)
    scores = {
        "Originality": min(96, 54 + counts["technology"] * 5 + counts["impact"] * 2 + length_bonus),
        "Feasibility": min(96, 52 + counts["execution"] * 7 + counts["technology"] * 3 + length_bonus),
        "Market potential": min(97, 50 + counts["market_potential"] * 7 + counts["problem_clarity"] * 3 + length_bonus),
        "Social impact": min(96, 48 + counts["impact"] * 8 + counts["problem_clarity"] * 2 + length_bonus)
    }
    overall = round(sum(scores.values()) / len(scores))
    strengths, weaknesses, steps = [], [], []
    if counts["problem_clarity"]:
        strengths.append("The description signals a real problem or user pain point.")
    if counts["technology"]:
        strengths.append("A technology direction is visible, giving the concept a starting implementation path.")
    if counts["market_potential"]:
        strengths.append("Potential users or customer groups are mentioned.")
    if counts["impact"]:
        strengths.append("The idea communicates a possible efficiency or social benefit.")
    if not strengths:
        strengths.append("The concept has a starting point that can be shaped into a clearer product hypothesis.")
    if not counts["market_potential"]:
        weaknesses.append("The target customer is not specific. Define one primary user segment.")
    if not counts["problem_clarity"]:
        weaknesses.append("The exact problem is unclear. Explain who faces it and how often.")
    if not counts["execution"]:
        weaknesses.append("The first buildable version is missing. Describe a small MVP.")
    if not counts["technology"]:
        weaknesses.append("The solution approach is broad. Name the core technology or workflow.")
    if not counts["impact"]:
        weaknesses.append("The measurable outcome is unclear. Add one metric such as time saved or cost reduced.")
    if len(words) < 25:
        weaknesses.append("The description is brief. Add user journey, alternatives and expected outcome.")
    steps = [
        "Interview 5–10 people from your target user group and validate the problem.",
        "Write a one-sentence value proposition: for whom, what problem, and why your solution is better.",
        "Build an MVP with only the 2–3 features needed to test the core assumption.",
        "Choose one success metric and test it with real users before expanding."
    ]
    if counts["technology"]:
        stack = ["React or Next.js", "Python + FastAPI", "PostgreSQL", "Cloud hosting and analytics"]
    else:
        stack = ["Figma for workflow prototype", "React or Next.js for interface", "Python + FastAPI for backend", "PostgreSQL for structured data"]
    return {
        "idea": idea, "overall": overall, "scores": scores,
        "verdict": "Promising concept" if overall >= 75 else "Good starting point" if overall >= 62 else "Needs sharper validation",
        "strengths": strengths, "weaknesses": weaknesses, "roadmap": steps, "stack": stack,
        "word_count": len(words), "created_at": datetime.now().strftime("%d %b %Y, %I:%M %p"),
        "disclaimer": "This is an early-stage heuristic assessment, not market research or a guarantee of success."
    }

@app.route("/")
def home():
    return render_template("index.html")

@app.route("/analyze", methods=["POST"])
def analyze():
    data = request.get_json(silent=True) or request.form
    result = analyze_idea(data.get("idea", ""))
    if not result.get("error"):
        history = session.get("history", [])
        history.insert(0, {"id": str(uuid.uuid4())[:8], "idea": result["idea"][:90], "score": result["overall"], "date": result["created_at"]})
        session["history"] = history[:8]
    return jsonify(result)

@app.route("/history")
def history():
    return jsonify(session.get("history", []))

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)), debug=False)
