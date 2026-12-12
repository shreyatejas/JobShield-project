"""Zero-metadata entity extraction: pull city, company, scam type, platform and fee amount out of raw text."""
import re

KNOWN_CITIES = [
    "Delhi", "Mumbai", "Bangalore", "Bengaluru", "Hyderabad", "Pune", "Jaipur", "Chennai", "Kolkata",
    "Noida", "Gurgaon", "Gurugram", "Lucknow", "Ahmedabad", "Chandigarh", "Indore", "Bhopal", "Nagpur",
    "Coimbatore", "Kochi", "Patna", "Surat", "Visakhapatnam", "Bhubaneswar", "Mysore", "Mysuru",
]
CITY_ALIASES = {"Bengaluru": "Bangalore", "Gurugram": "Gurgaon", "Mysuru": "Mysore"}

COMPANY_RE = re.compile(
    r"(?:at|by|from)\s+([A-Z][A-Za-z0-9&.\s]{2,32}"
    r"(?:Pvt Ltd|Ltd|Limited|Solutions|Hub|Technologies|Jobs|Abroad|Enterprises|Recruiters|Consultancy|Overseas))"
)
KNOWN_COMPANIES = {
    "infosys": "Infosys Limited",
    "tcs": "Tata Consultancy Services",
    "wipro": "Wipro Limited",
    "accenture": "Accenture",
}
FEE_RE = re.compile(r"(?:₹|rs\.?|inr)\s?([0-9,]{3,7})", re.IGNORECASE)
FEE_CONTEXT = ("fee", "deposit", "pay ", "charge", "refundable", "upi", "insurance", "kit", "send ₹", "payment")


def extract_entities(text: str) -> dict:
    lower = text.lower()

    city = "Delhi"  # default shown when nothing is found
    for c in KNOWN_CITIES:
        if c.lower() in lower:
            city = CITY_ALIASES.get(c, c)
            break

    company = "Unverified Recruiter"
    m = COMPANY_RE.search(text)
    if m:
        company = m.group(1).strip()
    else:
        for key, name in KNOWN_COMPANIES.items():
            if re.search(rf"\b{key}\b", lower):
                company = name
                break

    scam_type = "Fake Job Offers"
    if any(k in lower for k in ("data entry", "typing", "form filling")):
        scam_type = "Data Entry Scams"
    elif any(k in lower for k in ("visa", "abroad", "canada", "work permit", "dubai")):
        scam_type = "Visa & Abroad Scams"
    elif "intern" in lower:
        scam_type = "Internship Scams"
    elif any(k in lower for k in ("call center", "bpo", "telecaller")):
        scam_type = "Call Center Scams"

    platform = "Email"
    if "whatsapp" in lower:
        platform = "WhatsApp"
    elif "telegram" in lower:
        platform = "Telegram"
    elif "linkedin" in lower:
        platform = "LinkedIn"

    amount = 3500  # fallback estimate when no usable figure is found
    candidates = []  # (is_near_fee_word, value)
    for m in FEE_RE.finditer(text):
        try:
            value = int(m.group(1).replace(",", ""))
        except ValueError:
            continue
        if not 500 <= value <= 200000:
            continue
        window = lower[max(0, m.start() - 45): m.end() + 35]
        near_fee = any(w in window for w in FEE_CONTEXT)
        before = lower[max(0, m.start() - 25): m.start()]
        after = lower[m.end(): m.end() + 22]
        near_salary = any(w in before for w in ("earn", "salary", "ctc", "to ")) or any(
            w in after for w in ("per month", "/month", "lpa", "per day", "monthly"))
        candidates.append((near_fee and not near_salary, near_fee, value))
    if candidates:
        # best: fee context without salary context, then any fee context, else the first amount
        candidates.sort(key=lambda c: (c[0], c[1]), reverse=True)
        amount = candidates[0][2]

    return {"city": city, "company": company, "scam_type": scam_type, "platform": platform, "amount": amount}
