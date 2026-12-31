import os, sys, tempfile, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from api import create_app

GOOD = {"donor_name": "Asha", "cause": "Education", "donation_date": "2026-01-10", "amount": 500}

class ApiTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.c = create_app(os.path.join(self.tmp.name, "t.db")).test_client()

    def tearDown(self):
        self.tmp.cleanup()

    def post(self, **changes):
        return self.c.post("/donations", json={**GOOD, **changes})

    def test_create_and_read(self):
        self.assertEqual(self.post().status_code, 201)
        self.assertEqual(len(self.c.get("/donations").json), 1)
        self.assertEqual(self.c.get("/donations/1").json["donor_name"], "Asha")

    def test_update(self):
        self.post()
        r = self.c.put("/donations/1", json={**GOOD, "amount": 750})
        self.assertEqual((r.status_code, r.json["amount"]), (200, 750))

    def test_delete(self):
        self.post()
        self.assertEqual(self.c.delete("/donations/1").status_code, 204)
        self.assertEqual(self.c.get("/donations/1").status_code, 404)

    def test_missing_record(self):
        self.assertEqual(self.c.put("/donations/9", json=GOOD).status_code, 404)
        self.assertEqual(self.c.delete("/donations/9").status_code, 404)

    def test_invalid_input(self):
        bad = [{"donor_name": "  "}, {"cause": ""}, {"donation_date": "2026-02-30"},
               {"donation_date": "2999-01-01"}, {"amount": -5}, {"amount": 0},
               {"amount": "100"}, {"amount": True}, {"amount": float("nan")}]
        for change in bad:
            with self.subTest(change=change):
                self.assertEqual(self.post(**change).status_code, 400)
        self.assertEqual(self.c.post("/donations", data="x").status_code, 400)

    def test_statistics(self):
        self.post(amount=100); self.post(cause="education", amount=200)
        self.post(cause="Health", amount=1000)
        self.assertEqual(self.c.get("/stats/total").json["total"], 1300)
        self.assertEqual(self.c.get("/stats/causes").json[0]["cause"], "Health")
        self.assertEqual(self.c.get("/stats/top-cause").json["top"]["donations"], 2)

    def test_empty_database(self):
        self.assertEqual(self.c.get("/stats/total").json["total"], 0)
        self.assertIsNone(self.c.get("/stats/top-cause").json["top"])

if __name__ == "__main__":
    unittest.main()
