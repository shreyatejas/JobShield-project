"""
Generate data/scam_cases.csv - the demo "reported scam cases" that seed the dashboard database.

These records are ILLUSTRATIVE sample data (not real victim reports). They are built so the dashboard
shows consistent totals: 85 cases, 23 cities, Rs 12,75,000 lost, 65 cases with a payment demand.

Usage:  python scripts/generate_seed_cases.py
"""
import random
from datetime import date, timedelta
from pathlib import Path

import pandas as pd

OUT = Path(__file__).resolve().parent.parent / "data" / "scam_cases.csv"
rng = random.Random(2026)
TODAY = date(2026, 12, 9)

TOTAL = 85
TOTAL_AMOUNT = 1_275_000
PAYMENT_CASES = 65

# 8 map cities (70 cases) + 15 other cities x 1 case = 85 cases / 23 cities
CITY_COUNTS = {"Delhi": 16, "Mumbai": 14, "Bangalore": 12, "Hyderabad": 9, "Pune": 8, "Jaipur": 5, "Chennai": 4, "Kolkata": 2}
OTHER_CITIES = ["Noida", "Gurgaon", "Lucknow", "Ahmedabad", "Chandigarh", "Indore", "Bhopal", "Nagpur",
                "Coimbatore", "Kochi", "Patna", "Surat", "Visakhapatnam", "Bhubaneswar", "Mysore"]
CITY_FAVOURITE = {"Delhi": "Data Entry Scams", "Mumbai": "Fake Job Offers", "Bangalore": "Visa & Abroad Scams",
                  "Hyderabad": "Internship Scams", "Pune": "Fake Job Offers", "Jaipur": "Call Center Scams",
                  "Chennai": "Fake Job Offers", "Kolkata": "Data Entry Scams"}

TYPE_COUNTS = {"Fake Job Offers": 37, "Data Entry Scams": 18, "Visa & Abroad Scams": 12, "Internship Scams": 10, "Call Center Scams": 8}
PLATFORM_COUNTS = {"WhatsApp": 30, "Telegram": 18, "Email": 20, "LinkedIn": 17}
VICTIM_COUNTS = {"Job Seekers": 38, "Students": 22, "Freshers": 14, "Experienced": 11}

COMPANIES = {
    "Fake Job Offers": ["TechSolve Pvt Ltd", "Apex Talent Recruiters", "NextGen Hire Solutions", "Prime Career Hub", "Trust Global Enterprises", "BrightFuture Jobs"],
    "Data Entry Scams": ["Global Data Entry", "EasyEarn Technologies", "SmartWork Solutions", "TypeFast Online Jobs", "HomeWork Data Hub"],
    "Visa & Abroad Scams": ["VisaPro Abroad", "Skyline Overseas", "Maple Leaf Consultancy", "GulfWorks Recruiters", "EuroJobs Global"],
    "Internship Scams": ["QuickHire Jobs", "InternBridge Solutions", "CareerLaunch Interns", "TopMNC Internship Hub"],
    "Call Center Scams": ["InfoCall Solutions", "VoiceLine BPO Services", "ConnectNow Telecalling", "DialStar Enterprises"],
}
REASONS = {
    "Fake Job Offers": [
        "Demanded a refundable laptop/security deposit via UPI before joining and wrote from a free @gmail.com address.",
        "Impersonated the HR team of a well-known IT company and asked for a document verification fee.",
        "Sent an offer letter without any interview and asked for a background-verification payment.",
    ],
    "Data Entry Scams": [
        "Promised high monthly pay for simple copy-paste work with no interview, then asked for a registration fee.",
        "Asked candidates to buy a 'software kit' before sending any typing work, then stopped replying.",
        "Guaranteed daily payouts for form filling and demanded a refundable ID-card fee on UPI.",
    ],
    "Visa & Abroad Scams": [
        "Offered a guaranteed work permit without any language test and demanded a processing fee into a personal account.",
        "Promised an overseas job with free accommodation but asked for an advance visa-processing payment.",
        "Shared a fake embassy appointment letter and demanded money to 'fast-track' the visa.",
    ],
    "Internship Scams": [
        "Sent bulk DMs offering MNC internship certificates in exchange for a training-kit charge.",
        "Promised a paid internship but required a registration fee and a paid 'mandatory' course first.",
        "Offered a certificate within 7 days after paying an enrollment fee; no real work was assigned.",
    ],
    "Call Center Scams": [
        "Redirected applicants to a Telegram channel and requested money for ID card and portal activation.",
        "Advertised high-salary telecaller jobs and asked for a joining fee before sharing any joining details.",
        "Offered work-from-home BPO roles and demanded a security deposit for headset and software.",
    ],
}
NO_PAY_REASONS = [
    "Collected Aadhaar/PAN copies and bank details under the pretext of 'onboarding' with no real job behind it.",
    "Redirected applicants to an unofficial chat group and pushed them to share personal documents.",
    "Posted a too-good-to-be-true offer from a look-alike domain; flagged before any payment was made.",
]

