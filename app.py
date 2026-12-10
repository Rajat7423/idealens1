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

BLUEPRINT_IMAGES = {
    "robotics": [
        {"src":"https://images.unsplash.com/photo-1647427060118-4911c9821b82?auto=format&fit=crop&w=1200&q=80", "alt":"Real industrial robotic arms on a factory assembly line", "credit":"Simon Kadula · Unsplash", "link":"https://unsplash.com/photos/a-factory-filled-with-lots-of-orange-machines-8gr6bObQLOI"},
        {"src":"https://images.unsplash.com/photo-1740209475472-aa7d280f7452?auto=format&fit=crop&w=1200&q=80", "alt":"Real CNC milling machine cutting a metal part", "credit":"Zheng ji · Unsplash", "link":"https://unsplash.com/photos/a-machine-that-is-cutting-a-piece-of-metal-sxtClAGwRck"}
    ],
    "machine": [
        {"src":"https://images.unsplash.com/photo-1740209475472-aa7d280f7452?auto=format&fit=crop&w=1200&q=80", "alt":"Real CNC milling machine cutting a metal part", "credit":"Zheng ji · Unsplash", "link":"https://unsplash.com/photos/a-machine-that-is-cutting-a-piece-of-metal-sxtClAGwRck"},
        {"src":"https://images.unsplash.com/photo-1647427060118-4911c9821b82?auto=format&fit=crop&w=1200&q=80", "alt":"Real robotic assembly line in a factory", "credit":"Simon Kadula · Unsplash", "link":"https://unsplash.com/photos/a-factory-filled-with-lots-of-orange-machines-8gr6bObQLOI"}
    ],
    "cafe": [
        {"src":"https://images.unsplash.com/photo-1751956066306-c5684cbcf385?auto=format&fit=crop&w=1200&q=80", "alt":"Real Indian cafe interior with warm lighting and a service counter", "credit":"Rushikesh Sonkusale · Unsplash", "link":"https://unsplash.com/photos/a-coffee-shop-interior-with-warm-lighting-1_XtB5FB-gk"},
        {"src":"https://images.unsplash.com/photo-1554118811-1e0d58224f24?auto=format&fit=crop&w=1200&q=80", "alt":"Cafe interior with seating and tables", "credit":"Unsplash photo", "link":"https://unsplash.com/s/photos/cafe-interior"}
    ],
    "pharmacy": [
        {"src":"https://images.unsplash.com/photo-1696861286643-341a8d7a79e9?auto=format&fit=crop&w=1200&q=80", "alt":"Real pharmacy shelves stocked with medicine bottles", "credit":"David Trinks · Unsplash", "link":"https://unsplash.com/photos/a-pharmacy-shelf-filled-with-lots-of-medicine-bottles-mLaIFEtUZFs"},
        {"src":"https://images.unsplash.com/photo-1789108978116-2763682414a4?auto=format&fit=crop&w=1200&q=80", "alt":"Real pharmacy interior with stocked product shelves", "credit":"Cheung Yin · Unsplash", "link":"https://unsplash.com/photos/pharmacy-interior-with-stocked-product-shelves-lile4HrTcvQ"}
    ],
    "hotel": [
        {"src":"https://images.unsplash.com/photo-1790419683322-b08a7050c424?auto=format&fit=crop&w=1200&q=80", "alt":"Real hotel bedroom with bed, desk and natural materials", "credit":"Marie Dehayes · Unsplash", "link":"https://unsplash.com/photos/hotel-bedroom-with-stone-wall-JQPdhYRLR24"},
        {"src":"https://images.unsplash.com/photo-1793600582450-c372dc86e2e4?auto=format&fit=crop&w=1200&q=80", "alt":"Real hotel lobby with guest seating and reception area", "credit":"sreesanth p · Unsplash", "link":"https://unsplash.com/photos/hotel-lobby-with-polished-marble-floors-gkgdSwxKKUA"}
    ],
    "general": [{"src":"https://images.unsplash.com/photo-1581091226825-a6a2a5aee158?auto=format&fit=crop&w=1200&q=80", "alt":"A person working on a physical product prototype", "credit":"ThisisEngineering · Unsplash", "link":"https://unsplash.com/s/photos/product-prototype"}]
}

def blueprint_type(idea):
    text = idea.lower()
    if any(x in text for x in ("pharmacy", "chemist", "medical store", "medicine shop", "drugstore", "dawai ki dukan", "dawai ki dukaan", "medical shop", "दवा की दुकान", "मेडिकल स्टोर", "फार्मेसी")):
        return "pharmacy"
    if any(x in text for x in ("hotel", "motel", "lodge", "guesthouse", "guest house", "homestay", "home stay", "resort", "boarding house", " hotel khol", "होटल", "लॉज", "गेस्ट हाउस", "होमस्टे", "रिसॉर्ट")):
        return "hotel"
    if any(x in text for x in ("robot", "robotic", "robotics")):
        return "robotics"
    if any(x in text for x in ("cafe", "café", "coffee shop", "restaurant", "food truck")):
        return "cafe"
    if any(x in text for x in ("machine", "machinery", "manufactur", "factory", "cnc", "equipment")):
        return "machine"
    return "general"

def romanize_hinglish(value):
    """Write Hindi fallback copy in Roman script while leaving English words readable."""
    consonants = {"क":"k","ख":"kh","ग":"g","घ":"gh","ङ":"ng","च":"ch","छ":"chh","ज":"j","झ":"jh","ञ":"ny","ट":"t","ठ":"th","ड":"d","ढ":"dh","ण":"n","त":"t","थ":"th","द":"d","ध":"dh","न":"n","प":"p","फ":"ph","ब":"b","भ":"bh","म":"m","य":"y","र":"r","ल":"l","व":"v","श":"sh","ष":"sh","स":"s","ह":"h","क़":"q","ख़":"kh","ग़":"gh","ज़":"z","ड़":"r","ढ़":"rh","फ़":"f"}
    vowels = {"अ":"a","आ":"aa","इ":"i","ई":"ee","उ":"u","ऊ":"oo","ऋ":"ri","ए":"e","ऐ":"ai","ओ":"o","औ":"au","ऑ":"o"}
    matras = {"ा":"aa","ि":"i","ी":"ee","ु":"u","ू":"oo","ृ":"ri","े":"e","ै":"ai","ो":"o","ौ":"au","ॉ":"o"}
    nukta_sounds = {"क":"q","ख":"kh","ग":"gh","ज":"z","ड":"d","ढ":"dh","फ":"f"}
    def convert_token(token):
        out=[]; i=0; inherent=False
        while i < len(token):
            ch=token[i]
            if ch in consonants:
                sound=consonants[ch]; next_index=i+1
                if next_index < len(token) and token[next_index] == "़":
                    sound=nukta_sounds.get(ch,sound); next_index+=1
                out.append(sound); inherent=True
                if next_index < len(token) and token[next_index] in matras:
                    out.append(matras[token[next_index]]); inherent=False; i=next_index
                elif next_index < len(token) and token[next_index] == "्":
                    inherent=False; i=next_index
                else:
                    out.append("a")
            elif ch in vowels:
                out.append(vowels[ch]); inherent=False
            elif ch in ("ं","ँ"):
                out.append("n"); inherent=False
            elif ch == "ः":
                out.append("h"); inherent=False
            elif ch in ("़","्","‍","‌"):
                pass
            elif ch == "।":
                out.append("."); inherent=False
            else:
                out.append(ch); inherent=False
            i+=1
        rendered="".join(out)
        if inherent and rendered.endswith("a"):
            rendered=rendered[:-1]
        return rendered
    # Translate Hindi-script chunks independently so punctuation and embedded English remain intact.
    return re.sub(r"[\u0900-\u097f]+", lambda m: convert_token(m.group(0)), str(value))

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

