from flask import Flask, render_template_string, request, jsonify, session, send_from_directory
from datetime import datetime
import os, re, json, uuid, math, urllib.request, urllib.error

app = Flask(__name__, static_folder=None)
app.secret_key = os.environ.get("SECRET_KEY", "idealens-dev-secret-change-me")
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
app.config["SESSION_COOKIE_SECURE"] = os.environ.get("COOKIE_SECURE", "false").lower() == "true"
app.config["MAX_CONTENT_LENGTH"] = 64 * 1024

@app.after_request
def security_headers(response):
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
    return response

LANG = {
    "en": {"short": "Please describe your idea in at least 8 words so the analysis is meaningful.", "verdict_good": "Promising concept", "verdict_mid": "Good starting point", "verdict_low": "Needs sharper validation", "problem": "The description signals a real problem or user pain point.", "tech": "A technology direction is visible, giving the concept a starting implementation path.", "customers": "Potential users or customer groups are mentioned.", "impact": "The idea communicates a possible efficiency or social benefit.", "generic": "The concept has a starting point that can be shaped into a clearer product hypothesis.", "target": "The target customer is not specific. Define one primary user segment.", "problem_missing": "The exact problem is unclear. Explain who faces it and how often.", "mvp": "The first buildable version is missing. Describe a small MVP.", "solution": "The solution approach is broad. Name the core technology or workflow.", "metric": "The measurable outcome is unclear. Add one metric such as time saved or cost reduced.", "brief": "The description is brief. Add user journey, alternatives and expected outcome.", "steps": ["Interview 5–10 people from your target user group and validate the problem.", "Write a one-sentence value proposition: for whom, what problem, and why your solution is better.", "Build an MVP with only the 2–3 features needed to test the core assumption.", "Choose one success metric and test it with real users before expanding."], "disclaimer": "This is an early-stage heuristic assessment, not market research or a guarantee of success."},
    "hi": {"short": "बेहतर विश्लेषण के लिए अपना आइडिया कम से कम 8 शब्दों में लिखें।", "verdict_good": "शुरू करने लायक आइडिया", "verdict_mid": "अच्छी शुरुआत", "verdict_low": "और जाँच की ज़रूरत", "problem": "आपके विवरण में ग्राहक की समस्या या परेशानी दिखती है।", "tech": "आइडिया में तकनीक की दिशा दिखती है, जिससे पहला संस्करण बनाया जा सकता है।", "customers": "संभावित ग्राहक या उपयोगकर्ता समूह बताए गए हैं।", "impact": "आइडिया समय, लागत या समाज को बेहतर करने का लाभ बताता है।", "generic": "यह शुरुआती विचार है जिसे और स्पष्ट उत्पाद योजना में बदला जा सकता है।", "target": "ग्राहक अभी स्पष्ट नहीं है। पहले एक खास ग्राहक समूह चुनें।", "problem_missing": "समस्या साफ़ नहीं है। बताएं किसे यह परेशानी होती है और कितनी बार।", "mvp": "पहला छोटा उत्पाद संस्करण स्पष्ट नहीं है। सीमित MVP बताएं।", "solution": "हल का तरीका व्यापक है। मुख्य तकनीक या काम करने का तरीका बताएं।", "metric": "नतीजा मापना कठिन है। जैसे समय बचत या कम लागत, एक माप जोड़ें।", "brief": "विवरण छोटा है। ग्राहक का अनुभव, मौजूदा विकल्प और अपेक्षित नतीजा जोड़ें।", "steps": ["अपने ग्राहक समूह के 5–10 लोगों से बात करके समस्या की पुष्टि करें।", "एक वाक्य में बताएं: किसके लिए, कौन सी समस्या और आपका हल बेहतर क्यों है।", "मुख्य धारणा जाँचने के लिए केवल 2–3 ज़रूरी सुविधाओं वाला MVP बनाएं।", "एक सफलता माप चुनें और विस्तार से पहले असली ग्राहकों के साथ जाँचें।"], "disclaimer": "यह शुरुआती संकेतों पर आधारित अनुमान है, बाज़ार शोध या सफलता की गारंटी नहीं।"},
    "hinglish": {"short": "Meaningful analysis ke liye idea kam se kam 8 words mein describe karein.", "verdict_good": "Promising idea", "verdict_mid": "Achhi shuruaat", "verdict_low": "Thodi aur validation chahiye", "problem": "Description mein customer ki real problem ya pain point dikh raha hai.", "tech": "Technology ki direction dikh rahi hai, jisse first version build ho sakta hai.", "customers": "Potential customer ya user group mention hua hai.", "impact": "Idea time, cost ya social benefit improve karne ka signal deta hai.", "generic": "Yeh starting point hai; ise clearer product plan mein shape kar sakte hain.", "target": "Target customer specific nahi hai. Pehle ek primary segment choose karein.", "problem_missing": "Exact problem clear nahi. Batayein kisko aur kitni baar yeh issue hota hai.", "mvp": "First buildable version missing hai. Ek small MVP describe karein.", "solution": "Solution broad hai. Core technology ya workflow ka naam dein.", "metric": "Outcome measurable nahi. Jaise time saved ya cost reduced, ek metric add karein.", "brief": "Description short hai. User journey, alternatives aur expected result add karein.", "steps": ["Target group ke 5–10 logon se baat karke problem validate karein.", "Ek sentence mein likhein: kiske liye, kya problem, aur aapka solution better kyun.", "Core assumption test karne ke liye sirf 2–3 features wala MVP banayein.", "Ek success metric choose karke expand karne se pehle real users ke saath test karein."], "disclaimer": "Yeh early-stage estimate hai, market research ya success ki guarantee nahi."}
}

