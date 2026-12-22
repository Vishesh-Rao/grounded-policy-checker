import json
import unittest
from pathlib import Path

from checker import check


class CheckerTests(unittest.TestCase):
    def test_examples(self):
        data = json.loads(Path(__file__).with_name("examples.json").read_text(encoding="utf-8"))
        for case in data["cases"]:
            with self.subTest(case=case["name"]):
                report = check(data["reference"], case["answer"], case.get("required", []))
                self.assertEqual([c["verdict"] for c in report["claims"]], case["expected"])
                self.assertEqual(report["missing"], case.get("missing", []))
                for item in report["claims"]:
                    if item["verdict"] == "unsupported":
                        self.assertIsNone(item["evidence"])
                    else:
                        self.assertIn(item["evidence"], data["reference"])

    def test_qualifiers_and_word_order_matter(self):
        for policy, answer in [
            ("Refunds are free for members.", "Refunds are free."),
            ("Refunds may take 5 days.", "Refunds take 5 days."),
            ("Customers pay drivers.", "Drivers pay customers."),
            ("Delivery takes 2 days.", "Delivery takes 2 weeks."),
        ]:
            with self.subTest(answer=answer):
                self.assertEqual(check(policy, answer)["claims"][0]["verdict"], "unsupported")

    def test_contraction_and_coverage(self):
        fact = "Guests cannot park here."
        result = check(fact, "Guests can't park here.", [fact])
        self.assertEqual(result["missing"], [])
        self.assertEqual(result["claims"][0]["verdict"], "supported")
        self.assertEqual(check(fact, "", [fact])["missing"], ["Guests cannot park here"])

    def test_exact_match_wins_over_similar_fact(self):
        result = check("Passes cost $5. Passes cost $8.", "Passes cost $8.")
        self.assertEqual(result["claims"][0]["evidence"], "Passes cost $8")

    def test_decimals_and_lists(self):
        policy = "Tea and coffee cost $2.50. Water is free."
        result = check(policy, policy)
        self.assertEqual([c["verdict"] for c in result["claims"]], ["supported", "supported"])
        changed = check(policy, "Tea and coffee cost $2.75.")
        self.assertEqual(changed["claims"][0]["verdict"], "contradicted")

    def test_invalid_inputs(self):
        with self.assertRaises(ValueError):
            check("  ", "Answer")
        with self.assertRaises(ValueError):
            check("Tea is free.", "", ["Coffee is free."])