@app.route("/blueprint", methods=["POST"])
def startup_blueprint():
    data = request.get_json(silent=True) or {}
    language(data)
    lang = session["language"]
    goal = clean_text(data.get("goal", ""), 1200)
    if len(goal.split()) < 3:
        errors = {"en":"Tell us what you want to build or open in a few words (for example: a small robotics workshop or a neighborhood cafe).", "hi":"कुछ शब्दों में बताएं कि आप क्या बनाना या खोलना चाहते हैं। जैसे: छोटा रोबोटिक्स वर्कशॉप या पड़ोस का कैफ़े।", "hinglish":"Kuch words mein batayein aap kya banana ya kholna chahte hain. Example: small robotics workshop ya neighbourhood cafe."}
        return jsonify({"error":errors[lang]}), 400
    context = {"goal":goal,"location":clean_text(data.get("location", ""), 120),"budget":clean_text(data.get("budget", ""), 80),"experience":clean_text(data.get("experience", ""), 80),"language":lang}
    kind = blueprint_type(goal)
    image_note = {"en":"Reference photos show real examples of the kind of place or equipment. They are inspiration, not a promise of the exact setup you need.", "hi":"ये असली जगहों या मशीनों की उदाहरण तस्वीरें हैं। ये सिर्फ़ समझने के लिए हैं; आपका सेटअप अलग हो सकता है।", "hinglish":"Yeh real jagah ya machines ki reference photos hain. Yeh samajhne ke liye hain; aapka exact setup alag ho sakta hai."}
    if kind == "hotel":
        hotel_copy = {
            "en": {
                "summary":"A hotel means paid guest accommodation, not a café. This plan is for a small independent lodge / budget hotel; room count, property and services change the numbers.",
                "intro":"Hotel income mainly comes from selling occupied room-nights. One room sold for one night = one room-night. Food, events and transport can add income, but also add staff, equipment and permissions. A star rating is a separate Ministry of Tourism classification; it is not a substitute for local operating approvals.",
                "customer":"Pick one group first: work travellers, tourists, families, hospital visitors, wedding guests or highway travellers. Which group fits depends on your exact city and street; no local demand has been assumed.",
                "first":"Do not start by buying land or building a large hotel. First choose the format (lodge, budget hotel, guesthouse, homestay or resort), room count, own-versus-lease property, and whether meals are included. Test demand and permissions for that exact format.",
                "resources":[
                    {"name":"Property and due-diligence checks","purpose":"Confirm title/lease rights, permitted lodging use, building occupancy approval, room condition, water, power, sewage, access and renovation costs with qualified local professionals.","when_to_buy":"Before paying a deposit or signing a long lease","cost_estimate":"City, property and room count drive this cost. Get a written property inspection and legal/title review; do not rely on the broker’s verbal assurance."},
                    {"name":"Local operating approvals","purpose":"Ask the local municipal/body, state tourism office and other relevant authorities which registrations/NOCs apply to this building and hotel format (for example trade, fire, building use, police/guest records, signage or liquor if offered). These vary by state and property.","when_to_buy":"Before finalizing the property and before opening","cost_estimate":"There is no one India-wide hotel licence checklist for every property. Request a written checklist for your exact address, room count and services."},
                    {"name":"Room fit-out and safety","purpose":"Beds, mattresses, clean linen, locks, lighting, bathroom fixtures, safe electrical work, emergency signs, fire-safety equipment and accessible guest information.","when_to_buy":"After property and safety requirements are confirmed","cost_estimate":"Make a room-by-room quantity list and collect 3 local quotes. A sample room lets you cost the rest before bulk buying."},
                    {"name":"Housekeeping and laundry","purpose":"Cleaning supplies, linen rotation, laundry partner/equipment, room inspection checklist and a plan for maintenance between stays.","when_to_buy":"Before a trial stay","cost_estimate":"Quote per room turnover and per occupied night. Include replacement linen, cleaning labour and laundry transport."},
                    {"name":"Bookings, billing and guest records","purpose":"A simple booking calendar/PMS, payment and invoice process, pricing calendar, guest contact process and secure handling of identity/guest records as required locally.","when_to_buy":"Before accepting paid bookings","cost_estimate":"Compare monthly software fees and payment charges. Start with a simple system; avoid paying for features you do not use."},
                    {"name":"Food service (only if included)","purpose":"Menu, kitchen/food-safety setup and the right FSSAI food-business licence/registration for the activity. FoSCoS eligibility depends on the business category and current criteria.","when_to_buy":"Before preparing or selling food","cost_estimate":"Kitchen, staff and licence needs depend on menu and scale. Check your activity on FoSCoS and get separate kitchen/equipment quotes."}
                ],
                "roadmap":[
                    {"stage":"1. Define the hotel you actually mean","goal":"Turn “open a hotel” into a property and service model you can estimate.","actions":["Choose lodge/budget hotel/guesthouse/homestay/resort and one first guest group.","Write your city, planned room count, own or lease, food yes/no, and likely price per night.","Decide whether you want an optional Ministry of Tourism star classification; it is a separate quality classification, not the local permission to operate."],"done_when":"You can describe the exact format in one sentence, such as “12-room budget lodge for hospital visitors, leased building, breakfast only”."},
                    {"stage":"2. Prove demand before committing to property","goal":"Check that guests need rooms there and what they will pay.","actions":["Visit the area on weekdays and weekends; note hospitals, offices, tourist spots, transport and events that bring guests.","Compare 8–10 nearby lodging listings: public room prices, amenities, reviews and dates available. Record the date; online asking prices do not prove actual occupancy.","Talk with 10 potential guests or local employers/travel desks; ask where they stay today and what is missing.","Make a conservative monthly room-night estimate: rooms × open nights × your assumed occupancy. Mark occupancy as your assumption until you have evidence."],"done_when":"You have a named guest group, competitor notes with dates, and a conservative demand assumption you can explain."},
                    {"stage":"3. Check the exact building and approvals","goal":"Avoid a costly lease or renovation on a building you cannot use as planned.","actions":["Have a local property lawyer verify ownership/lease authority and permitted use.","Ask municipal/building and fire authorities for requirements for that address, layout and number of floors/rooms.","Ask state tourism/local offices about registrations that apply to your format; check police guest-record requirements locally.","If offering meals, use FoSCoS to check the applicable FSSAI activity/category. If selling alcohol, ask the state excise authority separately.","Put approval, repair scope, exit terms and landlord responsibilities in writing before committing."],"done_when":"A local professional/authority has reviewed the building and you have a written, address-specific approval checklist and costed repair list."},
                    {"stage":"4. Build one sample room and set up operations","goal":"Test the guest experience and cost before repeating the design across every room.","actions":["Fit out one sample room first; ask a few target guests to review cleanliness, sleep, bathroom, noise, safety and Wi-Fi.","Price each room’s furniture, linen, bathroom repair, electrical work and safety item; use written vendor quotes.","Create check-in/out, cleaning, laundry, maintenance, booking, cancellation, billing and guest complaint routines.","If meals are included, separately cost the kitchen, food wastage, food staff and compliance; do not mix cafe assumptions with room economics."],"done_when":"A sample room passes your safety/cleaning checklist, target guests understand the offer, and the room-by-room capex is quoted."},
                    {"stage":"5. Soft-open, measure and then grow","goal":"Open in a controlled way and use real booking data before expanding.","actions":["Run a small soft opening with limited rooms; collect guest feedback and fix issues daily.","Track occupied room-nights, average room price, booking source/commission, cleaning cost, cancellations and complaints.","Review cash every week: bookings received are not the same as profit after wages, rent, utilities, repairs and taxes.","Add rooms, restaurant, events or another property only when the first operation has stable demand and cash flow."],"done_when":"You can explain monthly break-even occupancy from your own costs and actual room contribution, and service quality is repeatable."}
                ],
                "money":[
                    {"item":"One-time setup (CAPEX means money spent to set the property up)","explanation":"Add property deposit/advance or purchase cost + legal/inspection costs + renovation + furniture/linen + safety work + booking/billing setup + opening supplies + pre-opening wages. Get quotes for the exact room count; new-build versus leased property changes everything."},
                    {"item":"Monthly running cost","explanation":"Add rent/loan + salaries + laundry/housekeeping + power/water/internet + repairs + booking platform commission + marketing + insurance/accounting and applicable taxes. Keep working cash for low-demand months and repairs."},
                    {"item":"Simple room break-even","explanation":"Break-even occupied room-nights = monthly fixed costs ÷ money left per occupied room-night after variable costs. Break-even occupancy = break-even room-nights ÷ (rooms × open nights). Use your own rent, payroll, room price, cleaning/laundry and booking fees. There is no honest rupee total without city, property and room count."},
                    {"item":"Keep room and food maths separate","explanation":"A room-night earns room price minus cleaning, laundry, amenities and booking charges. A meal earns menu price minus ingredients, food waste and kitchen labour. Combine them only after costing each separately."}
                ],
                "risks":[
                    {"risk":"Lease/building use or fire approval fails","reduce_it":"Verify title, permitted use, layout and address-specific fire/building requirements before deposit or renovation."},
                    {"risk":"Too few guests outside peak season","reduce_it":"Estimate weekdays and off-season separately; keep cash for slow months and validate with local employers/travel partners."},
                    {"risk":"Renovation and room costs exceed the estimate","reduce_it":"Build and cost one sample room, get written quotes and add a contingency line before scaling the fit-out."},
                    {"risk":"High online booking commissions or cancellations","reduce_it":"Read platform terms, compare direct booking costs, and track net money received per occupied night."},
                    {"risk":"Bad reviews from cleanliness, noise or service gaps","reduce_it":"Use a room inspection checklist after every checkout and fix the root cause the same day."},
                    {"risk":"Food, alcohol or guest-record requirements are missed","reduce_it":"Only offer extra services after checking the current FSSAI/state/local rules that apply to your property."}
                ],
                "growth":["First improve room occupancy and repeat bookings for one guest group.","Add breakfast, transport or event services only if guests ask and each service makes money after its own costs.","Expand rooms or open another site only after several months of stable occupancy, service scores and positive cash flow."],
                "first3":["Tell us the city, hotel type, number of rooms, own/rent property, and whether you plan to serve food.","Shortlist three properties and get local written building/fire/licence checklists before paying a deposit.","Compare nearby room prices and collect exact renovation, staffing, laundry and booking-software quotes."],
                "note":"This is an India planning guide, not a permit checklist for every city. Local building, fire, police, tourism and food rules depend on address, room count and services. Confirm the current requirements with local authorities and a qualified accountant before spending." 
            },
            "hi": {
                "summary":"होटल यानी मेहमानों को ठहराने का कारोबार, कैफ़े नहीं। यह छोटा लॉज/बजट होटल शुरू करने का प्लान है; कमरे, जगह और सुविधाओं से खर्च बदलेगा।",
                "intro":"होटल की मुख्य कमाई रात के लिए बिके कमरों से आती है। एक कमरा एक रात बिके = एक room-night। खाना, कार्यक्रम या गाड़ी से अतिरिक्त कमाई हो सकती है, पर उनके लिए अलग खर्च और अनुमति भी चाहिए। पर्यटन मंत्रालय की स्टार रेटिंग अलग वर्गीकरण है; यह स्थानीय कामकाजी अनुमतियों की जगह नहीं लेती।",
                "customer":"पहले एक ग्राहक समूह चुनें: काम से आने वाले लोग, पर्यटक, परिवार, अस्पताल के मरीज़ों के परिजन, शादी के मेहमान या हाईवे यात्री। किस समूह की मांग है, यह आपके शहर और गली में जाँचें; यहाँ स्थानीय मांग मानकर नहीं चली गई है।",
                "first":"पहले जमीन खरीदकर बड़ा होटल न बनाएं। पहले प्रकार (लॉज, बजट होटल, गेस्टहाउस, होमस्टे या रिसॉर्ट), कमरों की संख्या, अपनी या किराये की जगह, और खाना देना है या नहीं—ये तय करें। उसी योजना की मांग और अनुमति जाँचें।",
                "resources":[
                    {"name":"जगह और कागज़ों की जाँच","purpose":"मालिकाना/लीज़ अधिकार, होटल उपयोग की अनुमति, बिल्डिंग occupancy मंजूरी, कमरों की दशा, पानी, बिजली, सीवर, रास्ता और मरम्मत लागत स्थानीय विशेषज्ञ से जाँचें।","when_to_buy":"जमा रकम या लंबी लीज़ से पहले","cost_estimate":"शहर, प्रॉपर्टी और कमरों की संख्या से खर्च बदलेगा। लिखित निरीक्षण और मालिकाना जाँच कराएँ; ब्रोकर की बात पर ही भरोसा न करें।"},
                    {"name":"स्थानीय कामकाजी अनुमतियाँ","purpose":"नगर निकाय, राज्य पर्यटन विभाग और जरूरी अन्य कार्यालय से पूछें कि उस बिल्डिंग और होटल प्रकार के लिए कौन से रजिस्ट्रेशन/NOC चाहिए—जैसे व्यापार, आग सुरक्षा, बिल्डिंग उपयोग, पुलिस/मेहमान रिकॉर्ड या शराब की अनुमति। नियम राज्य और प्रॉपर्टी से बदलते हैं।","when_to_buy":"प्रॉपर्टी तय करने से पहले और खुलने से पहले","cost_estimate":"हर होटल के लिए एक जैसी पूरे भारत की लाइसेंस सूची नहीं है। अपने पते, कमरों और सेवाओं की लिखित सूची लें।"},
                    {"name":"कमरे और सुरक्षा का सामान","purpose":"बिस्तर, गद्दे, साफ़ चादरें, ताले, रोशनी, बाथरूम सामान, सुरक्षित बिजली का काम, आपातकालीन संकेत और आग सुरक्षा उपकरण।","when_to_buy":"प्रॉपर्टी और सुरक्षा नियम पक्के होने के बाद","cost_estimate":"हर कमरे की सामान सूची बनाकर 3 स्थानीय भाव लें। पहले एक sample room बनाकर बाकी कमरों का खर्च तय करें।"},
                    {"name":"हाउसकीपिंग और कपड़े धुलवाना","purpose":"सफाई का सामान, चादरों की अदला-बदली, लॉन्ड्री व्यवस्था, कमरे की जाँच और हर मेहमान के बाद मरम्मत की प्रक्रिया।","when_to_buy":"मेहमानों के परीक्षण से पहले","cost_estimate":"हर checkout की सफाई और हर ठहरी रात की लॉन्ड्री का भाव लें; कर्मचारी, चादर बदलना और लाने-ले जाने का खर्च जोड़ें।"},
                    {"name":"बुकिंग, बिल और मेहमान रिकॉर्ड","purpose":"बुकिंग कैलेंडर/PMS, भुगतान और बिल, दाम तय करने का कैलेंडर, मेहमान से संपर्क और नियम के अनुसार पहचान/मेहमान रिकॉर्ड सुरक्षित रखने की व्यवस्था।","when_to_buy":"पैसे लेकर बुकिंग लेने से पहले","cost_estimate":"मासिक सॉफ्टवेयर और भुगतान शुल्क की तुलना करें। सरल सिस्टम से शुरू करें।"},
                    {"name":"खाना (अगर देना है)","purpose":"मेन्यू, रसोई/खाद्य सुरक्षा व्यवस्था और काम के अनुसार सही FSSAI लाइसेंस/रजिस्ट्रेशन। FoSCoS पर श्रेणी और मौजूदा शर्तें जाँचें।","when_to_buy":"खाना बनाने या बेचने से पहले","cost_estimate":"रसोई, कर्मचारी और लाइसेंस की जरूरत मेन्यू और आकार से बदलेगी। रसोई का अलग भाव लें।"}
                ],
                "roadmap":[
                    {"stage":"1. पहले तय करें कैसा होटल खोलना है","goal":"“होटल खोलना है” को ऐसी योजना में बदलें जिसका खर्च निकाला जा सके।","actions":["लॉज/बजट होटल/गेस्टहाउस/होमस्टे/रिसॉर्ट में से प्रकार और पहला ग्राहक समूह चुनें।","शहर, कमरे, जगह अपनी या किराये की, खाना हाँ/नहीं और प्रति रात संभावित दाम लिखें।","पर्यटन मंत्रालय की स्टार रेटिंग चाहिए या नहीं तय करें; यह अलग गुणवत्ता वर्गीकरण है, स्थानीय अनुमति नहीं।"],"done_when":"एक वाक्य में योजना बता पाएं, जैसे: “अस्पताल आने वाले परिवारों के लिए 12 कमरों का बजट लॉज, किराये की बिल्डिंग, सिर्फ़ नाश्ता।”"},
                    {"stage":"2. जगह लेने से पहले मेहमानों की जरूरत जाँचें","goal":"लंबा किराया तय करने से पहले पता करें कि वहाँ कौन ठहरेगा और कितना देगा।","actions":["सप्ताह के दिनों और छुट्टी में इलाके जाएँ; अस्पताल, दफ्तर, पर्यटन जगह, बस/रेल और कार्यक्रम देखें।","पास के 8–10 होटल की ऑनलाइन कीमत, सुविधा, तारीख और ग्राहक समीक्षा लिखें। ऑनलाइन भाव से असली occupancy साबित नहीं होती।","10 संभावित मेहमान या स्थानीय कंपनियों/ट्रैवल डेस्क से पूछें कि वे अभी कहाँ ठहरते हैं और क्या कमी है।","रूढ़िवादी अनुमान बनाएँ: कमरे × खुले दिन × आपकी मानी हुई occupancy। प्रमाण मिलने तक occupancy को अनुमान कहें।"],"done_when":"एक तय मेहमान समूह, तारीख सहित होटल तुलना और समझ आने वाला मांग अनुमान हो।"},
                    {"stage":"3. बिल्डिंग और अनुमति पक्की करें","goal":"ऐसी जगह पर महंगी लीज़ या मरम्मत से बचें जहाँ होटल चलाने की अनुमति न मिले।","actions":["स्थानीय प्रॉपर्टी वकील से मालिकाना/लीज़ अधिकार और होटल उपयोग जाँचें।","नगर/building और fire विभाग से उस पते, नक्शे, मंजिल और कमरों की शर्तें पूछें।","राज्य पर्यटन और स्थानीय कार्यालय से अपने होटल प्रकार के रजिस्ट्रेशन पूछें; पुलिस guest-record नियम भी जाँचें।","खाना देना हो तो FoSCoS पर लागू FSSAI श्रेणी देखें। शराब देना हो तो राज्य आबकारी विभाग से अलग पूछें।","जगह तय करने से पहले अनुमति, मरम्मत, लीज़ खत्म करने और मालिक की जिम्मेदारी लिखित करें।"],"done_when":"पते के हिसाब से लिखित अनुमति सूची और मरम्मत का खर्च हो, जिसकी स्थानीय विशेषज्ञ/अधिकारी ने जाँच की हो।"},
                    {"stage":"4. एक कमरा बनाकर काम की जाँच करें","goal":"हर कमरे पर खर्च करने से पहले मेहमान का अनुभव और लागत जाँचें।","actions":["पहले एक sample room तैयार करें; कुछ संभावित मेहमानों से सफाई, नींद, बाथरूम, शोर, सुरक्षा और Wi-Fi पर राय लें।","हर कमरे का फर्नीचर, चादर, बाथरूम, बिजली और सुरक्षा सामान लिखित भाव से जोड़ें।","Check-in/out, सफाई, लॉन्ड्री, मरम्मत, बुकिंग, रद्द करने, बिल और शिकायत संभालने की प्रक्रिया लिखें।","खाना देना हो तो रसोई, खाना खराब होना, रसोई कर्मचारी और नियम अलग जोड़ें; कैफ़े का खर्च कमरे के हिसाब में न मिलाएँ।"],"done_when":"नमूना कमरा सफाई/सुरक्षा जाँच पास करे, ग्राहक को ऑफर समझ आए और हर कमरे का खर्च भाव सहित पता हो।"},
                    {"stage":"5. सीमित शुरुआत करें, फिर बढ़ाएँ","goal":"कम कमरों से शुरू करके असली बुकिंग के आँकड़े देखें।","actions":["कम कमरों के साथ soft opening करें; रोज़ मेहमानों की राय लें और दिक्कत ठीक करें।","ठहरी रातें, औसत कमरे का दाम, बुकिंग का माध्यम/कमीशन, सफाई लागत, रद्द बुकिंग और शिकायत लिखें।","हर हफ्ते नकद देखें: बुकिंग की रकम, वेतन, किराया, बिजली, मरम्मत और टैक्स के बाद बचा लाभ नहीं होती।","कमरे, रेस्टोरेंट, कार्यक्रम या दूसरी जगह तभी जोड़ें जब मांग और नकदी ठीक चल रही हो।"],"done_when":"अपने खर्च और हर ठहरी रात से बचे पैसे से जरूरी occupancy निकाल पाएं और सेवा का स्तर लगातार अच्छा हो।"}
                ],
                "money":[
                    {"item":"एक बार का सेटअप (CAPEX यानी जगह तैयार करने का खर्च)","explanation":"जोड़ें: प्रॉपर्टी जमा/खरीद + वकील/जाँच + मरम्मत + फर्नीचर/चादरें + सुरक्षा + बुकिंग/बिल सिस्टम + शुरुआती सामान + खुलने से पहले का वेतन। कमरों की संख्या के हिसाब से भाव लें; नई बिल्डिंग और किराये की जगह के खर्च बहुत अलग हैं।"},
                    {"item":"हर महीने का खर्च","explanation":"किराया/कर्ज + वेतन + लॉन्ड्री/सफाई + बिजली/पानी/इंटरनेट + मरम्मत + बुकिंग प्लेटफॉर्म कमीशन + प्रचार + बीमा/लेखा और लागू टैक्स जोड़ें। कम मांग वाले महीनों के लिए पैसा रखें।"},
                    {"item":"कमरे का खर्च पूरा होने की गणना","explanation":"खर्च पूरा करने वाली ठहरी रातें = महीने का तय खर्च ÷ हर ठहरी रात से बदलते खर्च के बाद बची रकम। जरूरी occupancy = जरूरी ठहरी रातें ÷ (कमरे × खुले दिन)। अपने किराये, वेतन, कमरे के दाम, सफाई/लॉन्ड्री और बुकिंग शुल्क से हिसाब करें। शहर/बिल्डिंग/कमरों के बिना सही कुल रकम नहीं बताई जा सकती।"},
                    {"item":"कमरे और खाने का हिसाब अलग रखें","explanation":"कमरे की कमाई में से सफाई, लॉन्ड्री, सामान और बुकिंग शुल्क घटाएँ। खाने के दाम में से सामग्री, बर्बादी और रसोई वेतन घटाएँ। दोनों का खर्च अलग समझने के बाद ही जोड़ें।"}
                ],
                "risks":[{"risk":"लीज़/बिल्डिंग उपयोग या आग सुरक्षा की मंजूरी न मिले","reduce_it":"जमा रकम या मरम्मत से पहले मालिकाना, सही उपयोग और पते की अग्नि/बिल्डिंग शर्तें जाँचें।"},{"risk":"सीज़न के बाहर मेहमान बहुत कम आएँ","reduce_it":"काम के दिन और धीमे सीज़न का अलग अनुमान रखें; स्थानीय कंपनी/ट्रैवल साझेदार से मांग जाँचें।"},{"risk":"मरम्मत और कमरे का खर्च बढ़ जाए","reduce_it":"एक नमूना कमरा बनाएं, लिखित भाव लें और बाकी कमरों से पहले अनपेक्षित खर्च की रकम जोड़ें।"},{"risk":"ऑनलाइन बुकिंग कमीशन/रद्द होने से कमाई घटे","reduce_it":"प्लेटफॉर्म की शर्तें पढ़ें और हर ठहरी रात में असल में बची रकम लिखें।"},{"risk":"गंदगी, शोर या सेवा से खराब समीक्षा मिले","reduce_it":"हर checkout के बाद कमरे की जाँच सूची भरें और समस्या उसी दिन ठीक करें।"},{"risk":"खाना, शराब या मेहमान रिकॉर्ड के नियम छूट जाएँ","reduce_it":"अतिरिक्त सेवा तभी दें जब अपने पते के FSSAI/राज्य/स्थानीय नियम जाँच लें।"}],
                "growth":["पहले एक मेहमान समूह के लिए कमरे की occupancy और दोबारा बुकिंग बढ़ाएँ।","नाश्ता, गाड़ी या कार्यक्रम तभी जोड़ें जब मेहमानों को जरूरत हो और उसकी अलग लागत के बाद कमाई बचे।","कई महीने की स्थिर occupancy, अच्छी सेवा और सकारात्मक नकदी के बाद ही कमरे/दूसरी जगह बढ़ाएँ।"],
                "first3":["शहर, होटल का प्रकार, कमरे, जगह अपनी/किराये की और खाना देने की जानकारी दें।","तीन जगह चुनें और जमा रकम से पहले बिल्डिंग/आग/लाइसेंस की लिखित स्थानीय सूची लें।","पास के कमरे के दाम और मरम्मत, स्टाफ, लॉन्ड्री व बुकिंग सॉफ्टवेयर के सही भाव लें।"],
                "note":"यह भारत के लिए शुरुआती योजना है, हर शहर की अनुमति सूची नहीं। बिल्डिंग, आग, पुलिस, पर्यटन और खाना संबंधी नियम पते, कमरों और सेवाओं पर निर्भर हैं। खर्च से पहले स्थानीय विभाग और योग्य अकाउंटेंट से पुष्टि करें।"
            },
            "hinglish": {
                "summary":"Hotel matlab guests ke rukne ka business, cafe nahi. Yeh small lodge/budget hotel ka starter plan hai; room count, property aur services se cost badlegi.",
                "intro":"Hotel ki main income rooms ko raat ke liye book karne se aati hai. Ek room ek raat ke liye bike = ek room-night. Food, events ya transport extra income de sakte hain, par unke extra costs aur permissions bhi honge. Ministry of Tourism ki star rating alag quality classification hai; local operating approval ka replacement nahi.",
                "customer":"Pehle ek guest group choose karein: work travellers, tourists, families, hospital visitors, wedding guests ya highway travellers. Kaunsa group aapke area ke liye sahi hai, yeh local check karein; yeh plan demand assume nahi karta.",
                "first":"Pehle land kharidkar bada hotel mat banayein. Pehle format (lodge, budget hotel, guesthouse, homestay ya resort), rooms, own/rent property, aur food dena hai ya nahi decide karein. Isi exact plan ki demand aur permissions check karein.",
                "resources":[{"name":"Property aur due-diligence checks","purpose":"Ownership/lease rights, lodging ke liye building use approval, occupancy approval, room condition, water, power, sewage, access aur repair costs local experts se verify karein.","when_to_buy":"Deposit ya long lease sign karne se pehle","cost_estimate":"City, property aur rooms se cost badlegi. Written inspection aur title/legal review lein; broker ki verbal baat par rely mat karein."},{"name":"Local operating approvals","purpose":"Municipality, state tourism office aur relevant departments se poochhein ki exact building/hotel format ke liye kaunse registrations/NOCs lagenge—trade, fire, building use, police/guest records, signage ya liquor if offered. Yeh state/property ke hisaab se badalta hai.","when_to_buy":"Property final karne se pehle aur opening se pehle","cost_estimate":"Har hotel ke liye ek India-wide same licence checklist nahi. Exact address, rooms aur services ki written list maangein."},{"name":"Room setup aur safety","purpose":"Beds, mattresses, clean linen, locks, lights, bathroom fittings, safe electrical work, emergency signs aur fire-safety equipment.","when_to_buy":"Property/safety rules confirm hone ke baad","cost_estimate":"Room-wise list bana ke 3 local quotes lein. Pehle ek sample room set karke baaki rooms ka cost nikalein."},{"name":"Housekeeping aur laundry","purpose":"Cleaning supplies, linen rotation, laundry partner/equipment, room inspection checklist aur guest stays ke beech maintenance.","when_to_buy":"Trial stay se pehle","cost_estimate":"Per checkout cleaning aur per occupied night laundry quote lein; staff, linen replacement aur transport add karein."},{"name":"Bookings, billing aur guest records","purpose":"Simple booking calendar/PMS, payments/invoices, rates calendar, guest contact aur local rules ke mutabik secure identity/guest record process.","when_to_buy":"Paid booking accept karne se pehle","cost_estimate":"Monthly software/payment fees compare karein. Simple system se shuru karein."},{"name":"Food service (agar dena hai)","purpose":"Menu, kitchen/food-safety setup aur activity ke hisaab se FSSAI licence/registration. FoSCoS par current category/criteria check karein.","when_to_buy":"Food prepare/sell karne se pehle","cost_estimate":"Kitchen, staff aur licence needs menu/scale par depend hain. Kitchen ka separate quote lein."}],
                "roadmap":[{"stage":"1. Exact hotel format choose karein","goal":"“Hotel kholna hai” ko aise plan mein badlein jiska budget nikal sakein.","actions":["Lodge/budget hotel/guesthouse/homestay/resort mein se format aur first guest group choose karein.","City, rooms, own/rent property, food yes/no, aur per-night price likhein.","Ministry tourism star classification chahiye ya nahi decide karein; yeh separate quality classification hai, local permit nahi."],"done_when":"Aap ek sentence mein exact plan bata sakein, jaise: “Hospital visitors ke liye 12-room budget lodge, leased building, breakfast only”."},{"stage":"2. Property commit karne se pehle demand test karein","goal":"Long lease se pehle jaan lein guests ko room chahiye aur woh kitna denge.","actions":["Weekdays/weekends area visit karein; hospitals, offices, tourist spots, transport aur events dekhein.","Nearby 8–10 stays ki public room prices, amenities, reviews aur available dates note karein. Online asking price actual occupancy prove nahi karta.","10 potential guests ya local employers/travel desks se baat karein: woh abhi kahan rukte hain, kya missing hai.","Conservative monthly room-night estimate banayein: rooms × open nights × assumed occupancy. Evidence aane tak occupancy ko assumption mark karein."],"done_when":"Ek target guest group, date ke saath competitor notes aur explainable demand assumption ho."},{"stage":"3. Building aur permissions confirm karein","goal":"Aisi building par expensive lease/renovation se bachein jahan hotel operate na kar sakein.","actions":["Local property lawyer se ownership/lease rights aur permitted hotel use verify karayein.","Municipal/building aur fire authority se exact address, layout, floors aur room count ki requirements poochhein.","State tourism/local office se format-specific registration poochhein; local police guest-record requirements bhi check karein.","Food dena hai to FoSCoS par FSSAI category check karein. Alcohol dena ho to state excise se separately confirm karein.","Lease/deposit se pehle approvals, repairs, exit terms aur landlord responsibilities written karein."],"done_when":"Local authority/professional ne building check ki ho aur address-specific approval checklist + repair estimate written ho."},{"stage":"4. Ek sample room aur operations ready karein","goal":"Har room par spend se pehle guest experience aur cost test karein.","actions":["Pehle ek sample room ready karein; target guests se cleanliness, sleep, bathroom, noise, safety aur Wi-Fi par feedback lein.","Furniture, linen, bathroom repair, electrical work aur safety items ka per-room written quote banayein.","Check-in/out, cleaning, laundry, maintenance, booking, cancellation, billing aur complaints ke simple steps likhein.","Food included ho to kitchen, food waste, kitchen staff aur compliance alag cost karein; cafe ka model rooms mein mix mat karein."],"done_when":"Sample room safety/cleaning checklist pass kare, guest offer samjhein, aur room-wise capex quoted ho."},{"stage":"5. Soft-open karein, data dekhein, phir grow karein","goal":"Limited rooms se start karke real booking data ke basis par improve karein.","actions":["Limited rooms ke saath soft opening karein; daily guest feedback lekar issues fix karein.","Occupied room-nights, average room rate, booking source/commission, cleaning cost, cancellations aur complaints track karein.","Har week cash check karein: booking revenue, wages, rent, utilities, repairs aur taxes ke baad ka profit nahi hota.","Rooms, restaurant, events ya second property tabhi add karein jab demand aur cash stable ho."],"done_when":"Apne actual room contribution aur costs se break-even occupancy samjha sakein, aur service consistent ho."}],
                "money":[{"item":"One-time setup (CAPEX = property ready karne ka kharcha)","explanation":"Property deposit/advance ya purchase + legal/inspection + renovation + furniture/linen + safety work + booking/billing system + opening stock + pre-opening wages jodein. Exact room count ke quotes lein; new build vs lease ka total bahut alag hoga."},{"item":"Monthly running cost","explanation":"Rent/loan + salary + laundry/housekeeping + electricity/water/internet + repairs + booking commission + marketing + insurance/accounting aur applicable taxes. Slow months ke liye working cash reserve rakhein."},{"item":"Simple room break-even","explanation":"Break-even occupied room-nights = monthly fixed cost ÷ har occupied room-night se variable costs ke baad bachi amount. Break-even occupancy = required room-nights ÷ (rooms × open nights). Apne rent, salary, room rate, laundry/cleaning aur booking fees use karein. City/property/rooms ke bina honest total nahi de sakte."},{"item":"Room aur food ka paisa alag samjhein","explanation":"Room income se cleaning, laundry, amenities aur booking fee ghataein. Food income se ingredients, wastage aur kitchen labour ghataein. Dono separately cost karne ke baad combine karein."}],
                "risks":[{"risk":"Lease/building use/fire approval na mile","reduce_it":"Deposit/renovation se pehle title, permitted use aur address-specific fire/building conditions verify karein."},{"risk":"Off-season guests kam aayein","reduce_it":"Weekdays aur low season ka separate estimate karein; local employers/travel partners se demand validate karein."},{"risk":"Renovation aur room cost estimate se badh jaye","reduce_it":"Ek sample room banayein, written quotes lein, aur scale karne se pehle contingency add karein."},{"risk":"Booking commission/cancellation se net revenue gir jaye","reduce_it":"Platform terms padhein aur har occupied night ka actual net amount track karein."},{"risk":"Cleanliness/noise/service issue se bad reviews","reduce_it":"Har checkout ke baad room checklist use karein aur issue same day resolve karein."},{"risk":"Food, alcohol ya guest-record rules miss ho jayein","reduce_it":"Extra service tabhi dein jab exact location ke current FSSAI/state/local rules verify ho jaayein."}],
                "growth":["Pehle ek guest group ke liye occupancy aur repeat bookings improve karein.","Breakfast, transport ya events tab add karein jab guest demand ho aur separate costing ke baad profit ho.","Multiple months stable occupancy, guest service aur positive cash flow ke baad rooms/second property expand karein."],
                "first3":["City, hotel type, rooms, property own/rent aur food service plan batayein.","3 properties shortlist karein aur deposit se pehle written building/fire/licence checklist lein.","Nearby room rates aur renovation, staff, laundry, booking software ke exact quotes collect karein."],
                "note":"Yeh India planning guide hai, har city ki final permit list nahi. Building, fire, police, tourism aur food requirements address, rooms aur services par depend hain. Paisa spend karne se pehle local authority aur qualified accountant se confirm karein."
            }
        }
        p = hotel_copy[lang]
        source_copy = {
            "en":[("FSSAI FoSCoS: hotel food eligibility","Check the current hotel/food-business category for your exact activity before serving food."),("CBIC: GST for accommodation","Official GST schedule. Room and food tax treatment depends on current rules and your facts; confirm with an accountant."),("Ministry of Tourism: hotel star classification","Star classification is separate from local building and operating approvals.")],
            "hi":[("FSSAI FoSCoS: होटल में खाने की पात्रता","खाना परोसने से पहले अपने काम के लिए अभी लागू होटल/खाद्य कारोबार की श्रेणी यहाँ जाँचें।"),("CBIC: होटल ठहरने पर GST","सरकारी GST सूची देखें। कमरे और खाने पर टैक्स आपके काम और मौजूदा नियमों पर निर्भर है; अकाउंटेंट से पुष्टि करें।"),("पर्यटन मंत्रालय: होटल स्टार वर्गीकरण","स्टार रेटिंग, स्थानीय बिल्डिंग और होटल चलाने की अनुमति से अलग है।")],
            "hinglish":[("FSSAI FoSCoS: hotel food eligibility","Food serve karne se pehle apni exact activity ki current hotel/food business category yahan check karein."),("CBIC: hotel stay par GST","Official GST schedule check karein. Room aur food ka tax current rules aur aapke setup par depend karta hai; accountant se confirm karein."),("Ministry of Tourism: hotel star classification","Star rating local building aur hotel operating approvals se alag hai.")]
        }
        source_urls = ["https://foscos.fssai.gov.in/search-eligibility/Reg","https://cbic-gst.gov.in/hindi/gst-goods-services-rates.html","https://www.tourism.gov.in/star-classification-hotels"]
        sources = [{"title":title,"claim":claim,"url":url} for (title,claim),url in zip(source_copy[lang],source_urls)]
        result = {"title":goal,"summary":p["summary"],"what_this_means":p["intro"],"customer":p["customer"],"first_version":p["first"],"resources":p["resources"],"roadmap":p["roadmap"],"money_plan":p["money"],"risks":p["risks"],"growth":p["growth"],"first_3_actions":p["first3"],"images":BLUEPRINT_IMAGES["hotel"],"image_note":image_note[lang],"business_type":"hotel","language":lang,"mode":{"en":"Hotel and lodging starter roadmap","hi":"होटल शुरू करने का आसान रोडमैप","hinglish":"Hotel shuru karne ka simple roadmap"}[lang],"note":p["note"],"sources":sources}
        return jsonify(result)
    # Pharmacy is a regulated, location-sensitive business. Use a careful India-specific
    # plan instead of a generic AI guess, and attach the underlying official references.
    if kind == "pharmacy":
        plans = {
            "en": {
                "summary":"A practical India starter plan for an independent retail medical store. The exact licence checklist comes from your State Drugs Control / FDA office.",
                "intro":"A pharmacy is not just a shop with shelves. You sell medicines under a retail drug licence, with a registered pharmacist supervising dispensing. First decide whether you mean an independent medical store or a PM Jan Aushadhi Kendra; scheme rules differ.",
                "customer":"Nearby households, clinic patients, and people who need reliable medicine availability. Validate the specific group around your proposed street; this plan does not assume local demand.",
                "first":"A small, compliant retail store with a focused opening stock chosen from local prescriptions and supplier availability. Do not buy a huge catalogue before you know what the neighbourhood needs.",
                "resources":[
                    {"name":"State retail drug licence","purpose":"Legal permission to stock and sell the relevant categories of medicines. CDSCO rules list retail licence forms; the state authority processes your application.","when_to_buy":"Before stocking or selling any medicine","cost_estimate":"Fees and document checklist vary by state and licence category. Ask your State Drugs Control / FDA office for its current retail checklist."},
                    {"name":"Registered pharmacist","purpose":"Qualified person to supervise medicine dispensing. Confirm the pharmacist’s registration and the exact attendance conditions with the state licensing authority.","when_to_buy":"Before applying / opening","cost_estimate":"Get local salary quotes; do not assume an owner can replace this role without the required qualification."},
                    {"name":"Shop premises and dispensing area","purpose":"A suitable, clean premises with a separate dispensing section and storage. Schedule N in the Drugs Rules specifies at least 6 m² for the dispensing section for one pharmacist, plus 2 m² for each additional pharmacist.","when_to_buy":"Check the state checklist before signing a lease","cost_estimate":"Rent and fit-out are city-specific. Have the licensing authority confirm the premises plan and measurement before paying a deposit."},
                    {"name":"Shelves, billing and inventory system","purpose":"Keep products arranged and record sale, batch, expiry, purchase bills and stock. A basic computer/POS and barcode scanner can help; compare local quotes.","when_to_buy":"After premises and licence path are confirmed","cost_estimate":"Get 2–3 local vendor quotes; choose a system that tracks batch and expiry."},
                    {"name":"Medicine stock and authorized suppliers","purpose":"Buy from licensed distributors and keep purchase invoices. Start with a short list based on local prescription patterns; agree on expiry/return terms.","when_to_buy":"Only after the licence is in place","cost_estimate":"This is often a major cash requirement. Price the opening list with at least 2–3 licensed distributors before deciding the budget."},
                    {"name":"Suitable storage","purpose":"Keep products as their labels require. A dedicated refrigerator and temperature log are needed only for products that require cold storage.","when_to_buy":"Before ordering any temperature-sensitive products","cost_estimate":"Get a local equipment quote if your planned stock requires it; do not buy a fridge blindly."}
                ],
                "roadmap":[
                    {"stage":"1. Pick the exact shop format","goal":"Choose independent retail medical store or PM Jan Aushadhi Kendra; they are not the same setup.","actions":["Write down the medicines and services you plan to offer.","If you mean Jan Aushadhi, read its separate current eligibility and application rules before planning the shop.","Choose one neighbourhood and note your available budget and whether you already have a registered pharmacist."],"done_when":"You have one clear format, a city/state, and know which state licensing office to contact."},
                    {"stage":"2. Check the location before renting","goal":"Make sure a real customer need and a licensable premises exist before locking in rent.","actions":["Walk the proposed area at morning, afternoon and evening; count nearby pharmacies and note clinics, housing and foot traffic.","Ask 15–20 residents what medicine availability or service is missing; do not treat guesses as market data.","Show the shop plan and measurements to the State Drugs Control / FDA office and ask for its current retail application checklist."],"done_when":"You have written licensing guidance for that state and evidence from local visits, not only an attractive shop."},
                    {"stage":"3. Confirm pharmacist, licence and documents","goal":"Get the regulated parts right before buying inventory.","actions":["Confirm the registered pharmacist and required working/attendance arrangement with the licensing authority.","Prepare the premises plan and documents exactly as the state checklist asks.","Apply for the applicable retail drug licence and wait for approval/inspection steps; do not start medicine sales before permission."],"done_when":"The correct retail licence has been granted and pharmacist/premises conditions are satisfied."},
                    {"stage":"4. Set up storage, billing and a small stock","goal":"Open with traceable stock and safe handling instead of tying up all your money in slow-moving boxes.","actions":["Get written quotes from 2–3 licensed distributors; compare invoice terms, delivery, replacement and near-expiry returns.","Set up billing and batch/expiry tracking; check every delivery against its invoice.","Store each product as its label requires. Keep temperature records and cold storage for products that require it.","Start with a limited opening list based on local demand evidence and supplier lead times."],"done_when":"You can trace each item to its supplier invoice and check its batch, expiry and storage requirements."},
                    {"stage":"5. Open carefully and review every week","goal":"Serve customers reliably and learn which stock actually moves.","actions":["Dispense under the required pharmacist supervision; sell prescription-only medicines only against a valid prescription.","Give a bill for every sale and keep required records; follow the state authority’s instructions for each medicine category.","Track daily sales, gross profit, expiry loss, stock-outs and repeat customers.","Reorder only what moves; use a written expiry/recall check routine."],"done_when":"You can see which items earn money after their purchase cost and monthly bills, and which stock is sitting unused."}
                ],
                "money":[
                    {"item":"One-time setup budget","explanation":"Add rent deposit + fit-out + shelves/POS + licence/document costs + first stock + any required storage equipment. Get written local quotes; the city, shop size, product mix and state fees change the total."},
                    {"item":"Monthly running cost","explanation":"Add rent + pharmacist/staff pay + electricity + software/phone + delivery and other regular bills. Keep enough cash for restocking while customers pay."},
                    {"item":"Simple break-even check","explanation":"Break-even bills per month = monthly fixed costs ÷ average gross profit left per bill. Example only: if fixed costs were ₹60,000 and gross profit averaged ₹100 per bill, you would need 600 bills/month before other losses/taxes. Replace both figures with your own quotes and actual sales; ₹100 is not a pharmacy industry benchmark."},
                    {"item":"Avoid false precision","explanation":"No honest total can be given without your city, shop size, rent quote, pharmacist cost and opening stock list. Share those details to build a line-by-line estimate."}
                ],
                "risks":[
                    {"risk":"Taking a lease for premises that do not meet the state checklist","reduce_it":"Ask the state licensing office to review the location measurements and premises requirements before paying a non-refundable deposit."},
                    {"risk":"Opening without the right licence or pharmacist arrangement","reduce_it":"Use the current state retail checklist and get confirmation from the licensing authority before stocking/selling."},
                    {"risk":"Expired or slow-moving stock traps your cash","reduce_it":"Begin with a focused list, track batch/expiry in billing software, and negotiate written near-expiry return terms."},
                    {"risk":"Wrong storage damages medicines","reduce_it":"Follow each product label; monitor temperature and use suitable cold storage only where required."},
                    {"risk":"Assuming customers will come because a clinic is nearby","reduce_it":"Count footfall, map competitors and interview nearby residents before committing to rent."}
                ],
                "growth":["First build trust through availability, clear bills, and dependable service.","Add stock categories only when local requests and sales records support them.","Consider home delivery or another branch only after checking local rules and the first shop’s real monthly numbers."],
                "first3":["Tell me your city/state and whether this is an independent medical store or Jan Aushadhi.","Find a registered pharmacist and ask your State Drugs Control / FDA office for the latest retail licence checklist.","Visit 2–3 possible locations and collect rent, supplier and pharmacist quotes before estimating your total budget."],
                "note":"Official rules are linked below, but this is a planning guide, not a licence approval. State-level application requirements can differ; confirm the current checklist with the licensing authority for your exact location."
            },
            "hi": {
                "summary":"भारत में स्वतंत्र मेडिकल स्टोर शुरू करने का आसान प्लान। सही लाइसेंस की सूची आपके राज्य के ड्रग कंट्रोल / FDA विभाग से लेनी होगी।",
                "intro":"फार्मेसी सिर्फ़ दवाइयों की अलमारी वाली दुकान नहीं है। दवाइयाँ बेचने के लिए रिटेल ड्रग लाइसेंस और दवा देने पर रजिस्टर्ड फार्मासिस्ट की निगरानी ज़रूरी होती है। पहले तय करें: स्वतंत्र मेडिकल स्टोर या PM जन औषधि केंद्र; दोनों के नियम अलग हैं।",
                "customer":"पास के घरों के लोग, क्लिनिक के मरीज़ और जिन्हें भरोसे से दवा चाहिए। अपने चुने हुए इलाके में किसे क्या चाहिए, यह जाँचें; यहाँ स्थानीय मांग का दावा नहीं किया गया है।",
                "first":"छोटी और नियमों के अनुसार चलने वाली दुकान। शुरुआत में वही दवाइयाँ रखें जिनकी मांग आसपास के पर्चों और सप्लायर से जाँचकर मिले। बिना जाँचे बहुत बड़ा स्टॉक न खरीदें।",
                "resources":[
                    {"name":"राज्य का रिटेल ड्रग लाइसेंस","purpose":"दवाइयों को रखने और बेचने की कानूनी अनुमति। CDSCO के नियम रिटेल लाइसेंस के फॉर्म बताते हैं; आवेदन राज्य विभाग संभालता है।","when_to_buy":"दवा रखने या बेचने से पहले","cost_estimate":"फीस और कागज़ों की सूची राज्य और लाइसेंस के प्रकार से बदलती है। अपने राज्य के ड्रग कंट्रोल / FDA विभाग से ताज़ा रिटेल चेकलिस्ट लें।"},
                    {"name":"रजिस्टर्ड फार्मासिस्ट","purpose":"योग्य व्यक्ति जो दवा देने के काम की निगरानी करे। उनकी रजिस्ट्रेशन और दुकान पर उपस्थित रहने की शर्त राज्य विभाग से पक्की करें।","when_to_buy":"आवेदन और दुकान खोलने से पहले","cost_estimate":"स्थानीय वेतन पूछें; जरूरी योग्यता के बिना यह न मानें कि मालिक यह भूमिका निभा सकता है।"},
                    {"name":"दुकान और दवा देने की जगह","purpose":"साफ़ दुकान, अलग दवा देने का हिस्सा और सही स्टोरेज। Drugs Rules की Schedule N में एक फार्मासिस्ट के dispensing section के लिए कम से कम 6 वर्ग मीटर और हर अतिरिक्त फार्मासिस्ट के लिए 2 वर्ग मीटर और लिखा है।","when_to_buy":"किराये पर हस्ताक्षर करने से पहले राज्य की सूची जाँचें","cost_estimate":"किराया और सजावट शहर पर निर्भर हैं। जमा रकम देने से पहले विभाग से नक्शा और नाप की पुष्टि लें।"},
                    {"name":"रैक, बिलिंग और स्टॉक सिस्टम","purpose":"दवा की खरीद-बिक्री, बैच नंबर, समाप्ति तारीख और बिल का रिकॉर्ड रखने के लिए। कंप्यूटर/POS और बारकोड स्कैनर मदद कर सकते हैं।","when_to_buy":"जगह और लाइसेंस का रास्ता पक्का होने के बाद","cost_estimate":"2–3 स्थानीय भाव लें; ऐसा सिस्टम चुनें जो बैच और expiry तारीख दिखाए।"},
                    {"name":"दवाइयों का स्टॉक और अधिकृत सप्लायर","purpose":"लाइसेंस वाले वितरक से बिल सहित खरीदें। शुरुआत में आसपास की मांग के अनुसार कम सूची रखें और expiry/वापसी की शर्त लिखित लें।","when_to_buy":"लाइसेंस मिलने के बाद ही","cost_estimate":"इसमें काफी पैसा लग सकता है। बजट तय करने से पहले 2–3 लाइसेंस वाले सप्लायर से शुरुआती सूची के भाव लें।"},
                    {"name":"उचित स्टोरेज","purpose":"दवा के लेबल में जैसे रखने को कहा है, वैसे रखें। फ्रिज और तापमान रिकॉर्ड केवल उन दवाइयों के लिए चाहिए जिन्हें ठंडा रखना जरूरी है।","when_to_buy":"ठंडे स्टोरेज वाली दवा मंगाने से पहले","cost_estimate":"ज़रूरत हो तभी स्थानीय मशीन का भाव लें; बिना जाँच फ्रिज न खरीदें।"}
                ],
                "roadmap":[
                    {"stage":"1. दुकान का प्रकार चुनें","goal":"स्वतंत्र मेडिकल स्टोर या PM जन औषधि केंद्र चुनें; दोनों एक जैसे नहीं हैं।","actions":["लिखें कि आप किस तरह की दवाइयाँ और सेवाएँ देना चाहते हैं।","जन औषधि चाहिए तो उसकी अलग और ताज़ा पात्रता/आवेदन शर्तें पढ़ें।","एक इलाका चुनें और अपना बजट तथा फार्मासिस्ट की उपलब्धता लिखें।"],"done_when":"दुकान का प्रकार, शहर/राज्य और संपर्क करने वाला लाइसेंस विभाग पता हो।"},
                    {"stage":"2. किराये से पहले जगह जाँचें","goal":"किराया तय करने से पहले ग्राहक की जरूरत और लाइसेंस वाली दुकान की पुष्टि करें।","actions":["सुबह, दोपहर और शाम इलाके में जाएँ; आसपास की दवा दुकानें, क्लिनिक, घर और लोगों की आवाजाही नोट करें।","15–20 लोगों से पूछें कि दवा या सेवा में क्या कमी है; अंदाज़े को बाजार का पक्का डेटा न मानें।","दुकान का नाप/नक्शा राज्य ड्रग कंट्रोल / FDA कार्यालय को दिखाकर ताज़ा आवेदन सूची पूछें।"],"done_when":"राज्य विभाग की लिखित जानकारी और इलाके के अपने निरीक्षण हों।"},
                    {"stage":"3. फार्मासिस्ट और लाइसेंस पक्का करें","goal":"स्टॉक खरीदने से पहले जरूरी नियम पूरे करें।","actions":["लाइसेंस विभाग से रजिस्टर्ड फार्मासिस्ट और दुकान पर उनकी मौजूदगी की शर्त पूछें।","राज्य की सूची के मुताबिक दुकान का नक्शा और दस्तावेज़ तैयार करें।","सही रिटेल लाइसेंस के लिए आवेदन करें; अनुमति से पहले दवा बेचना शुरू न करें।"],"done_when":"लाइसेंस मिल जाए और फार्मासिस्ट/दुकान की शर्तें पूरी हों।"},
                    {"stage":"4. बिलिंग, स्टोरेज और छोटा स्टॉक तैयार करें","goal":"हर दवा का स्रोत पता रहे और सारा पैसा धीमे बिकने वाले स्टॉक में न फँसे।","actions":["2–3 लाइसेंस वाले सप्लायर से लिखित भाव लें; बिल, डिलीवरी और expiry पर वापसी की शर्त पूछें।","बिलिंग में बैच और expiry रिकॉर्ड चालू करें; हर डिलीवरी को बिल से मिलाएँ।","लेबल के अनुसार दवा रखें। ठंडा स्टोरेज जरूरी दवाओं का तापमान रिकॉर्ड करें।","इलाके की जाँची हुई मांग के आधार पर छोटी शुरुआती सूची रखें।"],"done_when":"हर दवा का सप्लायर बिल, बैच, expiry और रखने का तरीका पता हो।"},
                    {"stage":"5. सावधानी से खोलें और हर हफ्ते हिसाब देखें","goal":"भरोसे से सेवा दें और जानें कौन सा स्टॉक सच में बिकता है।","actions":["नियम के अनुसार फार्मासिस्ट की निगरानी में दवा दें; पर्चे वाली दवा सही पर्चे पर ही दें।","हर बिक्री का बिल दें और जरूरी रिकॉर्ड रखें; दवा के प्रकार के नियम मानें।","रोज़ बिक्री, खरीद के बाद बचा लाभ, expiry में नुकसान, स्टॉक खत्म होना और दोबारा आने वाले ग्राहक लिखें।","कम बिकने वाली दवाइयाँ बार-बार न मंगाएँ; expiry/वापसी की लिखित जाँच रखें।"],"done_when":"आपको पता हो कि महीने के खर्च के बाद कौन सा स्टॉक कमाई देता है और कौन सा पड़ा रहता है।"}
                ],
                "money":[
                    {"item":"एक बार का सेटअप बजट","explanation":"जोड़ें: किराया जमा + सजावट + रैक/POS + लाइसेंस/कागज़ + शुरुआती स्टॉक + जरूरत का स्टोरेज उपकरण। शहर, दुकान का आकार और दवाओं की सूची से रकम बदलेगी; स्थानीय लिखित भाव लें।"},
                    {"item":"हर महीने का खर्च","explanation":"किराया + फार्मासिस्ट/कर्मचारी का वेतन + बिजली + सॉफ्टवेयर/फोन + डिलीवरी और नियमित बिल जोड़ें। दोबारा स्टॉक खरीदने के लिए नकद बचाकर रखें।"},
                    {"item":"खर्च पूरा होने की आसान गणना","explanation":"महीने में जरूरी बिलों की संख्या = हर महीने के तय खर्च ÷ हर बिल से खरीद लागत के बाद बचा औसत लाभ। सिर्फ़ उदाहरण: खर्च ₹60,000 और हर बिल पर ₹100 बचे तो 600 बिल/महीना चाहिए। ₹100 उद्योग का औसत नहीं है; अपने भाव और बिक्री से संख्या बदलें।"},
                    {"item":"बिना आधार पक्का खर्च नहीं","explanation":"शहर, दुकान का आकार, किराया, फार्मासिस्ट की लागत और स्टॉक सूची के बिना सही कुल बजट बताना संभव नहीं। ये जानकारी दें तो मद के हिसाब से अनुमान बनाया जा सकता है।"}
                ],
                "risks":[
                    {"risk":"ऐसी दुकान किराये पर ले लेना जो लाइसेंस की शर्त पूरी न करे","reduce_it":"जमा रकम देने से पहले राज्य लाइसेंस विभाग से नाप और दुकान की शर्तें पक्की करें।"},
                    {"risk":"सही लाइसेंस या फार्मासिस्ट व्यवस्था के बिना शुरू करना","reduce_it":"ताज़ा राज्य चेकलिस्ट लें और दवा रखने/बेचने से पहले विभाग से पुष्टि करें।"},
                    {"risk":"दवा expire हो जाए या धीरे बिके और पैसा फँस जाए","reduce_it":"छोटी सूची से शुरू करें, बैच/expiry दर्ज करें और नजदीकी expiry पर वापसी की लिखित शर्त लें।"},
                    {"risk":"गलत तापमान से दवा खराब हो जाए","reduce_it":"हर दवा के लेबल के अनुसार रखें; जहाँ ठंड जरूरी है वहाँ तापमान देखें और रिकॉर्ड करें।"},
                    {"risk":"क्लिनिक पास है इसलिए ग्राहक ज़रूर आएँगे ऐसा मान लेना","reduce_it":"किराये से पहले आवाजाही गिनें, आसपास की दुकानें देखें और स्थानीय लोगों से बात करें।"}
                ],
                "growth":["पहले भरोसेमंद स्टॉक, साफ़ बिल और अच्छे व्यवहार से पहचान बनाएँ।","बिक्री रिकॉर्ड और लोगों की मांग देखकर ही नई दवाओं की श्रेणी जोड़ें।","होम डिलीवरी या दूसरी दुकान से पहले स्थानीय नियम और पहली दुकान का असली मासिक हिसाब देखें।"],
                "first3":["अपना शहर/राज्य और दुकान का प्रकार बताएं: स्वतंत्र मेडिकल स्टोर या जन औषधि।","रजिस्टर्ड फार्मासिस्ट खोजें और राज्य ड्रग कंट्रोल / FDA से ताज़ा रिटेल लाइसेंस सूची माँगें।","कुल बजट जोड़ने से पहले 2–3 जगह, सप्लायर और फार्मासिस्ट के भाव लें।"],
                "note":"नीचे सरकारी नियमों के लिंक हैं, पर यह योजना लाइसेंस की मंजूरी नहीं है। राज्य के आवेदन नियम अलग हो सकते हैं; अपने पते के लाइसेंस विभाग से मौजूदा सूची पक्की करें।"
            },
            "hinglish": {
                "summary":"India mein independent retail medical store ke liye practical starter plan. Exact licence checklist aapke State Drugs Control / FDA office se leni hogi.",
                "intro":"Pharmacy sirf shelves wali shop nahi hoti. Medicines bechne ke liye retail drug licence aur dispensing par registered pharmacist ki supervision chahiye. Pehle choose karein: independent medical store ya PM Jan Aushadhi Kendra; dono ke rules alag hain.",
                "customer":"Nearby homes ke log, clinic patients, aur jinhe medicine reliably chahiye. Apni proposed gali ke customers ko khud check karein; yeh plan local demand assume nahi karta.",
                "first":"Chhota, compliant retail store aur focused opening stock. Pehle local prescriptions aur suppliers se demand samjhein; bina check kiye bahut bada stock mat kharidein.",
                "resources":[
                    {"name":"State retail drug licence","purpose":"Medicines stock/sell karne ki legal permission. CDSCO rules retail licence forms batate hain; application state authority process karti hai.","when_to_buy":"Medicine stock ya sale se pehle","cost_estimate":"Fees aur documents state aur licence category se change hote hain. Apne State Drugs Control / FDA se latest retail checklist maangein."},
                    {"name":"Registered pharmacist","purpose":"Qualified person jo medicines dene ke kaam ko supervise kare. Registration aur shop par unki attendance conditions state authority se confirm karein.","when_to_buy":"Application/opening se pehle","cost_estimate":"Local salary quote lein; required qualification ke bina owner role assume mat karein."},
                    {"name":"Shop aur dispensing section","purpose":"Saaf premises, separate dispensing area aur suitable storage. Drugs Rules ke Schedule N mein ek pharmacist ke dispensing section ke liye minimum 6 sq m aur har additional pharmacist ke liye 2 sq m extra diya hai.","when_to_buy":"Lease sign karne se pehle state checklist check karein","cost_estimate":"Rent aur fit-out city ke hisaab se hain. Deposit dene se pehle authority se plan/measurement confirm karein."},
                    {"name":"Shelves, billing aur inventory system","purpose":"Sale, batch, expiry, purchase bill aur stock track karein. Basic computer/POS aur barcode scanner useful ho sakte hain.","when_to_buy":"Premises aur licence path confirm hone ke baad","cost_estimate":"2–3 local quotes lein; batch aur expiry tracking zaroor dekhein."},
                    {"name":"Medicine stock aur licensed suppliers","purpose":"Licensed distributor se invoice ke saath kharidein. Local demand wali short list se shuru karein aur expiry/return terms likhit mein lein.","when_to_buy":"Licence milne ke baad hi","cost_estimate":"Yeh bada cash expense ho sakta hai. Budget set karne se pehle 2–3 licensed distributors se opening list ke quotes lein."},
                    {"name":"Sahi storage","purpose":"Product label ke hisaab se store karein. Fridge aur temperature log sirf un medicines ke liye chahiye jinko cold storage chahiye.","when_to_buy":"Cold-storage products order karne se pehle","cost_estimate":"Zarurat ho tabhi local equipment quote lein; bina check fridge na kharidein."}
                ],
                "roadmap":[
                    {"stage":"1. Shop ka format choose karein","goal":"Independent medical store ya PM Jan Aushadhi Kendra choose karein; dono same setup nahi hain.","actions":["Likhein kaunsi medicine categories aur services denge.","Jan Aushadhi chahiye to uski separate latest eligibility aur application rules padhein.","Ek neighbourhood choose karein; budget aur registered pharmacist availability note karein."],"done_when":"Ek clear format, city/state, aur licensing office ka contact pata ho."},
                    {"stage":"2. Rent se pehle location check karein","goal":"Long rent commitment se pehle real customer need aur licence-suitable premises check karein.","actions":["Subah, dopahar, shaam area visit karein; nearby pharmacies, clinics, homes aur footfall note karein.","15–20 residents se poochhein kya medicine availability/service missing hai; guesses ko market data mat kahein.","Shop plan aur measurements State Drugs Control / FDA office ko dikha kar latest retail checklist maangein."],"done_when":"State authority ki written guidance aur apne local visits ka evidence ho."},
                    {"stage":"3. Pharmacist aur licence confirm karein","goal":"Inventory kharidne se pehle regulated requirements poore karein.","actions":["Registered pharmacist aur attendance requirement licence office se confirm karein.","State checklist ke hisaab se premises plan aur documents tayyar karein.","Applicable retail drug licence ke liye apply karein; approval se pehle medicines sell na karein."],"done_when":"Licence mil gaya aur pharmacist/premises conditions complete hain."},
                    {"stage":"4. Billing, storage aur limited stock ready karein","goal":"Stock traceable rahe aur saara cash slow-moving boxes mein na phanse.","actions":["2–3 licensed distributors se written quotes lein; invoices, delivery aur near-expiry return terms compare karein.","Billing system mein batch/expiry tracking on karein; delivery ko invoice se match karein.","Label ke mutabik store karein; cold storage medicines ka temperature log rakhein.","Local demand ke evidence par chhoti opening list banayein."],"done_when":"Har item ka supplier invoice, batch, expiry aur storage requirement pata hai."},
                    {"stage":"5. Carefully open karein, har hafte numbers dekhein","goal":"Reliable service dein aur samjhein kaunsa stock sach mein bikta hai.","actions":["Required pharmacist supervision mein dispense karein; prescription-only medicines valid prescription par dein.","Har sale ka bill dein aur required records maintain karein.","Daily sales, purchase cost ke baad bacha profit, expiry loss, stock-outs aur repeat customers note karein.","Slow-moving items reorder na karein; expiry/recall check routine likhein."],"done_when":"Pata ho kaunsa stock monthly costs ke baad paisa kama raha hai aur kya pada reh raha hai."}
                ],
                "money":[
                    {"item":"One-time setup budget","explanation":"Rent deposit + fit-out + shelves/POS + licence/documents + opening stock + needed storage equipment add karein. City, shop size aur stock list se total change hoga; local written quotes lein."},
                    {"item":"Monthly running cost","explanation":"Rent + pharmacist/staff salary + electricity + software/phone + delivery aur regular bills add karein. Restocking ke liye cash reserve rakhein."},
                    {"item":"Simple break-even check","explanation":"Har month required bills = monthly fixed costs ÷ average gross profit per bill. Sirf example: fixed cost ₹60,000 aur per bill ₹100 profit ho to 600 bills/month chahiye. ₹100 pharmacy industry benchmark nahi hai; apne quotes aur sales se values replace karein."},
                    {"item":"Fake exact budget se bachein","explanation":"City, shop size, rent, pharmacist cost aur opening stock ke bina honest total nahi bata sakte. Yeh details dein to item-wise estimate bana sakte hain."}
                ],
                "risks":[
                    {"risk":"Aisi shop rent par lena jo state checklist pass na kare","reduce_it":"Non-refundable deposit se pehle state licensing office se premises measurements aur conditions confirm karein."},
                    {"risk":"Sahi licence ya pharmacist arrangement ke bina start karna","reduce_it":"Current state checklist follow karein aur stock/sale se pehle licensing authority se confirm karein."},
                    {"risk":"Expired/slow stock mein cash phans jana","reduce_it":"Small list se start karein, batch/expiry track karein aur near-expiry return terms likhit lein."},
                    {"risk":"Wrong storage se medicine damage","reduce_it":"Label follow karein; sirf required cold-storage products ka temperature monitor karein."},
                    {"risk":"Clinic paas dekh kar customer demand assume kar lena","reduce_it":"Rent commit se pehle footfall count, competitor map aur resident interviews karein."}
                ],
                "growth":["Pehle medicines available rakhein, proper bills dein aur reliable service banayein.","Sales records aur customer requests ke basis par categories add karein.","Delivery/second shop se pehle local rules aur first shop ke real monthly numbers check karein."],
                "first3":["Apna city/state aur format batayein: independent medical store ya Jan Aushadhi.","Registered pharmacist identify karke State Drugs Control / FDA se latest retail checklist maangein.","Total budget banane se pehle 2–3 locations, suppliers aur pharmacist ke quotes collect karein."],
                "note":"Neeche government rules ke links hain, par yeh licence approval nahi hai. State application requirements alag ho sakti hain; apne exact location ki authority se latest checklist confirm karein."
            }
        }
        p = plans[lang]
        state_sources = []
        if any(x in context["location"].lower() for x in ("maharashtra", "pune", "mumbai", "nagpur", "nashik", "thane", "aurangabad")):
            state_sources.append({"title":"Maharashtra FDA: retail sale and pharmacist supervision","url":"https://medical.maharashtra.gov.in/en/food-drugs-administration-fda/","claim":"Maharashtra FDA describes valid licensing, billing, pharmacist supervision, and prescription safeguards."})
        result = {
            "title":goal,"summary":p["summary"],"what_this_means":p["intro"],"customer":p["customer"],"first_version":p["first"],
            "resources":p["resources"],"roadmap":p["roadmap"],"money_plan":p["money"],"risks":p["risks"],"growth":p["growth"],"first_3_actions":p["first3"],
            "images":BLUEPRINT_IMAGES["pharmacy"],"image_note":image_note[lang],"business_type":"pharmacy","language":lang,
            "mode":{"en":"India pharmacy starter roadmap","hi":"भारत में मेडिकल स्टोर का आसान रोडमैप","hinglish":"India medical store ka simple roadmap"}[lang],
            "note":p["note"],"sources":[
                {"title":"CDSCO Drugs Rules, 1945 (2024 PDF)","url":"https://cdsco.gov.in/opencms/resources/UploadCDSCOWeb/2022/drug_rules/Drugs%20Rules%201945_2024%2009.09.2024.pdf","claim":"Official central rules: retail drug licence forms, dispensing supervision conditions and Schedule N pharmacy premises requirements."},
                {"title":"CDSCO: Drugs Rules index","url":"https://www.cdsco.gov.in/opencms/opencms/en/Acts-and-rules/Drugs-Rules/","claim":"Official index for rules and amendments; check updates before applying."}
            ] + state_sources
        }
        return jsonify(result)
    api_key = os.environ.get("OPENAI_API_KEY")
    if api_key:
        prompt = f"Create one practical beginner-friendly startup execution blueprint as JSON object. Required keys: title, summary, what_this_means, customer, first_version, resources (array of {{name, purpose, when_to_buy, cost_estimate}}), roadmap (array of {{stage, goal, actions (array), done_when}}), money_plan (array of {{item, explanation}}), risks (array of {{risk, reduce_it}}), growth (array of strings), first_3_actions (array of strings). Answer completely in {'simple English' if lang == 'en' else 'Hindi' if lang == 'hi' else 'Hinglish'}. User wants: {goal}. Context: {json.dumps(context, ensure_ascii=False)}. Tailor every step to the exact business. Explain jargon in everyday language. Prefer testing demand and building a small first version before buying large machines, signing long leases, or hiring. Costs must be clearly marked as rough estimates, with what changes them; if local data is missing say quotes are needed. Never invent market facts or present legal advice as certain. Mention that licenses/safety rules depend on local jurisdiction and product type."
        try:
            payload = json.dumps({"model": os.environ.get("OPENAI_MODEL", "gpt-4o-mini"), "messages":[{"role":"system","content":"You are a careful small-business coach. Return only valid JSON with a top-level blueprint object."},{"role":"user","content":prompt}],"temperature":0.35,"response_format":{"type":"json_object"}}).encode()
            req = urllib.request.Request("https://api.openai.com/v1/chat/completions", data=payload, headers={"Authorization":f"Bearer {api_key}","Content-Type":"application/json"})
            with urllib.request.urlopen(req, timeout=35) as response:
                parsed = json.loads(json.loads(response.read())["choices"][0]["message"]["content"])
            result = parsed.get("blueprint", parsed)
            if isinstance(result, dict) and result.get("roadmap"):
                result.update({"images":BLUEPRINT_IMAGES[kind],"image_note":image_note[lang],"business_type":kind,"language":lang,"mode":"AI tailored blueprint"})
                return jsonify(result)
        except (urllib.error.URLError, TimeoutError, ValueError, KeyError, IndexError, TypeError):
            pass
    # Offline plans are specific launch sequences, not live market research.
    if lang in ("hi", "hinglish"):
        common = {"what":"इसे आसान भाषा में समझें: पहले छोटा नमूना या छोटा परीक्षण करें। ग्राहक से बात करके पक्का करें कि वे इसे चाहते और इसके लिए भुगतान करना चाहते हैं। बड़ी मशीन या लंबा किराया बाद में तय करें।", "note":"खर्च के अनुमान बहुत मोटे हैं। शहर, जगह, क्षमता, सामान और काम बाहर करवाने से रकम बदलती है। खरीदने से पहले 3 सप्लायर से लिखित भाव लें। नियम और लाइसेंस आपके शहर और उत्पाद पर निर्भर हैं; स्थानीय विभाग से पुष्टि करें।"}
        plans = {
            "robotics": {"customer":"कारखाने, गोदाम या खेत जिन्हें एक दोहराया जाने वाला काम तेज़ या सुरक्षित करना है।", "first":"एक छोटा रोबोट जो सिर्फ़ एक काम करे, जैसे चीज़ उठाना, निरीक्षण करना या तय रास्ते पर चलना।", "resources":[("लैपटॉप और डिज़ाइन सॉफ़्टवेयर","रोबोट का आकार और जोड़ बनाने के लिए","शुरू में", "मौजूदा लैपटॉप से शुरू करें; प्रो लाइसेंस की कीमत अलग जाँचें"),("माइक्रोकंट्रोलर, मोटर, सेंसर और तार","रोबोट को चलाने और आसपास समझने के लिए","पहले नमूने के लिए","छोटे नमूने के पुर्ज़े लगभग ₹25,000–₹2 लाख; डिज़ाइन के अनुसार बदलेंगे"),("3D प्रिंटर या पार्ट बनाने वाला वर्कशॉप","बॉडी और जोड़ बनवाने के लिए","पहले किराये/बाहर से लें","अपनी मशीन खरीदने से पहले प्रति पार्ट भाव लें"),("सुरक्षा परीक्षण का सेटअप","रुकने, टकराने और भार की जाँच के लिए","पहले ग्राहक परीक्षण से पहले","सुरक्षा विशेषज्ञ की मदद का भाव लें")], "roadmap":[("काम चुनें","एक असली और महँगा ग्राहक काम चुनें",["10 कारखानों/ग्राहकों से पूछें कौन सा काम बार-बार होता है","आज वे इसे कैसे करते हैं और इससे कितना समय/नुकसान होता है, लिखें","एक काम और एक ग्राहक प्रकार तय करें"],"कम से कम 3 ग्राहक नमूना देखने या पायलट पर बात करने को तैयार हों"),("कागज़ पर डिज़ाइन","पहले काम करने लायक साधारण डिज़ाइन तय करें",["रोबोट का चित्र और आकार बनाएं","तय करें कितना वजन उठाना या कितनी दूर चलना है","जो पुर्ज़े बाहर बन सकते हैं उनकी सूची बनाएं"],"आवश्यक पुर्ज़े, अनुमान और परीक्षण तरीका लिखित हो"),("पहला नमूना","छोटा रोबोट बनाकर एक ही काम जाँचें",["सस्ते तैयार पुर्ज़ों से शुरू करें","बॉडी/फ्रेम बाहर से बनवाएं","एक सुरक्षित जगह में बार-बार चलाकर देखें"],"रोबोट तय काम लगातार करे और आप उसकी गलती समझ सकें"),("सुरक्षित पायलट","ग्राहक की जगह पर सीमित परीक्षण करें",["सुरक्षा जांच और आपातकाल में रोकने का तरीका जोड़ें","एक ग्राहक के साथ सीमित समय का पायलट लिखित करें","समय, खराबी और मदद की जरूरत दर्ज करें"],"ग्राहक लिखे कि समाधान उपयोगी था और अगला भुगतान वाला कदम क्या है"),("बेचना और सुधारना","मांग साबित होने के बाद ही उत्पादन बढ़ाएं",["पुर्ज़ों और मरम्मत की व्यवस्था बनाएं","स्थापना, प्रशिक्षण और सर्विस का शुल्क तय करें","हर ग्राहक से समस्या लेकर अगला संस्करण सुधारें"],"दोहराए जाने वाला ऑर्डर और मरम्मत संभालने का तरीका हो")], "money":[("पहले खर्च","एक नमूने के लिए पुर्ज़े, डिज़ाइन और बाहर से पार्ट बनवाने का खर्च रखें; पहले कम मात्रा खरीदें।"),("कमाई","मशीन बेचने, लगाने, प्रशिक्षण और मरम्मत के अलग-अलग दाम जाँचें।"),("बड़ा निवेश","वर्कशॉप या उत्पादन लाइन तभी लें जब पायलट/ऑर्डर दिखाएं कि कितनी यूनिट बिकेंगी।")], "risks":[("रोबोट काम न करे या असुरक्षित हो","पहले कम गति/कम भार में टेस्ट कराएं; विशेषज्ञ से सुरक्षा जाँच कराएं।"),("ग्राहक कीमत न दे","फैक्टरी में खरीदने वाले व्यक्ति से बजट और भुगतान की शर्त पहले पूछें।"),("हर ऑर्डर अलग निकले","पहला ग्राहक समूह छोटा रखें और एक जैसे काम पर ध्यान दें।")], "growth":["पहले एक काम में अच्छा बनें, फिर उसी ग्राहक के दूसरे काम के लिए रोबोट जोड़ें।","मरम्मत और नियमित सेवा से दोबारा कमाई बनाएं।"]},
            "machine": {"customer":"छोटी फैक्ट्रियां, वर्कशॉप या दुकानें जिन्हें कोई खास काम करने की मशीन चाहिए।", "first":"ऐसी पहली मशीन या अटैचमेंट जो एक काम को आज के तरीके से तेज़, सस्ता या ज्यादा समान करे।", "resources":[("समस्या और नाप का विवरण","मशीन को क्या करना है यह साफ़ करने के लिए","खरीद से पहले","ग्राहक बातचीत और नाप लेने का समय"),("CAD डिज़ाइन वाला कंप्यूटर/डिज़ाइनर","मशीन का नक्शा और पार्ट्स बनाने के लिए","पहला नमूना","शुरू में डिज़ाइन बाहर से करवाने का भाव लें"),("मोटर, धातु, नियंत्रण और सुरक्षा पार्ट्स","मशीन चलाने के लिए","डिज़ाइन तय होने पर","पहले नमूने के लिए लिखित सप्लायर भाव लें"),("मशीनिंग/वेल्डिंग वर्कशॉप","पार्ट काटने और जोड़ने के लिए","पहला नमूना","पहले बाहर से बनवाएं; अपनी मशीन बाद में खरीदें")], "roadmap":[("ज़रूरत समझें","मशीन किस एक काम को करेगी यह तय करें",["5–10 संभावित खरीदार से बात करें","मौजूदा तरीका देखकर समय, खराबी और लागत लिखें","काम, भार, गति और जगह की जरूरत नोट करें"],"कम से कम 3 संभावित खरीदार डिज़ाइन देखने को तैयार हों"),("डिज़ाइन और भाव","बनाने से पहले लागत और सुरक्षा की जाँच करें",["सरल चित्र या CAD डिज़ाइन बनाएं","खरीदे जाने वाले और बाहर बनने वाले पार्ट अलग करें","दो-तीन वर्कशॉप से भाव और समय पूछें"],"एक पन्ने पर डिज़ाइन, लागत, समय और सुरक्षा सवाल हों"),("नमूना बनाएं","पहली मशीन से सिर्फ़ मुख्य काम जाँचें",["मॉड्यूल/अटैचमेंट बनाकर देखें","धीरे और नियंत्रित स्थिति में चलाएं","परेशानी और खराबी की सूची बनाएं"],"मशीन बार-बार एक जैसा नतीजा दे"),("पायलट और सुधार","एक खरीदार के साथ नियंत्रित परीक्षण करें",["उपयोगकर्ता को चलाना और बंद करना सिखाएं","पायलट की अवधि, सेवा और जिम्मेदारी लिखित रखें","समय और खराबी के पहले/बाद के आंकड़े लें"],"खरीदार भुगतान या ऑर्डर के अगले कदम की पुष्टि करे"),("छोटा उत्पादन","मांग के हिसाब से पार्ट और सेवा बढ़ाएं",["सप्लायर और स्पेयर पार्ट का बैकअप रखें","स्थापना और मरम्मत की प्रक्रिया लिखें","पहले छोटे बैच बनाएं"],"ऑर्डर, मरम्मत और गुणवत्ता संभालने का स्थिर तरीका हो")], "money":[("पहले खर्च","डिज़ाइन और एक नमूने के पार्ट्स का खर्च लिखें; पहले मशीन खरीदना जरूरी नहीं।"),("कमाई","मशीन की कीमत के साथ स्थापना, प्रशिक्षण और मरम्मत का दाम भी जाँचें।"),("नकदी बचाएं","अग्रिम ग्राहक ऑर्डर या पायलट के बिना भारी उधार/मशीन खरीद से बचें।")], "risks":[("मशीन तय काम न करे","बनाने से पहले ग्राहक के साथ सफलता का माप लिखें।"),("पार्ट टूटे या देर से मिलें","दो सप्लायर और जरूरी स्पेयर पार्ट पहचानें।"),("सुरक्षा/स्थानीय नियम छूट जाएं","बेचने से पहले उत्पाद के लिए लागू सुरक्षा और नियम विशेषज्ञ/स्थानीय विभाग से जाँचें।")], "growth":["पहली मशीन के लिए मरम्मत और स्पेयर पार्ट सेवा दें।","ग्राहक की मांग साबित होने पर ही अगला मॉडल या अधिक उत्पादन शुरू करें।"]},
            "cafe": {"customer":"आसपास के लोग, दफ़्तर के कर्मचारी, विद्यार्थी या रास्ते से आने वाले ग्राहक — इनमें से एक समूह पहले चुनें।", "first":"छोटा मेन्यू वाला पॉप-अप, टेकअवे काउंटर या छोटा कैफ़े; पहले पूरे महंगे इंटीरियर पर खर्च न करें।", "resources":[("जगह और ग्राहक की जाँच","किस समय कितने लोग आते हैं जानने के लिए","किराया तय करने से पहले","एक हफ्ते पैदल गिनती और ग्राहक बातचीत"),("छोटा मेन्यू और रेसिपी","कम चीज़ें अच्छी और एक जैसी बनाने के लिए","पहले परीक्षण से","सामग्री की हर प्लेट की लागत जोड़ें"),("कॉफी मशीन/ग्राइंडर या चुने मेन्यू के उपकरण","खाना/पेय बनाने के लिए","मेन्यू तय होने पर","नई मशीन लेने से पहले किराया/इस्तेमाल किया उपकरण तुलना करें"),("फ्रिज, पानी, सफाई और स्टोरेज","खाना सुरक्षित और काम की जगह साफ़ रखने के लिए","खोलने से पहले","जगह और मेन्यू के हिसाब से सप्लायर भाव लें"),("स्थानीय अनुमति और बिलिंग व्यवस्था","कानून के अनुसार दुकान चलाने के लिए","किराया/निर्माण से पहले","अपने शहर के विभाग से लागू नियम लिखित में जाँचें")], "roadmap":[("ग्राहक और जगह चुनें","पहले किसे खाना/कॉफी बेचेंगे यह तय करें",["10–15 संभावित ग्राहकों से पसंद और कीमत पूछें","सुबह, दोपहर और शाम पैदल आने वालों की गिनती करें","तीन जगहों का किराया और बिजली/पानी खर्च तुलना करें"],"एक ग्राहक समूह, एक जगह का विकल्प और छोटा मेन्यू तय हो"),("मेन्यू और असली लागत","हर चीज़ पर कितना खर्च आता है जानें",["5–8 आइटम से शुरू करें","हर आइटम की सामग्री और पैकिंग लागत लिखें","दो हफ्ते पॉप-अप/ऑर्डर से स्वाद और मांग जाँचें"],"लोग दोबारा खरीदें और हर आइटम पर खर्च/बिक्री मूल्य पता हो"),("मासिक हिसाब","किराया भरने के लिए कितनी बिक्री चाहिए निकालें",["किराया, वेतन, बिजली और इंटरनेट जोड़ें","हर प्लेट/कप की लागत घटाकर बचे पैसे देखें","दिन के हिसाब से जरूरी ऑर्डर संख्या निकालें"],"खुलने से पहले अनुमानित बिक्री का रास्ता दिखे"),("छोटा सेटअप खोलें","ग्राहकों से सीखते हुए शुरू करें",["जरूरी उपकरण ही लें","स्थानीय विभाग से अनुमतियां और सुरक्षा जाँचें","सफाई, स्टॉक और रोज़ के पैसे का रिकॉर्ड रखें"],"दैनिक काम, साफ-सफाई और बिलिंग की चेकलिस्ट चले"),("ग्राहक वापस लाएं","जो बिके उसी में सुधार करें",["सबसे लोकप्रिय आइटम और शांत समय पहचानें","आसपास दफ़्तर/समुदाय से ऑर्डर लें","फीडबैक से मेन्यू और समय बदलें"],"बार-बार आने वाले ग्राहक और खर्च के बाद सकारात्मक नकदी दिखे")], "money":[("शुरुआती खर्च","जगह का जमा/किराया, छोटा बदलाव, उपकरण, शुरुआती सामान और साइनबोर्ड अलग-अलग लिखें।"),("मासिक खर्च","किराया, वेतन, बिजली, सामग्री, पैकिंग और खराब/बचे खाने का खर्च जोड़ें।"),("कमाई जाँचें","हर आइटम का बिक्री मूल्य घटा कर सामग्री/पैकिंग लागत देखें; पूरे महीने के तय खर्च भी निकालें।")], "risks":[("जगह पर ग्राहक कम आएं","लंबा किराया साइन करने से पहले अलग-अलग समय में पैदल गिनती करें।"),("बहुत सामान खराब हो","छोटा मेन्यू और कम स्टॉक रखें; रोज़ की बिक्री लिखें।"),("अनुमति या सफाई की गलती","खोलने से पहले स्थानीय food-safety और दुकान नियम की पुष्टि करें।"),("महीने का खर्च बिक्री से ज्यादा हो","लंबे किराये और बड़े स्टाफ से पहले पॉप-अप/टेकअवे परीक्षण करें।")], "growth":["लोकप्रिय चीज़ें रखें और आसपास घर/दफ़्तर तक ऑर्डर बढ़ाएं।","मांग स्थिर होने के बाद सीटें, समय या दूसरी जगह जोड़ें।"]},
            "general": {"customer":"आपके लक्ष्य में बताए गए ग्राहक; शुरुआत में एक छोटा समूह चुनें।", "first":"आपके विचार का सबसे छोटा रूप जिसे असली ग्राहक इस्तेमाल करके प्रतिक्रिया या भुगतान दें।", "resources":[("ग्राहक बातचीत","समस्या सच में है या नहीं जानने के लिए","पहले","आपका समय और सवालों की सूची"),("पहला नमूना","सबसे जरूरी काम दिखाने के लिए","ग्राहक से बात के बाद","कम लागत वाले साधन; बड़ी खरीद अभी नहीं"),("लागत और सप्लायर भाव","कुल खर्च का अंदाज़ा लगाने के लिए","खरीदने से पहले","तीन भाव लें"),("बिलिंग/अनुमतियां","नियम और पैसे का हिसाब रखने के लिए","शुरू करने से पहले","स्थानीय विशेषज्ञ या विभाग से जाँचें")], "roadmap":[("समस्या साफ़ करें","किसकी कौन सी परेशानी हल होगी",["10 संभावित ग्राहकों से बात करें","अभी वे कैसे काम चलाते हैं लिखें","एक ग्राहक समूह चुनें"],"तीन लोग समस्या के लिए समय/पैसा लगाने को तैयार हों"),("छोटा हल बनाएं","कम खर्च में पहला संस्करण तैयार करें",["2–3 जरूरी काम चुनें","खाका या नमूना बनाएं","ग्राहकों के साथ इस्तेमाल जाँचें"],"ग्राहक काम पूरा कर पाएं और प्रतिक्रिया दें"),("कीमत जाँचें","जानें कि कमाई खर्च से अधिक हो सकती है",["प्रस्तावित कीमत पर ग्राहक से सीधा पूछें","प्रति बिक्री खर्च लिखें","एक छोटा भुगतान वाला परीक्षण चलाएं"],"कम से कम एक ग्राहक पैसा देने या अगला कदम लिखने को तैयार हो"),("सुधारें और शुरू करें","जो सीखें उसके हिसाब से सीमित शुरुआत करें",["परेशानी सुधारें","सप्लायर और समय तय करें","साप्ताहिक बिक्री और खर्च देखें"],"काम दोहराने योग्य हो और खर्च/कमाई दिखाई दे")], "money":[("पहले खर्च","किराया, सामान, उपकरण, मजदूरी और अनुमति अलग-अलग लिखें।"),("मासिक खर्च","हर महीने होने वाले खर्च जोड़कर जरूरी बिक्री निकालें।"),("बड़ा निवेश","पहले छोटा भुगतान वाला परीक्षण करें; उसके बाद ही लंबी प्रतिबद्धता लें।")], "risks":[("ग्राहक इसे न चाहें","बड़ी खरीद से पहले असली ग्राहकों के साथ छोटा परीक्षण करें।"),("खर्च बढ़ जाए","हर सप्लायर से भाव लेकर 15–20% आकस्मिक गुंजाइश रखें।"),("स्थानीय नियम अस्पष्ट हों","लॉन्च से पहले स्थानीय विभाग/विशेषज्ञ से लिखित पुष्टि लें।")], "growth":["एक ग्राहक समूह में दोहराए जाने वाला तरीका बनाएं।","फिर रेफ़रल, साझेदारी या दूसरे इलाके से बढ़ें।"]}
        }
        p=plans[kind]
        labels={"summary":f"{goal} के लिए आसान शुरुआत", "intro":common["what"], "cost_note":common["note"], "first3":["आज एक पन्ने पर ग्राहक, उनकी समस्या और आपका हल लिखें।","इस हफ्ते 5–10 संभावित ग्राहकों से बात करें।","पहली बड़ी खरीद से पहले नमूना और सप्लायर भाव लें।"]}
    else:
        common = {"what":"In simple terms: start with a small test or sample. Talk to potential buyers to learn whether they want it and will pay. Decide on expensive machines, a factory or a long lease later.", "note":"These are planning guides, not quotes. Costs change with city, size, capacity, materials and what you outsource. Get at least three written supplier quotes before buying. Licences and safety rules depend on your location and product; check with the local authority."}
        plans = {
            "robotics": {"customer":"Factories, warehouses or farms that need one repeated task done faster or more safely.", "first":"One small robot that performs one job, such as picking, inspection or following a fixed path.", "resources":[("Laptop and design software","Draw the robot and its moving parts","Start here","Use an existing laptop first; check professional software prices locally"),("Controller, motors, sensors and wiring","Make the robot move and sense its surroundings","First prototype","Small prototype parts may cost roughly ₹25,000–₹2 lakh in India; design changes this a lot"),("3D printer or parts workshop","Make the body and brackets","Outsource at first","Get a per-part quote before buying a printer or machine"),("Safety test setup","Check stopping, collisions and loads","Before a customer pilot","Ask a qualified specialist for a safety review quote")], "roadmap":[("Choose one job","Pick a real task that wastes customer time or money",["Ask 10 potential buyers which task repeats often","Write how they do it today and what it costs them","Choose one task and one type of buyer"],"At least 3 buyers agree to review a sample or discuss a pilot"),("Design on paper","Keep the first design small and testable",["Draw the robot size and movement","Set a simple load, speed or distance target","List parts that a local workshop can make"],"Parts, rough cost and test method fit on one page"),("Build a prototype","Make one sample to test one job",["Start with ready-made low-cost parts","Outsource the frame or brackets","Test repeatedly in a controlled, safe area"],"It completes the chosen task repeatedly and you can explain its errors"),("Run a safe pilot","Test with one buyer under agreed limits",["Add a clear stop method and safety checks","Agree the pilot period and responsibilities in writing","Record time, faults and support needed"],"The buyer confirms the value and a paid next step"),("Sell and improve","Increase production only after demand is proven",["Set up spare parts and repairs","Price setup, training and service separately","Use buyer feedback to improve the next version"],"You can repeat an order and handle service")], "money":[("Prototype spend","Budget for parts, design and outsourced fabrication; buy a few parts first."),("Ways to earn","Test separate prices for the robot, installation, training and repairs."),("Big investment","Rent a workshop or production line only when pilots and orders show likely demand.")], "risks":[("The robot fails or is unsafe","Test with low speed and load first; get a qualified safety review."),("Buyers will not pay","Ask the factory decision-maker about budget and payment before building more."),("Every order is different","Start with one type of buyer and one repeatable job.")], "growth":["Become reliable at one task, then add another task for the same buyers.","Build recurring income through repair and maintenance service."]},
            "machine": {"customer":"Small factories, workshops or shops that need a machine for one particular job.", "first":"A machine or attachment that makes one task faster, cheaper or more consistent than today.", "resources":[("Job requirements and measurements","Make clear what the machine must do","Before buying anything","Time to visit and talk with buyers"),("CAD design or designer","Draw the machine and its parts","First sample","Get an outside design quote before hiring"),("Motor, metal, controls and safety parts","Make the machine work","After the design is agreed","Get written supplier prices for the first sample"),("Machining or welding workshop","Cut and join parts","First sample","Outsource first; buy your own production machine later")], "roadmap":[("Understand the job","Choose the one task the machine will handle",["Talk with 5–10 possible buyers","Watch the current method and note time, faults and cost","Write load, speed and space needs"],"At least 3 buyers agree to review a design"),("Design and get quotes","Check cost and safety before building",["Make a simple drawing or CAD design","Separate bought parts from workshop-made parts","Ask 2–3 shops for price and lead time"],"One page lists design, cost, timing and safety questions"),("Make a sample","Test the main job with the first machine",["Build a simple module or attachment","Run it slowly in a controlled setup","Write down faults and changes"],"It gives the same result repeatedly"),("Pilot and improve","Run a controlled test with one buyer",["Show the user how to operate and stop it","Write the pilot period, service and responsibilities","Measure time and faults before and after"],"The buyer agrees to a paid next step or order"),("Start small production","Increase parts and service to match demand",["Keep backup suppliers and spare parts","Write installation and repair steps","Make a small batch first"],"You can handle orders, repairs and quality consistently")], "money":[("First spend","Write the design and sample-part cost; you may not need to buy a machine first."),("Ways to earn","Test a price for the machine, installation, training and maintenance."),("Protect cash","Avoid large loans or equipment purchases until a buyer agrees to a pilot or order.")], "risks":[("Machine does not do the job","Agree on a success measure with the buyer before building."),("Parts break or arrive late","Identify backup suppliers and critical spare parts."),("Safety or local rules are missed","Check product safety rules with a qualified expert before selling.")], "growth":["Offer repairs and spare parts for the first machines.","Build the next model or expand production only after orders support it."]},
            "cafe": {"customer":"Nearby residents, office workers, students or passers-by. Choose one group first.", "first":"A small menu pop-up, takeaway counter or compact cafe. Do not start with an expensive full interior.", "resources":[("Location and customer check","Find out who passes by and when","Before signing a lease","Count foot traffic for a week and talk to buyers"),("Small menu and recipes","Make a few items well and consistently","Before a test sale","Calculate ingredient cost for each item"),("Coffee machine/grinder or menu-specific equipment","Prepare the food or drinks","After choosing the menu","Compare rental, used and new equipment prices"),("Fridge, water, cleaning and storage","Keep food safe and the work area clean","Before opening","Ask suppliers for prices based on your menu"),("Local permits and billing","Open the shop according to local rules","Before lease/build-out","Ask local authorities which rules apply")], "roadmap":[("Choose buyer and location","Decide who will buy from you first",["Ask 10–15 likely customers what they like and what they pay","Count passers-by in morning, afternoon and evening","Compare rent and water/electricity at three locations"],"You have one target group, a location shortlist and a small menu"),("Test menu and costs","Find what each item really costs",["Start with 5–8 items","Write ingredient and packaging cost for every item","Run a pop-up or pre-order test for two weeks"],"People buy again and you know each item's cost and selling price"),("Work out monthly sales","Estimate the sales needed to pay the bills",["Add rent, wages, power and internet","For each item, subtract ingredients and packaging","Estimate the number of orders needed each day"],"You can explain how expected daily sales cover monthly costs"),("Open a small setup","Start small and learn from real customers",["Buy only equipment the tested menu needs","Confirm local permits and safety checks","Keep daily cleaning, stock and cash records"],"Daily work, hygiene and billing checklists are in use"),("Bring people back","Improve what customers already like",["Find popular items and quiet hours","Try nearby office or community orders","Adjust menu and opening hours from feedback"],"Repeat customers and cash left after bills are visible")], "money":[("Opening costs","List rent deposit, rent, small fit-out, equipment, first stock and sign separately."),("Monthly costs","Add rent, wages, power, ingredients, packaging and wasted food."),("Check earnings","Subtract ingredient and packaging cost from each item's price, then cover fixed monthly bills.")], "risks":[("Too few customers at the location","Count foot traffic at different times before a long lease."),("Food goes to waste","Keep the menu and first stock small; record daily sales."),("Permit or hygiene mistake","Check local food-safety and shop rules before opening."),("Bills exceed sales","Test a pop-up or takeaway counter before a large fit-out or staff team.")], "growth":["Keep popular items and add nearby home or office orders.","Add seats, hours or another location only after demand stays steady."]},
            "general": {"customer":"The customers in your goal. Choose one small group first.", "first":"The smallest version of your idea that real buyers can try and respond to or pay for.", "resources":[("Customer conversations","Check that the problem is real","First","Your time and a short question list"),("First sample","Show the most important job","After talking to buyers","Low-cost tools; avoid big purchases for now"),("Cost and supplier quotes","Estimate what the first version may cost","Before buying","Get three quotes"),("Billing and local rules","Track money and operate legally","Before launching","Check with a local specialist or authority")], "roadmap":[("Make the problem clear","Decide whose problem you will solve",["Talk to 10 possible buyers","Write how they handle it today","Choose one type of customer"],"Three people say the problem is important enough to spend time or money on"),("Build a small solution","Make the first version cheaply",["Choose 2–3 must-have jobs","Make a sketch or sample","Let customers try it"],"Customers can complete the job and give feedback"),("Check the price","See if income can cover the cost",["Ask buyers directly about your proposed price","Write down cost per sale","Run one small paid trial"],"At least one buyer is ready to pay or agree to the next step"),("Improve and start","Begin in a limited way using what you learned",["Fix the biggest issue","Confirm supplier and timing","Review sales and spending each week"],"You can repeat the work and track cost and income")], "money":[("First spend","List rent, supplies, equipment, labour and permits separately."),("Monthly bills","Add recurring expenses and estimate required sales."),("Big investment","Run a small paid test before making long commitments.")], "risks":[("Customers do not want it","Run a small test with real buyers before a large purchase."),("Costs rise","Get quotes and keep room for unexpected costs."),("Local rules are unclear","Ask a local authority or expert before launch.")], "growth":["Make a repeatable offer for one customer group.","Then grow through referrals, partnerships or another area."]}
        }
        p=plans[kind]
        labels={"summary":f"A practical first plan for: {goal}", "intro":common["what"], "cost_note":common["note"], "first3":["Write your customer, their problem and your solution on one page today.","Talk to 5–10 possible customers this week.","Get a sample and supplier quotes before your first major purchase."]}
    roadmap_items=[{"stage":s,"goal":g,"actions":a,"done_when":d} for s,g,a,d in p["roadmap"]]
    resources=[{"name":n,"purpose":why,"when_to_buy":when,"cost_estimate":cost} for n,why,when,cost in p["resources"]]
    money=[{"item":x,"explanation":y} for x,y in p["money"]]
    risks=[{"risk":x,"reduce_it":y} for x,y in p["risks"]]
    result={"title":goal,"summary":labels["summary"],"what_this_means":labels["intro"],"customer":p["customer"],"first_version":p["first"],"resources":resources,"roadmap":roadmap_items,"money_plan":money,"risks":risks,"growth":p["growth"],"first_3_actions":labels["first3"],"images":BLUEPRINT_IMAGES[kind],"image_note":image_note[lang],"business_type":kind,"language":lang,"mode":{"en":"Step-by-step starter blueprint","hi":"आपके काम का आसान रोडमैप","hinglish":"Aapke goal ka simple roadmap"}[lang],"note":common["note"]}
    if lang == "hinglish":
        def romanize_tree(value):
            if isinstance(value, str): return romanize_hinglish(value)
            if isinstance(value, list): return [romanize_tree(item) for item in value]
            if isinstance(value, dict): return {key:romanize_tree(item) for key,item in value.items()}
            return value
        result=romanize_tree(result)
        result["language"]="hinglish"
        result["business_type"]=kind
    return jsonify(result)

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)), debug=False)
