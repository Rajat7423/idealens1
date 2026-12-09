from flask import Flask, render_template_string, request, jsonify, session, send_from_directory
from datetime import datetime
import os, re, json, uuid, math, urllib.request, urllib.error

app = Flask(__name__, static_folder=None)
app.secret_key = os.environ.get("SECRET_KEY", "idealens-dev-secret-change-me")
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"

def clean_text(value, limit=5000):
    return re.sub(r'\s+', ' ', str(value or '')).strip()[:limit]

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
    with open(os.path.join(os.path.dirname(__file__), "index.html"), encoding="utf-8") as page:
        return render_template_string(page.read())

@app.route("/style.css")
def stylesheet():
    return send_from_directory(os.path.dirname(__file__), "style.css")

@app.route("/app.js")
def javascript():
    return send_from_directory(os.path.dirname(__file__), "app.js")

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

@app.route("/market", methods=["POST"])
def market():
    data = request.get_json(silent=True) or {}
    names = [clean_text(x, 100) for x in data.get("competitors", []) if clean_text(x, 100)][:8]
    idea = clean_text(data.get("idea", ""), 1000)
    if not idea or not names:
        return jsonify({"error": "Add your idea and at least one competitor to compare."}), 400
    return jsonify({"items": [{"name": n, "compare_prompt": f"Compare {n} with this idea: {idea}", "questions": ["Which audience does it serve best?", "What is its clearest differentiator?", "Where could your product offer a better experience?"]} for n in names], "note": "Competitor names and questions are user-provided. This tool does not fetch live company or market data."})

@app.route("/calculator", methods=["POST"])
def calculator():
    data = request.get_json(silent=True) or {}
    try:
        monthly_cost = max(0, float(data.get("cost", 0)))
        price = max(0, float(data.get("price", 0)))
        variable = min(price, max(0, float(data.get("variable", 0))))
    except (TypeError, ValueError):
        return jsonify({"error": "Enter valid non-negative numbers."}), 400
    contribution = price - variable
    if contribution <= 0:
        return jsonify({"error": "Price per customer must be greater than variable cost."}), 400
    break_even = math.ceil(monthly_cost / contribution)
    return jsonify({"break_even_customers": break_even, "monthly_cost": round(monthly_cost, 2), "contribution": round(contribution, 2), "revenue_at_break_even": round(break_even * price, 2), "assumption": "Simple monthly estimate; excludes taxes, churn, one-time costs and seasonality."})

@app.route("/pitch", methods=["POST"])
def pitch():
    data = request.get_json(silent=True) or {}
    idea = clean_text(data.get("idea", ""), 1800)
    if len(idea.split()) < 8:
        return jsonify({"error": "Analyze an idea with at least 8 words first."}), 400
    audience = clean_text(data.get("audience", "a clearly defined first customer group"), 150) or "a clearly defined first customer group"
    slides = [
        ("Title", "IDEALENS PITCH OUTLINE", "A first draft generated from your idea."),
        ("Problem", "The problem to validate", f"Who experiences this: {audience}. Validate frequency, cost and current workarounds."),
        ("Solution", "The product hypothesis", idea),
        ("Why now", "Timing and context", "Describe the technology, behavior or regulation making this possible now; support with evidence."),
        ("Market", "Beachhead before scale", f"Start with {audience}. Estimate the reachable market from named customer counts and verified sources."),
        ("Business model", "How value becomes revenue", "Choose a pricing unit, test willingness to pay and model delivery costs."),
        ("Go to market", "Reach the first users", "Recruit interviewees through focused communities, partnerships or direct outreach; measure activation."),
        ("Competition", "Alternatives and differentiation", "Include direct products and current workarounds; explain a specific, defensible advantage."),
        ("Plan and ask", "Next 30 days", "Run customer interviews, test a prototype and report one traction metric. State the specific support or ask.")]
    return jsonify({"slides": [{"title": a, "headline": b, "body": c} for a,b,c in slides]})

@app.route("/roadmap", methods=["POST"])
def roadmap():
    data = request.get_json(silent=True) or {}
    idea = clean_text(data.get("idea", ""), 1800)
    if len(idea.split()) < 8:
        return jsonify({"error": "Analyze an idea with at least 8 words first."}), 400
    tasks = [
        ("Week 1 · Discover", ["Interview 5 target users", "Document current alternatives", "Write the riskiest assumption"]),
        ("Week 2 · Define", ["Choose one narrow user segment", "Write a measurable value proposition", "Sketch the smallest testable workflow"]),
        ("Week 3 · Build", ["Build a clickable prototype or thin MVP", "Instrument one activation metric", "Run 3 usability sessions"]),
        ("Week 4 · Validate", ["Test with 5 more target users", "Review results against your assumption", "Decide: iterate, narrow or stop"])]
    return jsonify({"weeks": [{"title": title, "tasks": items} for title, items in tasks], "context": idea})

@app.route("/mentor", methods=["POST"])
def mentor():
    data = request.get_json(silent=True) or {}
    idea, question = clean_text(data.get("idea", ""), 2000), clean_text(data.get("question", ""), 1200)
    if not question:
        return jsonify({"error": "Write a question for your startup mentor."}), 400
    api_key = os.environ.get("OPENAI_API_KEY")
    if api_key:
        payload = json.dumps({"model": os.environ.get("OPENAI_MODEL", "gpt-4o-mini"), "messages": [
            {"role":"system", "content":"You are a practical startup mentor. Give concise, evidence-aware guidance. Clearly label assumptions and never invent market facts."},
            {"role":"user", "content":f"Idea: {idea or 'Not provided'}\nQuestion: {question}"}], "temperature":0.4}).encode()
        req = urllib.request.Request("https://api.openai.com/v1/chat/completions", data=payload, headers={"Authorization": f"Bearer {api_key}", "Content-Type":"application/json"})
        try:
            with urllib.request.urlopen(req, timeout=25) as response:
                answer = json.loads(response.read()).get("choices", [{}])[0].get("message", {}).get("content", "")
            return jsonify({"answer": answer, "mode": "AI mentor"})
        except (urllib.error.URLError, TimeoutError, ValueError, KeyError, IndexError):
            pass
    return jsonify({"answer": "Offline mentor: turn the question into a testable assumption. Talk to 5 people in your target group, ask how they solve this today, and record specific examples before building. For pricing, test a concrete offer and ask for a paid pilot. For product scope, keep only the smallest feature that tests the core value. Share your exact question after setting OPENAI_API_KEY to enable tailored AI answers.", "mode": "Offline guidance"})

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)), debug=False)
