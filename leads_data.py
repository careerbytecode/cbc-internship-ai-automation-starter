"""Practice business of the AI Automation & Integration Engineer internship (CareerByteCode). Plain Python 3, offline.
Every set (1-20) is a business that gets leads from many places (website form, Instagram, a partner, ads). Each lead
arrives as a webhook: a JSON body plus an X-Signature header. You build the flow a tool like n8n or Zapier would run:
webhook in -> check -> clean -> score -> route -> AI draft -> CRM -> log. crm() is the business's CRM API (it fails
sometimes, like real ones), catalog() its courses and prices, llm() an offline stand-in for a model (set LLM_API_URL,
LLM_API_KEY and LLM_MODEL to use a real OpenAI-compatible one)."""
import hashlib, hmac, json, os, random, urllib.request

BIZ = ["Bright Minds Academy", "Skyline Driving School", "FitLife Studio", "CodeNest Classes", "Lingua Language Centre",
       "Pixel Design School", "Harmony Music Academy", "Ace Tuition Point", "Glow Beauty Academy", "Chef Craft Institute",
       "Urban Dance Hub", "Smart Abacus Centre", "Pro Photo Workshop", "Yoga Roots", "Finance First Classes",
       "Robo Kids Lab", "Spoken English Hub", "Art Easel Studio", "Career Leap Coaching", "Green Thumb Garden School"]
CITIES = ["Chennai", "Madurai", "Bengaluru", "Coimbatore", "Pune", "Hyderabad", "Kochi", "Mumbai", "Delhi", "Jaipur",
          "Lucknow", "Kolkata", "Ahmedabad", "Mysuru", "Trichy", "Chandigarh", "Indore", "Goa", "Vizag", "Puducherry"]
SOURCES = ["website", "instagram", "partner", "google ads", "walk-in"]
OWNERS = ["Sales 1", "Sales 2", "Sales 3"]
NAMES = ["Asha", "Ravi", "Meena", "Arun", "Divya", "Karthik", "Priya", "Vikram", "Lakshmi", "Suresh", "Nisha", "Gopal"]


def shop(s):
    s = max(1, min(20, int(s)))
    return {"set": s, "biz": BIZ[s - 1], "city": CITIES[s - 1], "kind": "business that gets leads from many places"}


def secret(s):
    """The webhook secret. In a real flow it lives in an environment variable (WEBHOOK_SECRET), never in the code."""
    r = random.Random(1900 + int(s)); return "hook-" + "".join(r.choice("abcdefghjkmnpqrstuvwxyz23456789") for _ in range(16))


def catalog(s):
    """Courses and fees (whole rupees, GST included)."""
    r = random.Random(2100 + int(s)); names = ["Starter batch", "Weekend batch", "Fast track", "One-to-one"]
    return {n: r.randint(20, 120) * 100 for n in names}


def sign(s, body):
    return hmac.new(secret(s).encode(), body.encode(), hashlib.sha256).hexdigest()


def events(s):
    """42 webhook deliveries (38 leads + 4 repeats): (headers, body text). Like real life: field names differ by source, phones are written many
    ways, 3 bodies are not valid JSON, 3 have a forged signature, and 4 deliveries are repeats of an earlier event id."""
    r = random.Random(3300 + int(s)); cat = sorted(catalog(s)); out = []
    for k in range(1, 39):
        src = r.choice(SOURCES); name = r.choice(NAMES); ph = "9" + "".join(str(r.randint(0, 9)) for _ in range(9))
        phone = r.choice([ph, "+91" + ph, "+91 " + ph[:5] + " " + ph[5:], "0" + ph, ph[:3] + "-" + ph[3:6] + "-" + ph[6:]])
        d = {"event_id": f"ev-{s:02d}-{k:03d}", "source": src}
        keys = {"website": ("name", "phone", "email"), "instagram": ("full_name", "mobile", "mail"), "partner": ("Name", "Phone", "Email"),
                "google ads": ("lead_name", "phone_number", "email_address"), "walk-in": ("name", "phone", "email")}[src]
        d[keys[0]] = name if r.random() < 0.7 else " " + name.upper() + " "
        d[keys[1]] = phone
        d[keys[2]] = (f"{name.lower()}{r.randint(1, 99)}@mail.example" if r.random() < 0.85 else "")
        d["course"] = r.choice(cat); d["budget"] = r.choice([0, 2000, 5000, 9000, 15000]); d["start"] = r.choice(["this week", "this month", "later", "not sure"])
        out.append(json.dumps(d))
    for k in r.sample(range(len(out)), 3):
        out[k] = out[k][:-12]                       # cut off: not valid JSON
    ev = []
    for i, body in enumerate(out):
        sig = sign(s, body)
        if i in (5, 17, 29):
            sig = "0" * 64                          # forged
        ev.append(({"Content-Type": "application/json", "X-Signature": sig}, body))
    for k in r.sample(range(len(ev)), 4):
        ev.insert(r.randint(k + 1, len(ev)), ev[k])  # the sender retried: same event again
    return ev


_N = {}


def crm(s, lead):
    """The CRM API: returns (status_code, json). 201 = created, 500 = their server failed (every 5th call), 429 = slow down
    (every 9th call). A lead without a phone gets 422."""
    n = _N[s] = _N.get(s, 0) + 1
    if n % 9 == 0:
        return 429, {"error": "slow down"}
    if n % 5 == 0:
        return 500, {"error": "server error"}
    if not lead.get("phone"):
        return 422, {"error": "phone required"}
    return 201, {"id": "crm-" + hashlib.sha1(lead["phone"].encode()).hexdigest()[:8]}


def llm(system, user):
    """Offline stand-in for a model: a short reply built from the FACTS lines of the user text."""
    if os.environ.get("LLM_API_KEY") and os.environ.get("LLM_API_URL"):
        body = {"model": os.environ.get("LLM_MODEL", ""), "max_tokens": 150, "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}]}
        req = urllib.request.Request(os.environ["LLM_API_URL"], json.dumps(body).encode(), {"Content-Type": "application/json", "Authorization": "Bearer " + os.environ["LLM_API_KEY"]})
        return json.load(urllib.request.urlopen(req, timeout=30))["choices"][0]["message"]["content"].strip()
    f = dict(l[2:].split(": ", 1) for l in user.splitlines() if l.startswith("- ") and ": " in l)
    if "name" not in f:
        return "Hello! Thank you for your interest. Our team will call you soon."
    fee = f" The fee is Rs {f['fee']}." if "fee" in f else ""
    return f"Hi {f['name']}, thank you for asking about our {f.get('course', 'courses')} at {f.get('business', 'our centre')}.{fee} We will call you {f.get('when', 'soon')}."
