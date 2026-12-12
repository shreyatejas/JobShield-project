"""Run with:  python -m unittest discover -s tests -v   (uses a throw-away SQLite database)"""
import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
os.environ["SQLITE_PATH"] = str(Path(tempfile.mkdtemp()) / "test.db")

from app import app  # noqa: E402  (must come after SQLITE_PATH is set)

SCAM = ("URGENT HIRING!! Data Entry Job at Global Data Entry Hub (Delhi). No interview required. "
        "Contact HR on WhatsApp and pay ₹2,999 refundable registration fee via UPI.")
LEGIT = ("Thank you for applying to the Software Engineer role at Infosys Limited, Bangalore. We would like to invite you "
         "for a technical interview via Microsoft Teams. We never charge any fee at any stage of recruitment.")


class ApiTests(unittest.TestCase):
    def setUp(self):
        self.c = app.test_client()

    def test_health(self):
        r = self.c.get("/api/health").get_json()
        self.assertTrue(r["model_loaded"])

    def test_dashboard_seed_numbers(self):
        k = self.c.get("/api/dashboard").get_json()["kpis"]
        self.assertEqual((k["totalCases"], k["citiesCovered"], k["amountLost"], k["paymentRequestedCases"]),
                         (85, 23, 1_275_000, 65))

    def test_city_filter(self):
        d = self.c.get("/api/dashboard?city=Delhi").get_json()
        self.assertEqual(d["kpis"]["citiesCovered"], 1)
        self.assertTrue(all(r["city"] == "Delhi" for r in d["recentCases"]))

    def test_scam_scores_high_and_legit_low(self):
        scam = self.c.post("/api/analyze", data={"text": SCAM}).get_json()
        legit = self.c.post("/api/analyze", data={"text": LEGIT}).get_json()
        self.assertGreaterEqual(scam["risk_score"], 65)
        self.assertLess(legit["risk_score"], 40)
        self.assertEqual(scam["amount"], 2999)

    def test_rejects_empty_input(self):
        self.assertEqual(self.c.post("/api/analyze", data={"text": "hi"}).status_code, 400)

    def test_z_add_case_updates_dashboard(self):
        before = self.c.get("/api/dashboard").get_json()["kpis"]["totalCases"]
        r = self.c.post("/api/cases", json={"city": "Pune", "company": "X Ltd", "type": "Fake Job Offers",
                                            "platform": "Email", "risk": 90, "amount": 1000, "reason": "test"})
        self.assertEqual(r.status_code, 201)
        self.assertEqual(self.c.get("/api/dashboard").get_json()["kpis"]["totalCases"], before + 1)


if __name__ == "__main__":
    unittest.main()