# The six cases shown in the original dashboard are kept verbatim.
FEATURED = [
    ("2026-12-05", "Pune", "TechSolve Pvt Ltd", "Fake Job Offers", "Email", "Job Seekers", 15000, 94,
     "Demanded ₹15,000 refundable laptop security deposit via UPI prior to joining and used a free @gmail.com sender address."),
    ("2026-11-18", "Delhi", "Global Data Entry", "Data Entry Scams", "WhatsApp", "Students", 4500, 91,
     "Promised ₹45,000/month for simple copy-paste work from home with no interview, then asked ₹4,500 registration fee."),
    ("2026-10-29", "Bangalore", "VisaPro Abroad", "Visa & Abroad Scams", "Email", "Job Seekers", 65000, 96,
     "Offered guaranteed Canada work permit without IELTS and demanded ₹65,000 processing fee into a personal bank account."),
    ("2026-09-12", "Hyderabad", "QuickHire Jobs", "Internship Scams", "LinkedIn", "Freshers", 3000, 88,
     "Sent bulk LinkedIn DMs offering MNC internship certificates in exchange for a ₹3,000 training kit charge."),
    ("2026-08-05", "Jaipur", "InfoCall Solutions", "Call Center Scams", "Telegram", "Job Seekers", 2500, 85,
     "Redirected applicants to a Telegram channel and requested ₹2,500 for ID card & portal activation."),
    ("2026-07-22", "Mumbai", "Apex Talent Recruiters", "Fake Job Offers", "WhatsApp", "Experienced", 12000, 92,
     "Impersonated a well-known IT company HR and demanded ₹12,000 document verification fee."),
]


def take(pool: dict, key=None):
    """Remove one item from a counter-dict pool (preferred key if available, else random available)."""
    if key is not None and pool.get(key, 0) > 0:
        pool[key] -= 1
        return key
    choices = [k for k, v in pool.items() if v > 0]
    k = rng.choice(choices)
    pool[k] -= 1
    return k


def main():
    types, platforms, victims = dict(TYPE_COUNTS), dict(PLATFORM_COUNTS), dict(VICTIM_COUNTS)
    city_left = dict(CITY_COUNTS)
    for c in OTHER_CITIES:
        city_left[c] = 1

    rows = []
    # 1) featured cases first (consume their slots)
    for d, city, comp, typ, plat, vic, amt, risk, why in FEATURED:
        types[typ] -= 1; platforms[plat] -= 1; victims[vic] -= 1; city_left[city] -= 1
        rows.append(dict(report_date=d, city=city, company=comp, scam_type=typ, platform=plat,
                         victim_type=vic, amount_lost=amt, risk_score=risk, reason=why))

    # 2) the rest
    n_rest = TOTAL - len(FEATURED)
    pay_left = PAYMENT_CASES - len(FEATURED)
    payers = [True] * pay_left + [False] * (n_rest - pay_left)
    rng.shuffle(payers)

    slots = [c for c, n in city_left.items() for _ in range(n)]
    rng.shuffle(slots)
    # give each big city its favourite scam type first so the map tooltip ("top scam") looks sensible
    by_city = {}
    for c in slots:
        by_city.setdefault(c, []).append(c)
    ordered = []
    for c, lst in by_city.items():
        for i, _ in enumerate(lst):
            ordered.append((c, i))
    rng.shuffle(ordered)

    month_weights = {1: 4, 2: 5, 3: 5, 4: 6, 5: 8, 6: 8, 7: 9, 8: 10, 9: 9, 10: 8, 11: 7, 12: 3}
    months = list(month_weights)
    weights = list(month_weights.values())

    for (city, idx), pays in zip(ordered, payers):
        fav = CITY_FAVOURITE.get(city)
        use_fav = fav if (fav and rng.random() < 0.65) else None
        typ = take(types, use_fav)
        plat = take(platforms)
        vic = take(victims)
        m = rng.choices(months, weights)[0]
        last_day = 9 if m == 12 else 28
        d = date(2026, m, rng.randint(1, last_day))
        rows.append(dict(
            report_date=d.isoformat(), city=city, company=rng.choice(COMPANIES[typ]), scam_type=typ,
            platform=plat, victim_type=vic, amount_lost=0 if not pays else -1,
            risk_score=rng.randint(80, 97) if pays else rng.randint(62, 84),
            reason=rng.choice(REASONS[typ]) if pays else rng.choice(NO_PAY_REASONS),
        ))

    # 3) amounts: make the payment cases sum to exactly TOTAL_AMOUNT
    featured_sum = sum(f[6] for f in FEATURED)
    target = TOTAL_AMOUNT - featured_sum
    idxs = [i for i, r in enumerate(rows) if r["amount_lost"] == -1]
    amts = [rng.choice(range(1500, 45001, 500)) for _ in idxs]
    diff = target - sum(amts)
    while diff != 0:
        j = rng.randrange(len(amts))
        step = 500 if diff > 0 else -500
        if 1000 <= amts[j] + step <= 60000:
            amts[j] += step
            diff -= step
    for i, a in zip(idxs, amts):
        rows[i]["amount_lost"] = a

    df = pd.DataFrame(rows).sort_values("report_date", ascending=False).reset_index(drop=True)
    assert len(df) == TOTAL and df.amount_lost.sum() == TOTAL_AMOUNT and (df.amount_lost > 0).sum() == PAYMENT_CASES
    assert df.city.nunique() == 23
    OUT.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT, index=False)
    print(f"Wrote {len(df)} cases, {df.city.nunique()} cities, total lost Rs {df.amount_lost.sum():,}, "
          f"{(df.amount_lost > 0).sum()} with payment -> {OUT}")


if __name__ == "__main__":
    main()
