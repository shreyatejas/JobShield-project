"""
Generate a SYNTHETIC labelled dataset of fake vs genuine job messages (India-flavoured).

Output: data/fake_job_postings.csv   columns: text,label   (1 = fake / scam, 0 = genuine)

This is template-based data so the project runs out of the box. For a real evaluation, replace the CSV with a
real dataset (e.g. the public EMSCAD "Fake Job Postings" dataset from Kaggle) - train_model.py understands both formats.

Usage:  python scripts/generate_training_data.py [--n 3000] [--seed 42]
"""
import argparse
import random
from pathlib import Path

import pandas as pd

OUT = Path(__file__).resolve().parent.parent / "data" / "fake_job_postings.csv"

CITIES = ["Delhi", "Mumbai", "Bangalore", "Hyderabad", "Pune", "Chennai", "Kolkata", "Jaipur", "Noida", "Gurgaon", "Lucknow", "Indore"]

# ------------------------------------------------------------------ FAKE building blocks
F_COMPANIES = [
    "Global Data Entry Hub", "QuickHire Solutions", "TechSolve Pvt Ltd", "VisaPro Abroad", "Apex Talent Recruiters",
    "InfoCall Solutions", "EasyEarn Technologies", "DreamJob Consultancy", "Trust Global Enterprises",
    "Prime Career Hub", "SmartWork Solutions", "Skyline Overseas", "BrightFuture Jobs", "NextGen Hire Solutions",
]
F_ROLES = [
    "Data Entry Operator", "Part-Time Typist", "Form Filling Executive", "Work From Home Executive",
    "Customer Support Associate", "Back Office Executive", "Content Uploader", "Ad Posting Executive",
    "Telecaller", "Call Center Executive", "Marketing Intern", "Software Trainee", "Warehouse Helper (Dubai)",
    "Canada Work Permit Candidate", "Data Annotation Intern", "Senior Operations Executive",
]
F_OPENERS = [
    "URGENT HIRING!!", "Dear Candidate, Congratulations!", "Hello, we found your profile on Naukri.",
    "Greetings from {co}!", "Hi, are you looking for a job?", "JOB ALERT:", "Hiring now - limited seats!",
    "Your resume has been shortlisted by {co}.", "Great opportunity for freshers and students!",
]
F_BAIT = [
    "Earn ₹{a} to ₹{b} per month simply typing pages on your mobile.",
    "No interview required. Immediate joining today!",
    "100% guaranteed job. Work from home using only your mobile.",
    "Salary ₹{a} per month + incentives, no experience needed.",
    "Offer letter on the same day without interview.",
    "Part-time data entry job, earn daily payment.",
    "Guaranteed work permit without IELTS, visa in 15 days.",
    "Get internship certificate from a top MNC in 7 days.",
    "Only 10 seats left, apply within 24 hours.",
]
F_FEES = [
    "Pay ₹{f} refundable registration fee via UPI to get your ID.",
    "Please deposit ₹{f} as laptop security deposit within 24 hours.",
    "A training kit charge of Rs. {f} is required before joining.",
    "Processing fee ₹{f} must be sent to the bank account number given below.",
    "ID card and portal activation fee Rs {f} (refundable after first salary).",
    "To release your offer letter pay ₹{f} as background verification fee.",
    "Send ₹{f} on UPI to confirm your seat.",
    "Laptop insurance charge INR {f} to be paid in advance.",
]
F_CHANNELS = [
    "Contact HR {n} on WhatsApp +91-98{d1}{d2}.",
    "Join our Telegram channel to get daily tasks.",
    "Send resume to hr.{x}@gmail.com",
    "Reply to {x}.careers@yahoo.com with payment screenshot.",
    "Message us on WhatsApp +91 {d1}{d2} for details.",
    "Apply by replying on Telegram @{x}_jobs",
]

# ------------------------------------------------------------------ GENUINE building blocks
G_COMPANIES = [
    "Infosys Limited", "Tata Consultancy Services", "Wipro Limited", "HCL Technologies", "Tech Mahindra", "Accenture",
    "Capgemini", "Cognizant", "Zoho Corporation", "Freshworks", "Flipkart", "Amazon", "Razorpay", "Swiggy",
    "Bosch India", "Larsen & Toubro", "Mphasis", "Persistent Systems", "Mindtree", "Deloitte India",
]
G_ROLES = [
    "Software Engineer", "Data Analyst", "QA Engineer", "Frontend Developer", "Backend Developer", "DevOps Engineer",
    "Business Analyst", "Associate Consultant", "Data Scientist", "Product Designer", "Customer Support Executive",
    "Data Entry Operator", "HR Executive", "Mechanical Design Engineer", "Graduate Engineer Trainee", "Cloud Engineer",
]
G_OPENERS = [
    "Hello,", "Hi,", "Dear Candidate,", "Greetings from {co}.", "Thank you for applying to {co}.",
    "We reviewed your application for the {role} role at {co}.",
]
G_PROCESS = [
    "We would like to invite you for a 45-minute technical interview on {day} at {t} via Microsoft Teams.",
    "The selection process includes an online assessment, two technical rounds and an HR discussion.",
    "Please find the job description and apply through our official careers page.",
    "The role is based in {city}. Compensation will be discussed after the interview as per company bands.",
    "CTC range is ₹{a} to ₹{b} LPA depending on experience and interview performance.",
    "Kindly carry your original certificates for verification at the time of joining, after you receive a formal offer.",
    "Our recruiter will share the interview schedule over email.",
    "You will have a panel interview with the engineering manager and a team lead.",
    "Benefits include health insurance, paid leave and learning budget.",
]
G_DISCLAIMER = [
    "Please note: we never charge any fee at any stage of recruitment.",
    "{co} does not charge candidates any fee. Beware of fraudulent messages.",
    "Reach out to talent.acquisition@{dom}.com for queries.",
    "Official communication will only come from our @{dom}.com email domain.",
]
G_NOISE = [  # genuine messages that superficially look scammy -> keeps the task realistic
    "We will share the interview link on WhatsApp as well.",
    "Work from home option is available two days a week.",
    "Immediate joiners are preferred.",
    "This is an urgent requirement for our {city} team.",
    "Candidates can reach the HR desk via our Telegram support channel for scheduling help.",
    "The data entry role requires 40 wpm typing speed and a short skills test.",
    "Stipend of ₹{a} per month during the internship.",
]


