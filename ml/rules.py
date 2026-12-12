"""Transparent rule engine. Gives the plain-English reasons shown in the UI and a rule score (0-100)."""

FEE_WORDS = [
    "registration fee", "security deposit", "refundable", "upi", "pay ₹", "deposit ₹",
    "training fee", "kit charge", "processing fee", "laptop insurance", "verification fee",
    "activation fee", "pay rs", "send money", "bank account number", "advance payment",
]
URGENCY_WORDS = [
    "urgent hiring", "no interview", "immediate joining", "earn ₹", "part-time data entry",
    "typing", "100% guaranteed", "guaranteed job", "limited seats", "work from home using only your mobile",
    "without interview", "no experience required", "no experience needed",
]
UNVERIFIED_CHANNELS = ["@gmail.com", "@yahoo.com", "@outlook.com", "@hotmail.com", "whatsapp", "telegram"]
SAFE_WORDS = [
    "never charge any fee", "we do not charge", "technical interview", "microsoft teams",
    "@infosys.com", "@tcs.com", "@wipro.com", "@accenture.com", "official careers", "careers page",
]

BASE_SCORE = 18


def run_rules(raw_text: str) -> dict:
    lower = (raw_text or "").lower()
    score = BASE_SCORE
    reasons, red, green = [], [], []

    fee = [w for w in FEE_WORDS if w in lower]
    if fee:
        score += 38
        red += fee
        reasons.append({
            "type": "danger",
            "title": "Asks for Upfront Payment / Deposit",
            "desc": f"Mentions payment terms ({', '.join(fee[:2])}). Legitimate companies never charge candidates to get hired.",
        })

    urgency = [w for w in URGENCY_WORDS if w in lower]
    if urgency:
        score += 24
        red += urgency
        reasons.append({
            "type": "danger",
            "title": "Unrealistic Salary & No-Interview Promise",
            "desc": f"Uses high-pressure bait phrases ({', '.join(urgency[:2])}) typical of work-from-home scams.",
        })

    channels = [w for w in UNVERIFIED_CHANNELS if w in lower]
    if channels:
        score += 18
        red += channels
        reasons.append({
            "type": "warning",
            "title": "Informal Recruiter Contact Channel",
            "desc": f"Uses {' / '.join(channels)} instead of an official corporate HR email domain.",
        })

    safe = [w for w in SAFE_WORDS if w in lower]
    if safe:
        score -= 30
        green += safe
        reasons.append({
            "type": "safe",
            "title": "Verified Corporate Hiring Process",
            "desc": f"Includes structured interview scheduling and an official anti-fraud disclaimer ({', '.join(safe[:2])}).",
        })

    return {
        "score": max(0, min(100, score)),
        "reasons": reasons,
        "red_keywords": list(dict.fromkeys(red)),
        "green_keywords": list(dict.fromkeys(green)),
    }
