"""Business logic: dashboard statistics and case storage."""
from collections import Counter, defaultdict
from datetime import date, datetime

from database import db


def _to_date(value) -> date:
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    return datetime.strptime(str(value)[:10], "%Y-%m-%d").date()


def _counts(rows, key):
    c = Counter(r[key] for r in rows)
    return [{"label": k, "count": v} for k, v in c.most_common()]


def dashboard(city: str | None = None) -> dict:
    all_rows = db.query(
        "SELECT id, report_date, city, company, scam_type, platform, victim_type, amount_lost, risk_score, reason "
        "FROM scam_cases ORDER BY report_date DESC, id DESC"
    )
    rows = [r for r in all_rows if not city or r["city"].lower() == city.lower()]

    total = len(rows)
    paying = sum(1 for r in rows if r["amount_lost"] and r["amount_lost"] > 0)

    # monthly trend (chronological)
    by_month = defaultdict(int)
    for r in rows:
        d = _to_date(r["report_date"])
        by_month[(d.year, d.month)] += 1
    years = {y for y, _ in by_month}
    monthly = [
        {"month": date(y, m, 1).strftime("%b" if len(years) == 1 else "%b %y"), "cases": n}
        for (y, m), n in sorted(by_month.items())
    ]

    # map hotspots are always global so the map doesn't vanish when a city filter is active
    city_scams = defaultdict(Counter)
    for r in all_rows:
        city_scams[r["city"]][r["scam_type"]] += 1
    hotspots = [
        {"city": c, "count": sum(cnt.values()), "topScam": cnt.most_common(1)[0][0]}
        for c, cnt in city_scams.items()
    ]
    hotspots.sort(key=lambda h: h["count"], reverse=True)

    return {
        "selectedCity": city,
        "kpis": {
            "totalCases": total,
            "citiesCovered": len({r["city"] for r in rows}),
            "amountLost": int(sum(r["amount_lost"] or 0 for r in rows)),
            "paymentRequestedCases": paying,
        },
        "scamTypes": _counts(rows, "scam_type"),
        "platforms": _counts(rows, "platform"),
        "victims": _counts(rows, "victim_type"),
        "monthlyTrend": monthly,
        "cityHotspots": hotspots,
        "recentCases": [
            {
                "date": _to_date(r["report_date"]).strftime("%d/%m/%Y"),
                "city": r["city"], "company": r["company"], "type": r["scam_type"], "platform": r["platform"],
                "amount": r["amount_lost"], "risk": r["risk_score"], "reason": r["reason"],
            }
            for r in rows[:100]
        ],
    }


def add_case(data: dict) -> int:
    return db.execute(
        "INSERT INTO scam_cases (report_date, city, company, scam_type, platform, victim_type, amount_lost, risk_score, reason, source) "
        "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'user_report')",
        (
            date.today().isoformat(), data["city"], data["company"], data["type"], data["platform"],
            data.get("victim_type", "Job Seekers"), int(data.get("amount") or 0), int(data["risk"]),
            (data.get("reason") or "")[:2000],
        ),
    )


def log_analysis(text: str, result: dict) -> None:
    e = result["entities"]
    db.execute(
        "INSERT INTO analyses (input_text, risk_score, verdict, city, company, scam_type, platform) VALUES (?, ?, ?, ?, ?, ?, ?)",
        (text[:5000], result["risk_score"], result["verdict"], e["city"], e["company"], e["scam_type"], e["platform"]),
    )