def _rand_phone_bits(rng):
    return str(rng.randint(10000, 99999)), str(rng.randint(10000, 99999))


def make_fake(rng: random.Random) -> str:
    co = rng.choice(F_COMPANIES)
    role = rng.choice(F_ROLES)
    city = rng.choice(CITIES)
    d1, d2 = _rand_phone_bits(rng)
    fmt = dict(
        co=co, role=role, city=city, a=rng.choice([25, 30, 35, 40, 45, 55]) * 1000,
        b=rng.choice([60, 70, 80, 90]) * 1000, f=rng.choice([1500, 2499, 2999, 3500, 4500, 8000, 12000, 14500, 15000, 25000, 65000]),
        n=rng.choice(["Priya", "Rahul", "Neha", "Amit", "Pooja"]), x=co.split()[0].lower(), d1=d1, d2=d2,
    )
    style = rng.random()
    where = rng.choice([f"({city} / Remote)", f"in {city}", f"({city})", "(Remote)", f"- {city} office"])
    parts = [rng.choice(F_OPENERS), f"{role} at {co} {where}."]
    parts += rng.sample(F_BAIT, k=rng.randint(1, 3))
    if style < 0.78:       # classic: asks for money
        parts += rng.sample(F_FEES, k=rng.randint(1, 2))
        parts += rng.sample(F_CHANNELS, k=rng.randint(1, 2))
    elif style < 0.92:     # stealthier: bait + informal channel, no explicit fee yet
        parts += rng.sample(F_CHANNELS, k=rng.randint(1, 2))
    else:                  # very subtle: only a fee, otherwise professional-looking
        parts = [f"Dear Candidate, your profile is shortlisted for {role} at {co}, {city}.",
                 rng.choice(F_FEES), "Reply within 24 hours to confirm."]
    if rng.random() < 0.5:
        parts.append(f"Role: {role}, {city}.")
    return " ".join(p.format(**fmt) for p in parts)


def make_genuine(rng: random.Random) -> str:
    co = rng.choice(G_COMPANIES)
    role = rng.choice(G_ROLES)
    city = rng.choice(CITIES)
    dom = co.split()[0].lower().replace(",", "")
    fmt = dict(
        co=co, role=role, city=city, dom=dom, a=rng.choice([4, 6, 8, 10, 12, 18]), b=rng.choice([9, 12, 16, 22, 30]),
        day=rng.choice(["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"]),
        t=rng.choice(["10:00 AM", "11:00 AM", "2:30 PM", "4:00 PM"]),
    )
    parts = [rng.choice(G_OPENERS)]
    parts += rng.sample(G_PROCESS, k=rng.randint(2, 4))
    if rng.random() < 0.55:
        parts.append(rng.choice(G_DISCLAIMER))
    if rng.random() < 0.30:
        parts.append(rng.choice(G_NOISE))
    if "Stipend" in " ".join(parts):
        fmt["a"] = rng.choice([10000, 15000, 20000])
    if rng.random() < 0.5:
        parts.append(f"Role: {role}, {city}.")
    if rng.random() < 0.2:
        parts.append(rng.choice(["Apply soon.", "Reply within 24 hours to confirm your interest.", "Please confirm within 24 hours."]))
    return " ".join(p.format(**fmt) for p in parts)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=3000, help="total rows (half fake, half genuine)")
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args()

    rng = random.Random(args.seed)
    half = args.n // 2
    rows = [(make_fake(rng), 1) for _ in range(half)] + [(make_genuine(rng), 0) for _ in range(args.n - half)]
    rng.shuffle(rows)
    df = pd.DataFrame(rows, columns=["text", "label"]).drop_duplicates(subset="text").reset_index(drop=True)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT, index=False)
    print(f"Wrote {len(df)} rows -> {OUT}  (fake={int(df.label.sum())}, genuine={int((df.label == 0).sum())})")


if __name__ == "__main__":
    main()