def language(data=None):
    value = (data or {}).get("language") or session.get("language", "en")
    value = value if value in LANG else "en"
    session["language"] = value
    return LANG[value]

def clean_text(value, limit=5000):
    return re.sub(r'\s+', ' ', str(value or '')).strip()[:limit]

def analyze_idea(raw, lang="en"):
    idea = re.sub(r'\s+', ' ', (raw or '').strip())
    words = re.findall(r"[A-Za-z0-9']+", idea)
    lower = idea.lower()
    if len(words) < 8:
        return {"error": LANG[lang]["short"]}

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
    t = LANG[lang]
    if counts["problem_clarity"]:
        strengths.append(t["problem"])
    if counts["technology"]:
        strengths.append(t["tech"])
    if counts["market_potential"]:
        strengths.append(t["customers"])
    if counts["impact"]:
        strengths.append(t["impact"])
    if not strengths:
        strengths.append(t["generic"])
    if not counts["market_potential"]:
        weaknesses.append(t["target"])
    if not counts["problem_clarity"]:
        weaknesses.append(t["problem_missing"])
    if not counts["execution"]:
        weaknesses.append(t["mvp"])
    if not counts["technology"]:
        weaknesses.append(t["solution"])
    if not counts["impact"]:
        weaknesses.append(t["metric"])
    if len(words) < 25:
        weaknesses.append(t["brief"])
    steps = t["steps"]
    if counts["technology"]:
        stack = ["React or Next.js", "Python + FastAPI", "PostgreSQL", "Cloud hosting and analytics"]
    else:
        stack = ["Figma for workflow prototype", "React or Next.js for interface", "Python + FastAPI for backend", "PostgreSQL for structured data"]
    return {
        "idea": idea, "overall": overall, "scores": scores,
        "verdict": t["verdict_good"] if overall >= 75 else t["verdict_mid"] if overall >= 62 else t["verdict_low"],
        "strengths": strengths, "weaknesses": weaknesses, "roadmap": steps, "stack": stack,
        "word_count": len(words), "created_at": datetime.now().strftime("%d %b %Y, %I:%M %p"),
        "disclaimer": t["disclaimer"]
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
    language(data)
    result = analyze_idea(data.get("idea", ""), session["language"])
    if not result.get("error"):
        history = session.get("history", [])
        history.insert(0, {"id": str(uuid.uuid4())[:8], "idea": result["idea"][:90], "score": result["overall"], "date": result["created_at"]})
        session["history"] = history[:8]
    return jsonify(result), 400 if result.get("error") else 200

@app.route("/history")
def history():
    return jsonify(session.get("history", []))

@app.route("/market", methods=["POST"])
def market():
    data = request.get_json(silent=True) or {}
    language(data)
    language(data)
    names = [clean_text(x, 100) for x in data.get("competitors", []) if clean_text(x, 100)][:8]
    idea = clean_text(data.get("idea", ""), 1000)
    if not idea or not names:
        return jsonify({"error": "Add your idea and at least one competitor to compare."}), 400
    prompts = {"en": ["Which audience does it serve best?", "What is its clearest difference?", "Where could your product offer a better experience?"], "hi": ["यह किस ग्राहक समूह को सबसे अच्छी सेवा देता है?", "इसकी सबसे साफ़ खासियत क्या है?", "आपका उत्पाद कहाँ बेहतर अनुभव दे सकता है?"], "hinglish": ["Yeh kis audience ko best serve karta hai?", "Iska clearest difference kya hai?", "Aapka product kahan better experience de sakta hai?"]}
    notes = {"en":"Competitor names and questions are user-provided. This tool does not fetch live market data.","hi":"प्रतिस्पर्धियों के नाम और सवाल आपने दिए हैं। यह टूल लाइव बाज़ार डेटा नहीं लाता।","hinglish":"Competitor names aur questions aapne diye hain. Yeh tool live market data fetch nahi karta."}
    return jsonify({"items": [{"name": n, "compare_prompt": f"{n} · {idea}", "questions": prompts[session["language"]]} for n in names], "note": notes[session["language"]]})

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
    language(data)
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
    if session["language"] == "hi":
        slides = [("शीर्षक", "आइडिया पिच रूपरेखा", "आपके आइडिया से बना पहला मसौदा।"), ("समस्या", "जाँचने वाली समस्या", f"ग्राहक: {audience}। समस्या कितनी बार और कितना असर करती है, यह जाँचें।"), ("हल", "उत्पाद का विचार", idea), ("अभी क्यों", "समय और संदर्भ", "बताएं क्या बदला है और उसका प्रमाण दें।"), ("बाज़ार", "पहले ग्राहक समूह", f"{audience} से शुरू करें और असली स्रोतों से ग्राहक संख्या जोड़ें।"), ("कमाई", "मूल्य से आय", "कीमत तय करने का तरीका चुनें और ग्राहक की भुगतान इच्छा जाँचें।"), ("ग्राहक तक पहुँचना", "पहले उपयोगकर्ता", "समुदाय, साझेदारी या सीधे संपर्क से ग्राहक खोजें।"), ("प्रतिस्पर्धा", "विकल्प और खासियत", "सीधे उत्पाद और आज के कामचलाऊ तरीकों की तुलना करें।"), ("योजना", "अगले 30 दिन", "ग्राहक बातचीत और नमूना जाँचें; एक नतीजा और अपनी ज़रूरत बताएं।")]
    elif session["language"] == "hinglish":
        slides = [("Title", "Idea pitch outline", "Aapke idea se bana first draft."), ("Problem", "Validate karne wali problem", f"Customers: {audience}. Frequency, cost aur current workaround validate karein."), ("Solution", "Product hypothesis", idea), ("Why now", "Timing aur context", "Batayein abhi kya change hua; evidence add karein."), ("Market", "Pehle narrow customer group", f"{audience} se start karein. Real sources se count estimate karein."), ("Business model", "Value se revenue", "Pricing unit choose karke willingness to pay test karein."), ("Go to market", "First users tak pahunch", "Communities, partnerships ya direct outreach se users recruit karein."), ("Competition", "Alternatives aur difference", "Direct products aur current workarounds compare karein."), ("Plan", "Next 30 days", "Customer interviews aur prototype test karein; ek metric aur ask batayein.")]
    return jsonify({"slides": [{"title": a, "headline": b, "body": c} for a,b,c in slides]})

@app.route("/roadmap", methods=["POST"])
def roadmap():
    data = request.get_json(silent=True) or {}
    language(data)
    idea = clean_text(data.get("idea", ""), 1800)
    if len(idea.split()) < 8:
        return jsonify({"error": "Analyze an idea with at least 8 words first."}), 400
    tasks = [
        ("Week 1 · Discover", ["Interview 5 target users", "Document current alternatives", "Write the riskiest assumption"]),
        ("Week 2 · Define", ["Choose one narrow user segment", "Write a measurable value proposition", "Sketch the smallest testable workflow"]),
        ("Week 3 · Build", ["Build a clickable prototype or thin MVP", "Instrument one activation metric", "Run 3 usability sessions"]),
        ("Week 4 · Validate", ["Test with 5 more target users", "Review results against your assumption", "Decide: iterate, narrow or stop"])]
    if session["language"] == "hi":
        tasks = [("सप्ताह 1 · खोजें", ["5 संभावित ग्राहकों से बात करें", "आज के विकल्प लिखें", "सबसे जोखिम वाली धारणा लिखें"]), ("सप्ताह 2 · तय करें", ["एक खास ग्राहक समूह चुनें", "मापने योग्य लाभ लिखें", "सबसे छोटे परीक्षण का चित्र बनाएं"]), ("सप्ताह 3 · बनाएं", ["छोटा नमूना या MVP बनाएं", "एक उपयोग माप जोड़ें", "3 लोगों के साथ जाँचें"]), ("सप्ताह 4 · पुष्टि करें", ["5 और ग्राहकों के साथ जाँचें", "नतीजों की धारणा से तुलना करें", "फैसला करें: सुधारें, सीमित करें या रोकें"])]
    elif session["language"] == "hinglish":
        tasks = [("Week 1 · Discover", ["5 target users se interview karein", "Current alternatives note karein", "Riskiest assumption likhein"]), ("Week 2 · Define", ["Ek narrow customer segment choose karein", "Measurable benefit likhein", "Small test ka sketch banayein"]), ("Week 3 · Build", ["Prototype ya small MVP banayein", "Ek usage metric track karein", "3 users ke saath test karein"]), ("Week 4 · Validate", ["5 aur users ke saath test karein", "Results ko assumption se compare karein", "Decide karein: improve, narrow ya stop"])]
    return jsonify({"weeks": [{"title": title, "tasks": items} for title, items in tasks], "context": idea})

@app.route("/mentor", methods=["POST"])
def mentor():
    data = request.get_json(silent=True) or {}
    selected_language = language(data)
    idea, question = clean_text(data.get("idea", ""), 2000), clean_text(data.get("question", ""), 1200)
    if not question:
        return jsonify({"error": "Write a question for your startup mentor."}), 400
    api_key = os.environ.get("OPENAI_API_KEY")
    if api_key:
        payload = json.dumps({"model": os.environ.get("OPENAI_MODEL", "gpt-4o-mini"), "messages": [
            {"role":"system", "content":f"You are a practical startup mentor. Answer in {session['language']} (en=Simple English, hi=Hindi, hinglish=Hinglish). Use plain language, explain difficult business terms, be concise and evidence-aware. Clearly label assumptions and never invent market facts."},
            {"role":"user", "content":f"Idea: {idea or 'Not provided'}\nQuestion: {question}"}], "temperature":0.4}).encode()
        req = urllib.request.Request("https://api.openai.com/v1/chat/completions", data=payload, headers={"Authorization": f"Bearer {api_key}", "Content-Type":"application/json"})
        try:
            with urllib.request.urlopen(req, timeout=25) as response:
                answer = json.loads(response.read()).get("choices", [{}])[0].get("message", {}).get("content", "")
            return jsonify({"answer": answer, "mode": "AI mentor"})
        except (urllib.error.URLError, TimeoutError, ValueError, KeyError, IndexError):
            pass
    answers = {
        "en": "Start by turning your question into something you can test. Talk to 5 people in your target group and ask how they handle this today. For pricing, make a clear offer and ask whether they would pay for a small pilot. Build only the smallest feature that tests the main benefit. These are general steps; add OPENAI_API_KEY for a tailored AI reply.",
        "hi": "पहले अपने सवाल को ऐसी बात बनाएं जिसे जाँचा जा सके। अपने ग्राहक समूह के 5 लोगों से पूछें कि वे आज यह काम कैसे करते हैं। कीमत जाँचने के लिए एक साफ़ ऑफर दें और पूछें कि क्या वे छोटे पायलट के लिए पैसे देंगे। सिर्फ़ वही छोटी सुविधा बनाएं जो मुख्य लाभ को जाँचती है। यह सामान्य सलाह है; खास AI जवाब के लिए OPENAI_API_KEY जोड़ें।",
        "hinglish": "Pehle question ko ek testable assumption banayein. Apne target group ke 5 logon se poochhein ki aaj woh yeh kaam kaise karte hain. Pricing ke liye clear offer dein aur poochhein kya woh small pilot ke liye pay karenge. Sirf wahi chhota feature banayein jo main benefit test kare. Yeh general guidance hai; tailored AI reply ke liye OPENAI_API_KEY add karein."
    }
    return jsonify({"answer": answers[session["language"]], "mode": "Offline guidance"})

@app.route("/generate-ideas", methods=["POST"])
def generate_ideas():
    data = request.get_json(silent=True) or {}
    language(data)
    lang = session["language"]
    fields = {key: clean_text(data.get(key, ""), limit) for key, limit in {
        "category": 100, "industry": 100, "location": 120, "budget": 60,
        "skills": 250, "customers": 180, "mode": 30, "experience": 30
    }.items()}
    if not any(fields[k] for k in ("category", "industry", "skills", "customers")):
        return jsonify({"error": "Add a category, industry, skill or target customer to tailor your ideas."}), 400
    labels = {"en": ["Problem", "Solution", "Target customers", "Why choose it", "What you need", "Startup cost", "How it earns", "Difficulty", "Growth opportunity"],
              "hi": ["समस्या", "हल", "ग्राहक", "इसे क्यों चुनें", "ज़रूरी चीज़ें", "शुरुआती खर्च", "कमाई का तरीका", "कठिनाई", "बढ़ने का मौका"],
              "hinglish": ["Problem", "Solution", "Target customers", "Aapko kyun chunein", "Kya chahiye", "Starting cost", "Earning kaise", "Difficulty", "Growth chance"]}[lang]
    prompt = f"Generate exactly 3 realistic early-stage business ideas as a JSON object with an 'ideas' array. Each idea has keys title, problem, solution, target_audience, usp, resources (array), startup_cost, revenue_model, difficulty, growth_opportunities. Answer in { {'en':'simple English','hi':'Hindi','hinglish':'Hinglish'}[lang] }. Use beginner-friendly words, Indian rupees when location is India, approximate cost ranges, and label estimates as estimates. Never claim current market facts. Inputs: {json.dumps(fields, ensure_ascii=False)}"
    api_key = os.environ.get("OPENAI_API_KEY")
    if api_key:
        try:
            payload = json.dumps({"model": os.environ.get("OPENAI_MODEL", "gpt-4o-mini"), "messages": [{"role":"system", "content":"You create practical small business concepts. Return only valid JSON."}, {"role":"user", "content":prompt}], "temperature":0.7, "response_format":{"type":"json_object"}}).encode()
            req = urllib.request.Request("https://api.openai.com/v1/chat/completions", data=payload, headers={"Authorization": f"Bearer {api_key}", "Content-Type":"application/json"})
            with urllib.request.urlopen(req, timeout=30) as response:
                content = json.loads(response.read())["choices"][0]["message"]["content"]
            result = json.loads(content)
            ideas = result.get("ideas", []) if isinstance(result, dict) else result
            if isinstance(ideas, list) and ideas:
                return jsonify({"ideas": ideas[:3], "mode":"AI generated", "language":lang})
        except (urllib.error.URLError, TimeoutError, ValueError, KeyError, IndexError):
            pass
    # A transparent starter set when no AI key is configured. Costs are broad estimates, not quotes.
    topic = fields["category"] or fields["industry"] or (fields["skills"].split(",")[0] if fields["skills"] else "local services")
    customer = fields["customers"] or ("nearby households" if fields["mode"] != "Online" else "small online sellers")
    loc = f" in {fields['location']}" if fields["location"] else ""
    budget = fields["budget"] or "a small starter budget"
    templates = {
        "en": [(f"{topic} starter service", f"{customer} need a simpler way to handle {topic.lower()} tasks{loc}.", f"Offer a focused {topic.lower()} service, starting manually before building software.", ["A narrow service package", "A simple booking or order form", "A small pilot with 5 customers"], "₹10,000–₹60,000 estimate", "Charge per service or monthly package", "Low to medium", "Add repeat plans, referrals and nearby service areas"),
                (f"{topic} learning kit", f"Beginners in {topic.lower()} find it hard to know what to practice first.", "Sell a guided starter kit or short workshop with practical tasks.", ["A small curriculum or kit", "One sample lesson", "Feedback from 5 learners"], "₹5,000–₹40,000 estimate", "Sell kits, workshops or group sessions", "Low", "Create advanced kits and partner with local groups"),
                (f"{topic} support for small teams", f"Small teams lack time or know-how for routine {topic.lower()} work.", "Provide a fixed-scope monthly support service and track the result.", ["A clear service checklist", "Basic tools you already know", "Two trial clients"], "₹15,000–₹80,000 estimate", "Monthly retainer or one-time setup fee", "Medium", "Train helpers and standardize repeat work")],
        "hi": [(f"{topic} की शुरुआती सेवा", f"{customer} को{loc} {topic} का काम आसान करने का तरीका चाहिए।", f"{topic} की एक खास सेवा से शुरू करें; पहले काम हाथ से करें, बाद में सॉफ्टवेयर बनाएं।", ["एक सीमित सेवा पैकेज", "साधारण बुकिंग या ऑर्डर फॉर्म", "5 ग्राहकों के साथ छोटा परीक्षण"], "अनुमानित ₹10,000–₹60,000", "हर सेवा या मासिक पैकेज का शुल्क", "कम से मध्यम", "दोहराए जाने वाले पैकेज, रेफ़रल और आसपास के इलाकों तक बढ़ाएं"),
              (f"{topic} सीखने की किट", f"{topic} सीखने वालों को समझ नहीं आता कि अभ्यास कहाँ से शुरू करें।", "काम के छोटे अभ्यासों वाली शुरुआती किट या कार्यशाला बेचें।", ["छोटा पाठ्यक्रम या किट", "एक नमूना पाठ", "5 सीखने वालों से प्रतिक्रिया"], "अनुमानित ₹5,000–₹40,000", "किट, कार्यशाला या समूह सत्र बेचें", "कम", "उन्नत किट बनाएं और स्थानीय समूहों से जुड़ें"),
              (f"छोटी टीमों के लिए {topic} सहायता", f"छोटी टीमों के पास रोज़ के {topic} काम के लिए समय या जानकारी कम है।", "तय काम वाली मासिक सहायता दें और उसका नतीजा मापें।", ["काम की साफ़ सूची", "पहले से आने वाले साधारण औज़ार", "दो परीक्षण ग्राहक"], "अनुमानित ₹15,000–₹80,000", "मासिक शुल्क या एक बार सेटअप शुल्क", "मध्यम", "सहायक रखें और दोहराए जाने वाले काम की प्रक्रिया बनाएं")],
        "hinglish": [(f"{topic} starter service", f"{customer} ko{loc} {topic} tasks handle karne ka simple tareeka chahiye.", f"{topic} ki focused service se start karein; pehle manually deliver karein, baad mein software banayein.", ["Narrow service package", "Simple booking/order form", "5 customers ke saath pilot"], "₹10,000–₹60,000 estimate", "Per service ya monthly package charge", "Low to medium", "Repeat plans, referrals aur nearby areas add karein"),
                     (f"{topic} learning kit", f"{topic} beginners ko samajhna mushkil hota hai ki practice kahan se shuru karein.", "Practical tasks ke saath starter kit ya short workshop sell karein.", ["Small curriculum ya kit", "Ek sample lesson", "5 learners ka feedback"], "₹5,000–₹40,000 estimate", "Kits, workshops ya group sessions sell karein", "Low", "Advanced kits banayein aur local groups ke saath partner karein"),
                     (f"Small teams ke liye {topic} support", f"Small teams ke paas routine {topic} work ke liye time ya know-how kam hai.", "Fixed-scope monthly support dein aur result track karein.", ["Clear service checklist", "Known basic tools", "Do trial clients"], "₹15,000–₹80,000 estimate", "Monthly retainer ya one-time setup fee", "Medium", "Helpers train karein aur repeat process standardize karein")]
    }
    ideas=[]
    for title, problem, solution, resources, cost, revenue, difficulty, growth in templates[lang]:
        ideas.append({"title":title,"problem":problem,"solution":solution,"target_audience":customer,"usp":solution,"resources":resources,"startup_cost":cost,"revenue_model":revenue,"difficulty":difficulty,"growth_opportunities":growth})
    return jsonify({"ideas":ideas,"mode":"Starter ideas (AI key not configured)","language":lang,"note":"These are starting concepts and broad cost estimates. Validate with local customers and suppliers."})

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)), debug=False)
